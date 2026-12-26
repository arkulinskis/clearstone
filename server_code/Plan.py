"""The plan: library checklists + this workspace's state (item ticks, verifications, sign-offs, applicability).

Rules the user set (2026-12-03):
- A checklist sign-off and its item ticks are INDEPENDENT. Signing off never ticks items; ticking every item never
  signs off. Reports count a signed-off checklist as all its items done (report_done), while the items stay open here.
- Maker-checker: an item is verified by someone with the approve right who did not tick it.
- Revoking someone's approve right keeps what they approved (names + times are stored on the rows).
Item status: open | done | verified | na. Client checklists are the same codes with a client link.
"""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Workspace as W

STATUSES = ("open", "done", "verified", "na")
KIND_LABEL = {"do": "Build", "qa": "QA", "qc": "QC", "policy": "Policy"}


# ------------------------------------------------------------------ state
def states(org, client=None):
    """(items {code: row}, lists {code: row}) for one scope (global = client None)."""
    items = {r["code"]: r for r in app_tables.item_state.search(org=org, client=client)}
    lists = {r["code"]: r for r in app_tables.list_state.search(org=org, client=client)}
    return items, lists


def all_states(org):
    """{client_id or '': (items, lists)} for every scope in the workspace (one query per table)."""
    out: dict = {}
    for r in app_tables.item_state.search(org=org):
        key = r["client"].get_id() if r["client"] is not None else ""
        out.setdefault(key, ({}, {}))[0][r["code"]] = r
    for r in app_tables.list_state.search(org=org):
        key = r["client"].get_id() if r["client"] is not None else ""
        out.setdefault(key, ({}, {}))[1][r["code"]] = r
    return out


def custom_items(items, code):
    return sorted([r for r in items.values() if r["custom"] and r["list_code"] == code], key=lambda r: r["code"])


def summarize(c, items, lists):
    """Counts for one checklist in one scope."""
    codes = [it["code"] for it in c["items"]] + [r["code"] for r in custom_items(items, c["code"])]
    st = [(items[k]["status"] if k in items else "open") or "open" for k in codes]
    na = st.count("na")
    done = st.count("done") + st.count("verified")
    ver = st.count("verified")
    applicable = len(codes) - na
    ls = lists.get(c["code"])
    signed = bool(ls and ls["signed_off"])
    in_scope = not (ls is not None and ls["applicable"] is False)
    complete = signed or (applicable > 0 and done >= applicable)
    report_done = applicable if signed else done
    return {"code": c["code"], "title": c["title"], "milestone": c["milestone"], "total": len(codes),
            "applicable": applicable, "done": done, "verified": ver, "na": na, "signed_off": signed,
            "signed_by": (ls["signed_by_name"] or "") if signed and ls else "",
            "signed_at": C.iso(ls["signed_at"]) if signed and ls else None,
            "in_scope": in_scope, "na_reason": (ls["na_reason"] or "") if ls and not in_scope else "",
            "complete": complete and in_scope, "report_done": report_done,
            "pct": int(round(100.0 * report_done / applicable)) if applicable else 0,
            "tick_pct": int(round(100.0 * done / applicable)) if applicable else 0,
            "tags": LB.tags(c), "frameworks": list(c.get("frameworks") or []), "summary": c.get("summary", "")}


def roll(sums):
    """Totals over several checklist summaries (only checklists in scope)."""
    s = [x for x in sums if x["in_scope"]]
    app = sum(x["applicable"] for x in s)
    rd = sum(x["report_done"] for x in s)
    return {"lists": len(s), "complete": len([x for x in s if x["complete"]]),
            "signed": len([x for x in s if x["signed_off"]]), "applicable": app, "report_done": rd,
            "done": sum(x["done"] for x in s), "verified": sum(x["verified"] for x in s),
            "pct": int(round(100.0 * rd / app)) if app else 0}


def item_row(org, client, code, list_code):
    r = app_tables.item_state.get(org=org, client=client, code=code)
    if r is None:
        r = app_tables.item_state.add_row(org=org, client=client, code=code, list_code=list_code, status="open",
                                          is_demo=False)
    return r


