"""The public trust page: one address a buyer can read without an account, before they ask anything.

- Nothing is public until someone with the approve right publishes that one line. What a visitor reads is the copy made at that moment (`shown`);
  editing a line afterwards changes nothing outside until it is published again.
- Three kinds of line: practice (done or under way), certificate, document (on request).
- A certificate needs its proof on the evidence shelf, of the kind "certificate", with an end date in the future. On the day it ends it disappears
  from the page by itself. Any other line may not say that the company is certified or compliant.
- A document is never open to everyone. A visitor asks, someone with the approve right decides in the app, and the visitor reads the decision on
  their own private link. No email is sent and none is asked for."""
import datetime as dt
import re
import secrets as pysecrets

import anvil.server
import anvil.tables as tables
import anvil.users
from anvil.tables import app_tables

from . import common as C
from . import Evidence as EV
from . import Library as LB
from . import Plan
from . import Workspace as W

KINDS = {"practice": "What we do", "certificate": "Certificate", "document": "Document on request"}
MAX_ITEMS, MAX_OPEN_REQUESTS, GRANT_DAYS = 60, 40, 30
CLOSED = "This page isn't open. Ask the company for its current address."
CLAIM = re.compile(r"(?i)\b(certifi\w*|complian\w*|comply|complies|accredit\w*|attested|attestation|conformes?|conformité|agréée?s?|guarantee\w*|garanti\w*|100 ?%)")
STANDARD = re.compile(r"(?i)\b(soc[ -]?[123]|iso(/iec)?[ -]?\d{4,5}|hipaa|hitrust|pci([ -]dss)?|gdpr|rgpd|law[ -]?25|loi[ -]?25|pipeda|phipa|fedramp)\b")


def claim_problem(kind, status, *texts):
    """Why a line may not say this, or None. Only a certificate line with its proof may claim a certificate."""
    words = " ".join(t or "" for t in texts)
    if kind == "certificate":
        return None
    hit = CLAIM.search(words)
    if hit:
        return "\"%s\" claims more than this line can prove. If you hold a certificate, publish it as a certificate with its proof. Otherwise say what you do." % hit.group(0)
    hit = STANDARD.search(words) if kind == "practice" and status == "done" else None
    if hit:
        return "Naming %s on a line marked done reads like a certificate. Say what you do instead, or mark the line under way." % hit.group(0)
    return None


# ------------------------------------------------------------------ helpers
def _page(org):
    return app_tables.trust_pages.get(org=org)


@tables.in_transaction
def _make_page(org):
    r = _page(org)
    if r is None:
        r = app_tables.trust_pages.add_row(org=org, token=pysecrets.token_urlsafe(12), live=False, intro="", updated=C.now(), is_demo=False)
    return r


def _item(org, item_id):
    r = C.row_by_id(app_tables.trust_items, item_id)
    if r is None or r["org"] != org:
        raise anvil.server.PermissionDenied("That line isn't in this workspace.")
    return r


def _items(org):
    return list(app_tables.trust_items.search(tables.order_by("seq"), org=org))


def cert_ok(e, org):
    """A certificate may be shown while its proof is on the shelf, is a certificate, and hasn't ended."""
    return bool(e is not None and e["org"] == org and not e["archived"] and e["kind"] == "certificate" and e["expires"] and e["expires"] >= dt.date.today())


def _copy(r):
    e = r["evidence"]
    return {"kind": r["kind"], "status": r["status"], "title": r["title"], "detail": r["detail"] or "", "evidence": e.get_id() if e is not None else ""}


def _dict(r, sums):
    e, s = r["evidence"], sums.get(r["list_code"] or "")
    shown = r["shown"] or None
    warn = ""
    if r["kind"] == "certificate" and not cert_ok(e, r["org"]):
        warn = "Its proof is missing or has ended, so visitors don't see it."
    elif shown and shown["status"] == "done" and s is not None and not s["complete"]:
        warn = "You publish this as done, but %s in your plan is at %d%%." % (s["code"], s["pct"])
    return {"id": r.get_id(), "kind": r["kind"], "kind_label": KINDS[r["kind"]], "status": r["status"], "title": r["title"], "detail": r["detail"] or "",
            "evidence_id": e.get_id() if e is not None else "", "evidence": e["title"] if e is not None else "", "expires": C.iso(e["expires"]) if e is not None else None,
            "list_code": r["list_code"] or "", "public": bool(shown), "changed": bool(shown and shown != _copy(r)), "published_by": r["published_by_name"] or "",
            "published_at": C.iso(r["published_at"]), "warn": warn}


