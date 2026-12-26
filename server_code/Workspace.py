"""Workspaces (orgs), members, roles, invites and the tamper-evident audit log.

Roles (members.role):
    owner        everything; can approve; at least one owner per workspace
    admin        manage members, clients, applicability; approves only if granted (can_approve)
    contributor  tick items, add evidence and notes; approves only if granted
    viewer       read only
Approve right (members.can_approve, owners always): verify an item someone else ticked (maker-checker) and sign off
or reopen a checklist. Revoking it never touches past approvals: sign-offs keep the approver's name and time.

Audit log: one row per change, append-only, with a per-workspace SHA-256 chain (prev hash + seq + time + who + what),
so verify_audit() can show nobody edited or deleted history.
"""
import hashlib
import hmac
import secrets as pysecrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C

ROLES = ["owner", "admin", "contributor", "viewer"]
ROLE_LABEL = {"owner": "Owner", "admin": "Admin", "contributor": "Contributor", "viewer": "Viewer"}
STACKS = {"cloud": "Cloud platform (AWS, Azure, GCP)", "anvil": "Anvil app + self-hosted worker",
          "other": "Something else / not sure"}
REGIONS = ["Canada", "Quebec", "Ontario", "United States", "Europe"]


# ------------------------------------------------------------------ context + permissions
def member_row(org, user):
    if org is None or user is None:
        return None
    return app_tables.members.get(org=org, user=user)


def perms(m):
    role = m["role"] if m else None
    return {"role": role, "role_label": ROLE_LABEL.get(role or "", ""),
            "can_edit": role in ("owner", "admin", "contributor"),
            "can_manage": role in ("owner", "admin"),
            "can_approve": role == "owner" or bool(m and m["can_approve"] and role in ("admin", "contributor"))}


def current(user):
    """(org, member row) for the user's current workspace, falling back to any workspace they belong to."""
    org = user["current_org"]
    m = member_row(org, user)
    if m is None:
        m = next(iter(app_tables.members.search(user=user)), None)
        org = m["org"] if m else None
        if user["current_org"] != org:
            user["current_org"] = org
    return org, m


def ctx(need=None):
    """The caller, their workspace and member row; raises if they have none or lack `need`
    ("edit", "manage", "approve")."""
    me = C.require_user()
    org, m = current(me)
    if org is None:
        raise anvil.server.PermissionDenied("Create or join a workspace first.")
    p = perms(m)
    if need and not p["can_" + need]:
        raise anvil.server.PermissionDenied({"edit": "Viewers can't change the plan.",
                                             "manage": "Only owners and admins can do that.",
                                             "approve": "You don't have the right to approve."}[need])
    return me, org, m, p


def ws_dict(user):
    """What every page needs to know about the workspace (or None)."""
    org, m = current(user)
    if org is None:
        return None
    orgs = [{"id": r["org"].get_id(), "name": r["org"]["name"]} for r in app_tables.members.search(user=user)]
    d = {"id": org.get_id(), "name": org["name"], "product": org["product"] or "", "stack": org["stack"] or "other",
         "stack_label": STACKS.get(org["stack"] or "other", ""), "regions": list(org["regions"] or []),
         "sample": bool(org["is_sample"]), "orgs": orgs}
    d.update(perms(m))
    return d


@anvil.server.callable(require_user=True)
def get_ws():
    return ws_dict(C.require_user())


# ------------------------------------------------------------------ audit
def audit_key():
    """The App Secret `audit_key` (any long random text). With it, every entry's fingerprint is an HMAC-SHA256 that
    only the app can compute, so someone who can edit the database can't rewrite entries and recompute the chain.
    Without it the chain is plain SHA-256: it still catches edits made without recomputing every later hash."""
    try:
        import anvil.secrets
        k = anvil.secrets.get_secret("audit_key")
    except Exception as e:  # not set: plain SHA-256. Printed: a read error here downgrades signing / fails verify
        print("audit_key not read: %r" % (e,))
        k = None
    return (k or "").encode("utf-8") or None


def _digest(prev, seq, when, who, action, target, detail, key=None):
    raw = "|".join([prev or "", str(int(seq)), when.strftime("%Y-%m-%dT%H:%M:%SZ"), who or "", action or "",
                    target or "", detail or ""]).encode("utf-8")
    if key:
        return "k1:" + hmac.new(key, raw, hashlib.sha256).hexdigest()
    return hashlib.sha256(raw).hexdigest()