def list_row(org, client, code):
    r = app_tables.list_state.get(org=org, client=client, code=code)
    if r is None:
        r = app_tables.list_state.add_row(org=org, client=client, code=code, signed_off=False, applicable=True,
                                          is_demo=False)
    return r


def get_client(org, client_id):
    if not client_id:
        return None
    cl = C.row_by_id(app_tables.clients, client_id)
    if cl is None or cl["org"] != org:
        raise anvil.server.PermissionDenied("That client isn't in this workspace.")
    return cl


# ------------------------------------------------------------------ pages
@anvil.server.callable(require_user=True)
def get_plan():
    me, org, m, p = W.ctx()
    items, lists = states(org)
    sums = [summarize(c, items, lists) for c in LB.GLOBAL]
    ms = []
    for mi in LB.MILESTONES:
        if mi["key"] == "PC":
            continue
        mine = [s for s in sums if s["milestone"] == mi["key"]]
        ms.append({"key": mi["key"], "title": mi["title"], "goal": mi["goal"], "answers": mi["answers"],
                   "lists": mine, "roll": roll(mine)})
    return {"ws": W.ws_dict(me), "milestones": ms, "overall": roll(sums), "filters": LB.FILTERS}


def _item_dict(lib, r, me, p, people):
    st = (r["status"] if r is not None else "open") or "open"
    d = dict(lib)
    d.update({"status": st, "done": st in ("done", "verified"), "verified": st == "verified", "na": st == "na",
              "done_by": (r["done_by_name"] or "") if r is not None else "",
              "done_at": C.iso(r["done_at"]) if r is not None else None,
              "verified_by": (r["verified_by_name"] or "") if r is not None else "",
              "verified_at": C.iso(r["verified_at"]) if r is not None else None,
              "evidence": (r["evidence"] or "") if r is not None else "",
              "note": (r["note"] or "") if r is not None else "",
              "owner_id": r["owner"].get_id() if r is not None and r["owner"] is not None else "",
              "owner_name": C.name_of(r["owner"]) if r is not None and r["owner"] is not None else "",
              "due": C.iso(r["due"]) if r is not None else None,
              "kind_label": KIND_LABEL.get(lib["kind"], lib["kind"]),
              "can_edit": p["can_edit"], "people": people,
              "can_verify": bool(p["can_approve"] and st == "done" and r is not None and r["done_by"] != me),
              "self_done": bool(st == "done" and r is not None and r["done_by"] == me)})
    return d


def people_of(org):
    return [{"id": r["user"].get_id(), "name": C.name_of(r["user"])}
            for r in app_tables.members.search(org=org) if r["user"] is not None and r["role"] != "viewer"]