def _request(r):
    e = r["item"]["evidence"] if r["item"] is not None else None
    return {"id": r.get_id(), "document": r["item"]["title"] if r["item"] is not None else "A document you removed", "name": r["name"], "company": r["company"], "why": r["why"] or "",
            "status": r["status"], "reply": r["reply"] or "", "link": r["link"] or "", "proof_link": (e["link"] or "") if e is not None else "", "until": C.iso(r["until"]),
            "created": C.iso(r["created"]), "decided_by": r["decided_by_name"] or "", "decided_at": C.iso(r["decided_at"])}


# ------------------------------------------------------------------ the team's side
@anvil.server.callable(require_user=True)
def get_trust_desk():
    me, org, m, p = W.ctx()
    pg = _page(org)
    items, lists = Plan.states(org)
    sums = {c["code"]: Plan.summarize(c, items, lists) for c in LB.GLOBAL}
    rows = [_dict(r, sums) for r in _items(org)]
    have = {r["list_code"] for r in rows}
    ideas = [{"code": c["code"], "title": c["title"], "summary": c.get("summary", ""), "status": "done" if sums[c["code"]]["complete"] else "underway"} for c in LB.GLOBAL
             if c["code"] not in have and sums[c["code"]]["in_scope"] and (sums[c["code"]]["complete"] or sums[c["code"]]["pct"] >= 40)]
    ideas.sort(key=lambda x: (x["status"] != "done", x["code"]))
    reqs = [_request(r) for r in app_tables.trust_requests.search(tables.order_by("created", ascending=False), org=org)][:100]
    return {"ws": W.ws_dict(me), "page": {"token": pg["token"], "live": bool(pg["live"]), "intro": pg["intro"] or ""} if pg is not None else None, "rows": rows, "ideas": ideas[:8],
            "requests": reqs, "shelf": [{"id": e["id"], "title": e["title"], "kind": e["kind"], "expires": e["expires"], "fresh": e["fresh"]} for e in EV.shelf(org) if not e["archived"]],
            "lists": [["%s %s" % (c["code"], c["title"]), c["code"]] for c in LB.GLOBAL], "can_edit": p["can_edit"], "can_manage": p["can_manage"], "can_approve": p["can_approve"]}


@anvil.server.callable(require_user=True)
def save_trust_item(item_id, vals):
    """vals: kind, status, title, detail, evidence, list_code. Saving never changes what visitors read."""
    me, org, m, p = W.ctx("edit")
    v = vals if isinstance(vals, dict) else {}
    kind = v.get("kind") if v.get("kind") in KINDS else "practice"
    status = {"certificate": "done", "document": "request"}.get(kind) or (v.get("status") if v.get("status") in ("done", "underway") else "underway")
    title, detail = C.text(v.get("title"), 120), C.text(v.get("detail"), 500, multiline=True)
    if len(title) < 3:
        return C.fail("Give the line a title.")
    problem = claim_problem(kind, status, title, detail)
    if problem:
        return C.fail(problem)
    e = EV.get_row(org, v.get("evidence")) if v.get("evidence") else None
    if kind == "certificate" and not cert_ok(e, org):
        return C.fail("A certificate needs its proof from the evidence shelf: kind \"certificate\", with an end date that hasn't passed.")
    if kind == "document" and e is None:
        return C.fail("Pick the document on your evidence shelf, so you know what you're granting.")
    code = v.get("list_code") if v.get("list_code") in LB.BY_CODE and kind == "practice" else ""
    new: dict = {"kind": kind, "status": status, "title": title, "detail": detail, "evidence": e if kind != "practice" else None, "list_code": code, "updated_by_name": C.name_of(me)}
    _make_page(org)
    if item_id:
        r = _item(org, item_id)
        r.update(updated=C.now(), **new)
    else:
        rows = _items(org)
        if len(rows) >= MAX_ITEMS:
            return C.fail("A trust page holds %d lines. Take one off first." % MAX_ITEMS)
        r = app_tables.trust_items.add_row(org=org, seq=max([int(x["seq"] or 0) for x in rows] or [0]) + 1, shown=None, published_by_name="", updated=C.now(), is_demo=False, **new)
    W.log(org, me, "Wrote a trust page line", title, "Visitors see it once it is published.")
    return C.ok(id=r.get_id())