def safe_cell(v):
    """CSV cell that a spreadsheet won't run as a formula."""
    v = "" if v is None else str(v)
    return "'" + v if v[:1] in ("=", "+", "-", "@", "\t", "\r") else v


@tables.in_transaction
def log(org, user, action, target="", detail="", is_demo=False):
    org = C.row_by_id(app_tables.orgs, org.get_id())   # the chain's head as it is now: the caller's row may be older than someone else's entry
    seq = int(org["audit_seq"] or 0) + 1
    when = C.now().replace(microsecond=0)
    who = C.name_of(user) if user is not None else "Clearstone"
    prev = org["audit_head"] or ""
    h = _digest(prev, seq, when, who, action, target, detail[:500], audit_key())
    app_tables.audit.add_row(org=org, seq=seq, when=when, user=user, user_name=who, action=action, target=target,
                             detail=detail[:500], prev_hash=prev, hash=h, is_demo=is_demo)
    org.update(audit_seq=seq, audit_head=h)


def _audit_row(r):
    return {"seq": int(r["seq"]), "when": C.iso(r["when"]), "who": r["user_name"], "action": r["action"],
            "target": r["target"] or "", "detail": r["detail"] or ""}


@anvil.server.callable(require_user=True)
def get_audit(limit=200, query=""):
    me, org, m, p = ctx()
    rows = app_tables.audit.search(tables.order_by("seq", ascending=False), org=org)
    q = C.text(query, 80).lower()
    out = []
    for r in rows:
        if q and q not in " ".join([r["user_name"] or "", r["action"] or "", r["target"] or "",
                                    r["detail"] or ""]).lower():
            continue
        out.append(_audit_row(r))
        if len(out) >= min(int(limit or 200), 1000):
            break
    return {"ws": ws_dict(me), "rows": out, "total": int(org["audit_seq"] or 0)}


@anvil.server.callable(require_user=True)
def verify_audit():
    """Recompute the hash chain. ok=True when every row links to the one before and nothing is missing."""
    me, org, m, p = ctx()
    prev, n, key, keyed = "", 0, audit_key(), 0
    for r in app_tables.audit.search(tables.order_by("seq"), org=org):
        n += 1
        if int(r["seq"]) != n or (r["prev_hash"] or "") != prev:
            return C.ok(intact=False, checked=n, problem="Entry %d is missing or out of order." % n, keyed=bool(key))
        signed = (r["hash"] or "").startswith("k1:")
        if signed and not key:
            return C.ok(intact=False, checked=n, keyed=False,
                        problem="Entry %d was signed with the audit key, which is no longer set." % n)
        h = _digest(prev, r["seq"], r["when"], r["user_name"], r["action"], r["target"], r["detail"],
                    key if signed else None)
        if h != r["hash"]:
            return C.ok(intact=False, checked=n, problem="Entry %d was changed after it was written." % n, keyed=bool(key))
        keyed += 1 if signed else 0
        prev = h
    return C.ok(intact=prev == (org["audit_head"] or ""), checked=n, problem="", keyed=bool(key), signed=keyed,
                head=(prev or "")[-16:])


@anvil.server.callable(require_user=True)
def export_audit_csv():
    me, org, m, p = ctx("manage")
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["seq", "when_utc", "who", "action", "target", "detail", "hash"])
    for r in app_tables.audit.search(tables.order_by("seq"), org=org):
        w.writerow([int(r["seq"]), C.iso(r["when"]), safe_cell(r["user_name"]), safe_cell(r["action"]),
                    safe_cell(r["target"]), safe_cell(r["detail"]), r["hash"]])
    log(org, me, "Exported the audit log")
    import anvil
    return anvil.BlobMedia("text/csv", buf.getvalue().encode("utf-8"), name="clearstone-audit-log.csv")