@anvil.server.callable(require_user=True)
def get_list(code, client_id=None):
    me, org, m, p = W.ctx()
    c = LB.BY_CODE.get(code)
    if c is None:
        return C.fail("That checklist doesn't exist.")
    cl = get_client(org, client_id)
    if (c["milestone"] == "PC") != (cl is not None):
        return C.fail("That checklist belongs to a client." if cl is None else "That checklist isn't per client.")
    items, lists = states(org, cl)
    people = people_of(org)
    rows = [_item_dict(LB.lib_item(it), items.get(it["code"]), me, p, people) for it in c["items"]]
    for r in custom_items(items, code):
        cu = r["custom"] or {}
        lib = {"code": r["code"], "title": cu.get("title", ""), "detail": cu.get("detail", ""),
               "done_when": cu.get("done_when", ""), "evidence_hint": cu.get("evidence", ""),
               "kind": cu.get("kind", "do"), "effort": cu.get("effort", "M"), "refs": [], "custom": True}
        rows.append(_item_dict(lib, r, me, p, people))
    from . import Changes, Controls, Reviews
    from . import Evidence as EV
    used, also = EV.for_list(org, cl, code), Controls.for_list(code)
    news = Changes.for_list(org, code) if cl is None else []
    for r in rows:
        r["shelf_used"], r["also"] = used.get(r["code"], []), also.get(r["code"], "")
        r["news"] = [{"id": x["id"], "title": x["title"], "what": x["what"], "source": x["source"], "url": x["url"], "changed": x["changed"], "checked": x["checked"]}
                     for x in news if r["code"] in x["codes"] and not x["looked"]]
    shelf = [{"id": e["id"], "title": e["title"], "fresh": e["fresh"]} for e in EV.shelf(org) if not e["archived"]]
    ls = lists.get(code)
    mi = LB.M_BY_KEY[c["milestone"]]
    qs = [{"code": q["code"], "question": q["question"]} for q in LB.QUESTIONS if code in q.get("covered_by", [])]
    return {"ws": W.ws_dict(me), "list": summarize(c, items, lists), "items": rows,
            "milestone": {"key": mi["key"], "title": mi["title"]},
            "client": {"id": cl.get_id(), "name": cl["name"]} if cl is not None else None,
            "sign_note": (ls["sign_note"] or "") if ls is not None else "",
            "owner_id": ls["owner"].get_id() if ls is not None and ls["owner"] is not None else "",
            "questions": qs, "people": people, "shelf": shelf, "review": Reviews.for_list(code), "maps": bool(also)}


# ------------------------------------------------------------------ changes
def _scope_label(code, cl):
    return code + (" (%s)" % cl["name"] if cl is not None else "")


def _check_item(code, cl, org):
    if code in LB.ITEMS:
        c, it = LB.ITEMS[code]
        if (c["milestone"] == "PC") != (cl is not None):
            raise anvil.server.PermissionDenied("That item belongs to another scope.")
        return c["code"]
    r = app_tables.item_state.get(org=org, client=cl, code=code)
    if r is None or not r["custom"]:
        raise anvil.server.PermissionDenied("That item doesn't exist.")
    return r["list_code"]


@anvil.server.callable(require_user=True)
def set_item(code, client_id, action, value=None):
    """action: done | undo | verify | unverify | na | evidence | note | owner | due"""
    need = "approve" if action in ("verify", "unverify") else "edit"
    me, org, m, p = W.ctx(need)
    cl = get_client(org, client_id)
    list_code = _check_item(code, cl, org)
    r = item_row(org, cl, code, list_code)
    st = r["status"] or "open"
    target = _scope_label(code, cl)
    if action == "done":
        if st in ("done", "verified"):
            return C.ok(item_status=st)
        r.update(status="done", done_by=me, done_by_name=C.name_of(me), done_at=C.now(),
                 verified_by=None, verified_by_name="", verified_at=None)
        W.log(org, me, "Ticked an item", target, C.text(value or "", 200))
    elif action == "undo":
        if st == "verified" and not p["can_approve"]:
            return C.fail("This item was verified. Only someone with the approve right can reopen it.")
        r.update(status="open", verified_by=None, verified_by_name="", verified_at=None)
        W.log(org, me, "Reopened an item", target, "Was %s." % st)
    elif action == "verify":
        if st != "done":
            return C.fail("Only a ticked item can be verified.")
        if r["done_by"] == me:
            return C.fail("Someone else has to verify an item you ticked (maker-checker).")
        r.update(status="verified", verified_by=me, verified_by_name=C.name_of(me), verified_at=C.now())
        W.log(org, me, "Verified an item", target, "Ticked by %s." % (r["done_by_name"] or "someone"))
    elif action == "unverify":
        if st != "verified":
            return C.ok(item_status=st)
        r.update(status="done", verified_by=None, verified_by_name="", verified_at=None)
        W.log(org, me, "Removed a verification", target, C.text(value or "", 200))
    elif action == "na":
        reason = C.text(value, 300)
        if len(reason) < 3:
            return C.fail("Say why it doesn't apply (a few words).")
        r.update(status="na", note=reason)
        W.log(org, me, "Marked an item not applicable", target, reason)
    elif action == "evidence":
        ev = C.text(value, 1000, multiline=True)
        if ev == (r["evidence"] or ""):
            return C.ok(item_status=st)
        r["evidence"] = ev
        W.log(org, me, "Updated evidence", target, ev[:200])
    elif action == "note":
        r["note"] = C.text(value, 1000, multiline=True)
        W.log(org, me, "Updated a note", target, (r["note"] or "")[:200])
    elif action == "owner":
        u = None
        if value:
            u = C.row_by_id(app_tables.users, value)
            if u is None or W.member_row(org, u) is None:
                return C.fail("Pick someone in this workspace.")
        r["owner"] = u
        W.log(org, me, "Assigned an item", target, "To %s." % (C.name_of(u) if u else "nobody"))
    elif action == "due":
        import datetime as dt
        d = None
        if value:
            try:
                d = dt.date.fromisoformat(str(value)[:10])
            except ValueError:
                return C.fail("That date doesn't look right.")
        r["due"] = d
        W.log(org, me, "Set a due date", target, str(d or "none"))
    else:
        return C.fail("Unknown change.")
    return C.ok(item_status=r["status"] or "open")


