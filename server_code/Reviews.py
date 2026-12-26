"""Who from outside has read a checklist. An honest record, kept by the app's admin.

A checklist says "Not yet reviewed" until an admin writes down a real person: name, qualification and date. The record holds a fingerprint of the
checklist's words; when the words change, the review lapses by itself and the page says so. No review is ever made up or preloaded."""
import datetime as dt
import hashlib
import json

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Library as LB

_prints: dict = {}


def text_hash(code):
    if code not in _prints:
        c = LB.BY_CODE[code]
        words = [c["title"], c.get("summary", "")] + [[it[k] for k in ("code", "title", "detail", "done_when", "evidence", "refs")] for it in c["items"]]
        _prints[code] = hashlib.sha256(json.dumps(words, ensure_ascii=False).encode("utf-8")).hexdigest()
    return _prints[code]


def _dict(r):
    return {"id": r.get_id(), "code": r["code"], "title": LB.BY_CODE[r["code"]]["title"] if r["code"] in LB.BY_CODE else "", "reviewer": r["reviewer"] or "",
            "qualification": r["qualification"] or "", "reviewed": C.iso(r["reviewed"]), "note": r["note"] or "",
            "current": r["code"] in LB.BY_CODE and r["text_hash"] == text_hash(r["code"])}


def for_list(code):
    """{'state': 'none' | 'current' | 'lapsed', ...} for a checklist page: the newest review that still fits the words, else the newest one."""
    rows = [_dict(r) for r in app_tables.reviews.search(tables.order_by("reviewed", ascending=False), code=code)]
    best = next((r for r in rows if r["current"]), rows[0] if rows else None)
    if best is None:
        return {"state": "none"}
    return {"state": "current" if best["current"] else "lapsed", "reviewer": best["reviewer"], "qualification": best["qualification"], "reviewed": best["reviewed"]}


@anvil.server.callable(require_user=True)
def admin_reviews():
    C.require_admin()
    rows = [_dict(r) for r in app_tables.reviews.search(tables.order_by("reviewed", ascending=False))]
    have = {r["code"] for r in rows if r["current"]}
    return {"rows": rows, "lists": [["%s %s" % (c["code"], c["title"]), c["code"]] for c in LB.CHECKLISTS], "reviewed": len(have), "total": len(LB.CHECKLISTS)}


@anvil.server.callable(require_user=True)
def admin_add_review(code, reviewer, qualification, reviewed, note=""):
    me = C.require_admin()
    if code not in LB.BY_CODE:
        return C.fail("Pick a checklist.")
    reviewer, qualification = C.text(reviewer, 80), C.text(qualification, 120)
    if len(reviewer) < 5 or " " not in reviewer or "@" in reviewer:
        return C.fail("Write the reviewer's full name. It has to be a real person who agreed to be named.")
    if len(qualification) < 3:
        return C.fail("Write their qualification, such as CIPP/C or CISA.")
    try:
        day = dt.date.fromisoformat(str(reviewed or "")[:10])
    except ValueError:
        return C.fail("Pick the day they finished the review.")
    if day > dt.date.today():
        return C.fail("The review can't be in the future.")
    r = app_tables.reviews.add_row(code=code, reviewer=reviewer, qualification=qualification, reviewed=day, text_hash=text_hash(code), note=C.text(note, 300),
                                   created=C.now(), created_by=me, is_demo=False)
    return C.ok(id=r.get_id())


@anvil.server.callable(require_user=True)
def admin_delete_review(review_id):
    C.require_admin()
    r = C.row_by_id(app_tables.reviews, review_id)
    if r is not None:
        r.delete()
    return C.ok()