# ------------------------------------------------------------------ creating and joining
@anvil.server.callable(require_user=True)
def create_org(name, product="", stack="other", regions=None, sample=False):
    me = C.require_user()
    name = C.text(name, 80)
    if len(name) < 2:
        return C.fail("Give the workspace a name (at least 2 characters).")
    if C.rate_limited("create_org", 8, 3600):
        return C.fail("That's a lot of workspaces in one hour. Try again later.")
    stack = stack if stack in STACKS else "other"
    regions = [r for r in (regions or []) if r in REGIONS]
    org = app_tables.orgs.add_row(name=name, product=C.text(product, 300), stack=stack, regions=regions,
                                  created=C.now(), created_by=me, is_sample=bool(sample), audit_seq=0,
                                  audit_head="", is_demo=False)
    app_tables.members.add_row(org=org, user=me, role="owner", can_approve=True, added=C.now(),
                               added_by_name=C.name_of(me), is_demo=False)
    me["current_org"] = org
    log(org, me, "Created the workspace", name, "Regions: %s. Stack: %s." % (", ".join(regions) or "none", STACKS[stack]))
    from . import Frameworks
    Frameworks.setup_new(org, me, regions)
    if sample:
        from . import Sample
        Sample.fill(org, me)
    return C.ok(ws=ws_dict(me))


@anvil.server.callable(require_user=True)
def update_org(name, product, stack, regions):
    me, org, m, p = ctx("manage")
    name = C.text(name, 80)
    if len(name) < 2:
        return C.fail("Give the workspace a name (at least 2 characters).")
    regions = [r for r in (regions or []) if r in REGIONS]
    moved = sorted(regions) != sorted(org["regions"] or [])
    org.update(name=name, product=C.text(product, 300), stack=stack if stack in STACKS else "other", regions=regions)
    log(org, me, "Changed workspace settings", name, "Regions: %s." % (", ".join(regions) or "none"))
    if moved:
        from . import Frameworks
        Frameworks.regions_changed(org, me, regions)
    return C.ok(ws=ws_dict(me))


@anvil.server.callable(require_user=True)
def switch_org(org_id):
    me = C.require_user()
    org = C.row_by_id(app_tables.orgs, org_id)
    if org is None or member_row(org, me) is None:
        return C.fail("You're not a member of that workspace.")
    me["current_org"] = org
    return C.ok(ws=ws_dict(me))


@anvil.server.callable(require_user=True)
def join_org(code):
    me = C.require_user()
    code = C.text(code, 40).upper().replace(" ", "")
    if C.rate_limited("join_org", 20, 3600):
        return C.fail("Too many tries. Wait a while and try again.")
    inv = app_tables.invites.get(code=code, used=False) if code else None
    if inv is None:
        return C.fail("That invite code isn't valid or was already used.")
    if inv["email"] and inv["email"].lower() != (me["email"] or "").lower():
        return C.fail("This invite is for another email address. Sign in with that address to accept it.")
    org = inv["org"]
    if member_row(org, me) is None:
        app_tables.members.add_row(org=org, user=me, role=inv["role"], can_approve=bool(inv["can_approve"]),
                                   added=C.now(), added_by_name=inv["created_by_name"], is_demo=False)
    inv["used"] = True
    me["current_org"] = org
    log(org, me, "Joined the workspace", C.name_of(me), "As %s%s." % (ROLE_LABEL[inv["role"]],
                                                                     " with approve right" if inv["can_approve"] else ""))
    return C.ok(ws=ws_dict(me))


# ------------------------------------------------------------------ team
def _member(r, me):
    u = r["user"]
    return {"id": r.get_id(), "name": C.name_of(u), "role": r["role"], "role_label": ROLE_LABEL[r["role"]],
            "can_approve": r["role"] == "owner" or bool(r["can_approve"]), "you": u == me,
            "added": C.iso(r["added"]), "demo": bool(r["is_demo"])}


@anvil.server.callable(require_user=True)
def get_team():
    me, org, m, p = ctx()
    rows = sorted(app_tables.members.search(org=org), key=lambda r: (ROLES.index(r["role"]), C.name_of(r["user"])))
    invites = []
    if p["can_manage"]:
        invites = [{"id": i.get_id(), "email": i["email"] or "Anyone with the code", "role_label": ROLE_LABEL[i["role"]],
                    "can_approve": bool(i["can_approve"]), "code": i["code"], "created": C.iso(i["created"])}
                   for i in app_tables.invites.search(tables.order_by("created", ascending=False), org=org, used=False)]
    return {"ws": ws_dict(me), "members": [_member(r, me) for r in rows], "invites": invites}