@anvil.server.callable(require_user=True)
def sign_off(code, client_id, note=""):
    """Approve a whole checklist. Independent of item ticks: items stay as they are."""
    me, org, m, p = W.ctx("approve")
    c = LB.BY_CODE.get(code)
    if c is None:
        return C.fail("That checklist doesn't exist.")
    cl = get_client(org, client_id)
    r = list_row(org, cl, code)
    if r["signed_off"]:
        return C.fail("Already signed off by %s." % (r["signed_by_name"] or "someone"))
    note = C.text(note, 500, multiline=True)
    r.update(signed_off=True, signed_by=me, signed_by_name=C.name_of(me), signed_at=C.now(), sign_note=note)
    items, lists = states(org, cl)
    s = summarize(c, items, lists)
    W.log(org, me, "Signed off a checklist", _scope_label(code, cl),
          "%d of %d items ticked at sign-off. %s" % (s["done"], s["applicable"], note))
    return C.ok()


@anvil.server.callable(require_user=True)
def reopen_list(code, client_id, reason):
    me, org, m, p = W.ctx("approve")
    cl = get_client(org, client_id)
    r = app_tables.list_state.get(org=org, client=cl, code=code)
    reason = C.text(reason, 300)
    if len(reason) < 3:
        return C.fail("Say why it's being reopened.")
    if r is None or not r["signed_off"]:
        return C.ok()
    W.log(org, me, "Reopened a signed-off checklist", _scope_label(code, cl),
          "Was signed off by %s. Reason: %s" % (r["signed_by_name"] or "someone", reason))
    r.update(signed_off=False, signed_by=None, signed_by_name="", signed_at=None, sign_note="")
    return C.ok()


@anvil.server.callable(require_user=True)
def set_applicable(code, client_id, applicable, reason=""):
    me, org, m, p = W.ctx("manage")
    if code not in LB.BY_CODE:
        return C.fail("That checklist doesn't exist.")
    cl = get_client(org, client_id)
    r = list_row(org, cl, code)
    reason = C.text(reason, 300)
    if not applicable and len(reason) < 3:
        return C.fail("Say why this checklist doesn't apply.")
    r.update(applicable=bool(applicable), na_reason="" if applicable else reason)
    W.log(org, me, "Marked applicable" if applicable else "Marked not applicable", _scope_label(code, cl), reason)
    return C.ok()


@anvil.server.callable(require_user=True)
def set_list_owner(code, client_id, user_id):
    me, org, m, p = W.ctx("manage")
    cl = get_client(org, client_id)
    u = C.row_by_id(app_tables.users, user_id) if user_id else None
    if user_id and (u is None or W.member_row(org, u) is None):
        return C.fail("Pick someone in this workspace.")
    list_row(org, cl, code)["owner"] = u
    W.log(org, me, "Set checklist owner", _scope_label(code, cl), C.name_of(u) if u else "nobody")
    return C.ok()