@anvil.server.callable(require_user=True)
def publish_trust_item(item_id, on):
    me, org, m, p = W.ctx("approve")
    r = _item(org, item_id)
    if on:
        problem = claim_problem(r["kind"], r["status"], r["title"], r["detail"])
        if problem:
            return C.fail(problem)
        if r["kind"] == "certificate" and not cert_ok(r["evidence"], org):
            return C.fail("The proof of this certificate is missing or has ended. Renew it on the evidence shelf first.")
        r.update(shown=_copy(r), published_at=C.now(), published_by_name=C.name_of(me))
    else:
        r["shown"], r["published_at"], r["published_by_name"] = None, None, ""
    W.log(org, me, "Published a trust page line" if on else "Took a line off the trust page", r["title"], KINDS[r["kind"]])
    return C.ok()


@anvil.server.callable(require_user=True)
def delete_trust_item(item_id):
    me, org, m, p = W.ctx("edit")
    r = _item(org, item_id)
    if r["shown"] and not p["can_approve"]:
        return C.fail("Visitors can read this line. Someone with the approve right takes it off first.")
    if any(q["status"] in ("open", "granted") for q in app_tables.trust_requests.search(org=org, item=r)):
        return C.fail("Someone asked for this document. Answer or close their request first.")
    for q in list(app_tables.trust_requests.search(org=org, item=r)):
        q["item"] = None
    W.log(org, me, "Removed a trust page line", r["title"])
    r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def move_trust_item(item_id, up):
    me, org, m, p = W.ctx("edit")
    r, rows = _item(org, item_id), _items(org)
    i = rows.index(r)
    j = i - 1 if up else i + 1
    if 0 <= j < len(rows):
        rows[i], rows[j] = rows[j], rows[i]
        for n, x in enumerate(rows, 1):
            if x["seq"] != n:
                x["seq"] = n
    return C.ok()


@anvil.server.callable(require_user=True)
def set_trust_page(live=None, intro=None):
    me, org, m, p = W.ctx("manage")
    pg = _make_page(org)
    if intro is not None:
        intro = C.text(intro, 800, multiline=True)
        problem = claim_problem("practice", "underway", intro)
        if problem:
            return C.fail(problem)
        if intro != (pg["intro"] or ""):
            pg.update(intro=intro, updated=C.now())
            W.log(org, me, "Changed the trust page's welcome text", org["name"], intro[:200])
    if live is not None and bool(live) != bool(pg["live"]):
        if live and not any(r["shown"] for r in _items(org)):
            return C.fail("Publish at least one line first.")
        pg.update(live=bool(live), updated=C.now())
        W.log(org, me, "Opened the trust page" if live else "Closed the trust page", org["name"])
    return C.ok()


@anvil.server.callable(require_user=True)
def decide_trust_request(request_id, decision, reply="", link=""):
    """grant (with a link to the file, 30 days) | refuse | close (ends a grant, or clears a request)"""
    me, org, m, p = W.ctx("approve")
    r = C.row_by_id(app_tables.trust_requests, request_id)
    if r is None or r["org"] != org:
        raise anvil.server.PermissionDenied("That request isn't in this workspace.")
    reply, link = C.text(reply, 600, multiline=True), C.text(link, 600)
    if decision == "grant":
        if not link.lower().startswith("https://"):
            return C.fail("Give the link they should open. It has to start with https://.")
        r.update(status="granted", link=link, until=dt.date.today() + dt.timedelta(days=GRANT_DAYS))
    elif decision == "refuse":
        r.update(status="refused", link="", until=None)
    elif decision == "close":
        r.update(status="closed", link="", until=None)
    else:
        return C.fail("Unknown decision.")
    r.update(reply=reply, decided_at=C.now(), decided_by_name=C.name_of(me))
    W.log(org, me, {"grant": "Granted a document request", "refuse": "Refused a document request", "close": "Closed a document request"}[decision],
          r["item"]["title"] if r["item"] is not None else "", "%s, %s." % (r["name"], r["company"]))
    return C.ok()