@anvil.server.callable(require_user=True)
def invite(email, role, can_approve=False):
    me, org, m, p = ctx("manage")
    email = C.text(email, 120).lower()
    if email and ("@" not in email or "." not in email.split("@")[-1]):
        return C.fail("That email address doesn't look right.")
    if role not in ("admin", "contributor", "viewer"):
        return C.fail("Pick a role: admin, contributor or viewer.")
    if role == "viewer":
        can_approve = False
    if C.rate_limited("invite", 40, 3600):
        return C.fail("That's a lot of invites in one hour.")
    code = "CS-" + "".join(pysecrets.choice("ABCDEFGHJKLMNPQRSTUVWXYZ23456789") for _ in range(8))
    app_tables.invites.add_row(org=org, email=email, role=role, can_approve=bool(can_approve), code=code,
                               created=C.now(), created_by_name=C.name_of(me), used=False, is_demo=False)
    log(org, me, "Invited a member", email or "code " + code, "Role: %s%s." % (ROLE_LABEL[role],
                                                                              ", approve right" if can_approve else ""))
    return C.ok(code=code)


@anvil.server.callable(require_user=True)
def revoke_invite(invite_id):
    me, org, m, p = ctx("manage")
    inv = C.row_by_id(app_tables.invites, invite_id)
    if inv is None or inv["org"] != org:
        return C.ok()
    log(org, me, "Cancelled an invite", inv["email"] or inv["code"])
    inv.delete()
    return C.ok()


def _owners(org):
    return len(app_tables.members.search(org=org, role="owner"))


@anvil.server.callable(require_user=True)
def set_member(member_id, role, can_approve):
    """Change a member's role and approve right. Past approvals by this person stay approved."""
    me, org, m, p = ctx("manage")
    r = C.row_by_id(app_tables.members, member_id)
    if r is None or r["org"] != org:
        return C.fail("That member isn't in this workspace.")
    if role not in ROLES:
        return C.fail("Unknown role.")
    if (role == "owner" or r["role"] == "owner") and p["role"] != "owner":
        return C.fail("Only an owner can make or change owners.")
    if r["role"] == "owner" and role != "owner" and _owners(org) <= 1:
        return C.fail("A workspace needs at least one owner. Make someone else an owner first.")
    can_approve = role == "owner" or (bool(can_approve) and role in ("admin", "contributor"))
    before = (r["role"], bool(r["can_approve"]))
    if before == (role, can_approve):
        return C.ok(member=_member(r, me))
    r.update(role=role, can_approve=can_approve)
    changes = []
    if before[0] != role:
        changes.append("role %s to %s" % (ROLE_LABEL[before[0]], ROLE_LABEL[role]))
    if before[1] != can_approve:
        changes.append("approve right %s" % ("granted" if can_approve else "removed (past approvals stay)"))
    log(org, me, "Changed access", C.name_of(r["user"]), "; ".join(changes) + ".")
    return C.ok(member=_member(r, me))


@anvil.server.callable(require_user=True)
def remove_member(member_id):
    me, org, m, p = ctx("manage")
    r = C.row_by_id(app_tables.members, member_id)
    if r is None or r["org"] != org:
        return C.ok()
    if r["role"] == "owner" and (p["role"] != "owner" or _owners(org) <= 1):
        return C.fail("You can't remove the last owner, and only owners can remove owners.")
    name = C.name_of(r["user"])
    u = r["user"]
    r.delete()
    if u is not None and u["current_org"] == org:
        u["current_org"] = None
    log(org, me, "Removed a member", name, "Their past ticks and approvals stay in the record.")
    return C.ok()


@anvil.server.callable(require_user=True)
def leave_org():
    me, org, m, p = ctx()
    if m["role"] == "owner" and _owners(org) <= 1 and len(app_tables.members.search(org=org)) > 1:
        return C.fail("You're the only owner. Make someone else an owner before you leave.")
    log(org, me, "Left the workspace", C.name_of(me))
    m.delete()
    me["current_org"] = None
    return C.ok(ws=ws_dict(me))