@anvil.server.callable(require_user=True)
def add_custom_item(list_code, client_id, title, detail="", done_when="", kind="do"):
    me, org, m, p = W.ctx("edit")
    c = LB.BY_CODE.get(list_code)
    if c is None:
        return C.fail("That checklist doesn't exist.")
    cl = get_client(org, client_id)
    title = C.text(title, 120)
    if len(title) < 3:
        return C.fail("Give the item a title (at least 3 characters).")
    if kind not in KIND_LABEL:
        kind = "do"
    items, lists = states(org, cl)
    n = len([r for r in items.values() if r["custom"] and r["list_code"] == list_code]) + 1
    code = "%s.C%d" % (list_code, n)
    while code in items:
        n += 1
        code = "%s.C%d" % (list_code, n)
    app_tables.item_state.add_row(org=org, client=cl, code=code, list_code=list_code, status="open",
                                  custom={"title": title, "detail": C.text(detail, 800, multiline=True),
                                          "done_when": C.text(done_when, 300), "evidence": "", "kind": kind,
                                          "effort": "M"}, is_demo=False)
    W.log(org, me, "Added an item", _scope_label(code, cl), title)
    return C.ok(code=code)


@anvil.server.callable(require_user=True)
def delete_custom_item(code, client_id):
    me, org, m, p = W.ctx("manage")
    cl = get_client(org, client_id)
    r = app_tables.item_state.get(org=org, client=cl, code=code)
    if r is None or not r["custom"]:
        return C.fail("Only items your team added can be deleted.")
    W.log(org, me, "Deleted an item", _scope_label(code, cl), (r["custom"] or {}).get("title", ""))
    for u in list(app_tables.evidence_use.search(org=org, client=cl, code=code)):
        u.delete()
    r.delete()
    return C.ok()


EFFORT = {"S": (1.0, "small"), "M": (2.0, "medium"), "L": (4.0, "large")}


def best_next(items, sums_by_code, limit=5):
    """The open items that move the most client questions for the least work, at most one per checklist.
    Score = client questions still uncovered that lean on the checklist, over the item's effort (S 1, M 2, L 4)."""
    weight: dict = {}
    for q in LB.QUESTIONS:
        lists = [sums_by_code[c] for c in q.get("covered_by", []) if c in sums_by_code and sums_by_code[c]["in_scope"]]
        if lists and not all(s["complete"] for s in lists):
            for s in lists:
                if not s["complete"]:
                    weight[s["code"]] = weight.get(s["code"], 0) + 1
    best = []
    for code, n in weight.items():
        todo = [it for it in LB.BY_CODE[code]["items"] if ((items[it["code"]]["status"] if it["code"] in items else "open") or "open") == "open"]
        if todo:
            it = min(todo, key=lambda i: EFFORT.get(i["effort"], EFFORT["M"])[0])
            size, word = EFFORT.get(it["effort"], EFFORT["M"])
            best.append((-n / size, code, {"code": it["code"], "title": it["title"], "list_code": code, "questions": n, "effort": word}))
    return [d for _, _, d in sorted(best, key=lambda b: (b[0], b[1]))[:limit]]


@anvil.server.callable(require_user=True)
def my_work():
    """Open items assigned to me across the workspace (home page)."""
    me, org, m, p = W.ctx()
    out = []
    for r in app_tables.item_state.search(org=org, owner=me):
        if (r["status"] or "open") in ("open",):
            title = (r["custom"] or {}).get("title") if r["custom"] else (LB.ITEMS[r["code"]][1]["title"]
                                                                           if r["code"] in LB.ITEMS else r["code"])
            out.append({"code": r["code"], "list_code": r["list_code"], "title": title,
                        "client_id": r["client"].get_id() if r["client"] is not None else "",
                        "client": r["client"]["name"] if r["client"] is not None else "",
                        "due": C.iso(r["due"])})
    out.sort(key=lambda x: (x["due"] or "9999", x["code"]))
    return out[:30]