@anvil.server.callable(require_user=True)
def delete_trust_request(request_id):
    """Takes the person's name off our records too: the audit log keeps only that a request was removed."""
    me, org, m, p = W.ctx("manage")
    r = C.row_by_id(app_tables.trust_requests, request_id)
    if r is not None and r["org"] == org:
        r.delete()
        W.log(org, me, "Deleted a document request", "")
    return C.ok()


# ------------------------------------------------------------------ the visitor's side (no account)
def _public_page(token):
    token = token if isinstance(token, str) else ""
    pg = app_tables.trust_pages.get(token=token) if 12 <= len(token) <= 40 else None
    return pg if pg is not None and pg["live"] and pg["org"] is not None else None


def public_dict(pg):
    org, out, newest = pg["org"], [], None
    for r in _items(org):
        s = r["shown"]
        if not s:
            continue
        line = {"kind": s["kind"], "status": s["status"], "title": s["title"], "detail": s["detail"]}
        if s["kind"] == "certificate":
            e = C.row_by_id(app_tables.evidence, s.get("evidence"))
            if not cert_ok(e, org):
                continue
            line.update(proof=e["title"], until=C.iso(e["expires"]), link=(e["link"] or "") if e["share"] else "")
        if s["kind"] == "document":
            line["id"] = r.get_id()
        out.append(line)
        newest = max(x for x in (newest, r["published_at"]) if x is not None) if r["published_at"] or newest else None
    return C.ok(company=org["name"], product=org["product"] or "", intro=pg["intro"] or "", example=bool(org["is_sample"]), rows=out, updated=C.iso(newest))


@anvil.server.callable
def open_trust(token):
    if C.rate_limited("trust_open", 90, 600):
        return C.fail("Too many tries. Wait a few minutes.")
    pg = _public_page(token)
    return public_dict(pg) if pg is not None else C.fail(CLOSED)


@anvil.server.callable
def ask_document(token, item_id, name, company, why):
    """A visitor asks for a document. Kept: the name, the company and the reason they typed. Returns their private link's token."""
    pg = _public_page(token)
    if pg is None:
        return C.fail(CLOSED)
    org = pg["org"]
    r = C.row_by_id(app_tables.trust_items, item_id)
    if r is None or r["org"] != org or not r["shown"] or r["shown"]["kind"] != "document":
        return C.fail("That document isn't offered any more.")
    name, company, why = C.text(name, 80), C.text(company, 80), C.text(why, 500, multiline=True)
    if len(name) < 2 or len(company) < 2:
        return C.fail("Write your name and your company, so they know who asks.")
    if len(why) < 8:
        return C.fail("Say in a sentence what you need it for.")
    if C.rate_limited("trust_ask", 6, 3600) or len(app_tables.trust_requests.search(org=org, status="open")) >= MAX_OPEN_REQUESTS:
        return C.fail("There are a lot of open requests. Please contact the company directly.")
    q = app_tables.trust_requests.add_row(org=org, item=r, name=name, company=company, why=why, token=pysecrets.token_urlsafe(20), status="open", reply="", link="", until=None,
                                          created=C.now(), decided_by_name="", is_demo=False)
    W.log(org, None, "A visitor asked for a document", r["title"], "From %s." % company)
    return C.ok(ask=q["token"])


@anvil.server.callable
def open_request(ask):
    """What the person who asked sees on their private link. It never names who decided."""
    if C.rate_limited("trust_open", 90, 600):
        return C.fail("Too many tries. Wait a few minutes.")
    ask = ask if isinstance(ask, str) else ""
    q = app_tables.trust_requests.get(token=ask) if 20 <= len(ask) <= 60 else None
    if q is None:
        return C.fail("This request isn't here any more.")
    pg = _page(q["org"])
    over = q["status"] == "granted" and q["until"] and q["until"] < dt.date.today()
    st = "closed" if over else q["status"]
    return C.ok(company=q["org"]["name"], document=q["item"]["title"] if q["item"] is not None else "", state=st, reply=q["reply"] or "", link=q["link"] if st == "granted" else "",
                until=C.iso(q["until"]) if st == "granted" else None, asked=C.iso(q["created"]), token=pg["token"] if pg is not None and pg["live"] else "")
