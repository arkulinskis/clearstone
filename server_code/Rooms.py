"""Client answer rooms: one private link per client with approved answers to that client's own questions.

How it works
- Someone who can edit loads the client's questions (paste, .csv or .xlsx, or our own buyer question map). Match.py suggests
  answers we already approved; a person picks or writes each answer.
- Only someone with the approve right puts an answer in front of a client. A client never sees a draft, an unapproved change, who works
  on what, or evidence that isn't marked as shareable or that has expired.
- Owners and admins open and close the link, change it, set an end date and an access code. Everything is in the audit log.
- Taking away someone's approve right leaves the answers they approved in place, with their name (the user's rule).

Status of a row: open (no answer yet) | draft (written, waits for approval) | approved. `approved_text` is what the client reads; editing
`answer` afterwards makes a draft and the client keeps reading the last approved text until the change is approved.

Paid (Pack): more than one live room at a time, answers written into the client's own Excel file, and our Excel file and print page. The plain CSV is always free.
"""
import csv
import datetime as dt
import hashlib
import hmac
import io
import re
import secrets as pysecrets
import typing

import anvil
import anvil.server
import anvil.users
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Docs as D
from . import Evidence as EV
from . import Library as LB
from . import Match
from . import Pack
from . import Plan
from . import Sheets
from . import Workspace as W

MAX_ROWS, MAX_ROOMS, MAX_ASKS = 400, 100, 25
CODE_TRIES, CODE_LOCK = 12, dt.timedelta(minutes=15)
CLOSED = "This answer room isn't open. Ask the person who sent you the link."


# ------------------------------------------------------------------ helpers
def _room(org, room_id):
    r = C.row_by_id(app_tables.rooms, room_id)
    if r is None or r["org"] != org:
        raise anvil.server.PermissionDenied("That answer room isn't in this workspace.")
    return r


def _row(org, row_id):
    r = C.row_by_id(app_tables.room_rows, row_id)
    if r is None or r["org"] != org:
        raise anvil.server.PermissionDenied("That question isn't in this workspace.")
    return r


def _label(room):
    return room["title"] or "Answer room"


def _rows(room):
    return list(app_tables.room_rows.search(tables.order_by("seq"), room=room))


def is_open(room, today=None):
    return bool(room["live"]) and not (room["expires"] and room["expires"] < (today or dt.date.today()))


def _counts(rows):
    ap = len([r for r in rows if r["approved_text"]])
    return {"total": len(rows), "approved": ap, "draft": len([r for r in rows if r["status"] == "draft"]),
            "open": len([r for r in rows if r["status"] == "open"]),
            "asked": len([r for r in rows if r["from_buyer"] and r["status"] == "open"]),
            "pct": int(round(100.0 * ap / len(rows))) if rows else 0}


def room_dict(room, rows=None):
    rows = _rows(room) if rows is None else rows
    cl = room["client"]
    return {"id": room.get_id(), "title": _label(room), "intro": room["intro"] or "", "live": bool(room["live"]),
            "open": is_open(room), "expires": C.iso(room["expires"]), "token": room["token"],
            "client_id": cl.get_id() if cl is not None else "", "client": cl["name"] if cl is not None else "",
            "has_code": bool(room["code_hash"]), "opens": int(room["opens"] or 0), "last_open": C.iso(room["last_open"]),
            "created": C.iso(room["created"]), "by": room["created_by_name"] or "", "counts": _counts(rows)}


def _approved_library(org):
    return {a["code"]: a for a in app_tables.answers.search(org=org) if a["approved_text"]}


def _sources(org, room, answers):
    """Everything an answer can come from: {key: dict} and the word index over it."""
    src, entries = {}, []
    for q in LB.QUESTIONS:
        a = answers.get(q["code"])
        src[q["code"]] = {"key": q["code"], "from": "Buyer question " + q["code"], "question": q["question"],
                          "text": a["approved_text"] if a else "", "at": C.iso(a["approved_at"]) if a else None,
                          "by": (a["approved_by_name"] or "") if a else "",
                          "late": bool(a and a["review_by"] and a["review_by"] < dt.date.today())}
        entries.append((q["code"], q["question"], q.get("good_answer", "")))
    seen = set()
    for r in app_tables.room_rows.search(tables.order_by("approved_at", ascending=False), org=org):
        if not r["approved_text"] or r["room"] == room or r["room"] is None:
            continue
        sig = (r["question"].lower(), r["approved_text"])
        if sig in seen or len(seen) >= 400:
            continue
        seen.add(sig)
        key = "r:" + r.get_id()
        src[key] = {"key": key, "from": "Written for " + _label(r["room"]), "question": r["question"], "text": r["approved_text"],
                    "at": C.iso(r["approved_at"]), "by": r["approved_by_name"] or "", "late": False}
        entries.append((key, r["question"], ""))
    return src, Match.Index(entries)


def _suggest(index, src, question):
    out = []
    for score, key in index.rank(question, limit=5):
        s = dict(src[key])
        s.update({"score": score, "label": Match.label(score), "ready": bool(s["text"])})
        out.append(s)
    out.sort(key=lambda s: (not s["ready"], -s["score"]))
    return out[:3]


def _source_now(org, source):
    """(approved text, approved at) of a row's source today, or (None, None)."""
    if not source:
        return None, None
    if source.startswith("r:"):
        r = C.row_by_id(app_tables.room_rows, source[2:])
        if r is None or r["org"] != org:
            return None, None
        return r["approved_text"] or None, r["approved_at"]
    a = app_tables.answers.get(org=org, code=source)
    return (a["approved_text"] or None, a["approved_at"]) if a is not None else (None, None)


# ------------------------------------------------------------------ rooms
@anvil.server.callable(require_user=True)
def get_rooms(client_id=None):
    me, org, m, p = W.ctx()
    cl = Plan.get_client(org, client_id)
    by_room: dict = {}
    for r in app_tables.room_rows.search(org=org):
        if r["room"] is not None:
            by_room.setdefault(r["room"].get_id(), []).append(r)
    rows = [r for r in app_tables.rooms.search(tables.order_by("created", ascending=False), org=org)
            if cl is None or r["client"] == cl]
    clients = [[c["name"], c.get_id()] for c in app_tables.clients.search(tables.order_by("name"), org=org, archived=False)]
    return {"ws": W.ws_dict(me), "rooms": [room_dict(r, by_room.get(r.get_id(), [])) for r in rows], "clients": clients,
            "ready": len(_approved_library(org)), "questions": len(LB.QUESTIONS), "pack": Pack.info(org, me)}


@anvil.server.callable(require_user=True)
def create_room(client_id, title=""):
    me, org, m, p = W.ctx("edit")
    cl = Plan.get_client(org, client_id)
    title = C.text(title, 100) or ("Answers for " + cl["name"] if cl is not None else "")
    if len(title) < 3:
        return C.fail("Pick a client, or give the room a title.")
    if len(app_tables.rooms.search(org=org)) >= MAX_ROOMS:
        return C.fail("This workspace has %d answer rooms already. Delete one first." % MAX_ROOMS)
    room = app_tables.rooms.add_row(org=org, client=cl, token=pysecrets.token_urlsafe(18), title=title, intro="", live=False,
                                    expires=None, code_hash="", code_fails=0, created=C.now(), created_by_name=C.name_of(me),
                                    opens=0, is_demo=False)
    W.log(org, me, "Created an answer room", title)
    return C.ok(id=room.get_id())


@anvil.server.callable(require_user=True)
def get_room(room_id):
    me, org, m, p = W.ctx()
    room = _room(org, room_id)
    answers = _approved_library(org)
    src, index = _sources(org, room, answers)
    shelf = [e for e in EV.shelf(org) if not e["archived"]]
    names = {e["id"]: e for e in shelf}
    out = []
    rows = _rows(room)
    states: dict = {}
    for r in rows:
        text, at = _source_now(org, r["source"]) if r["approved_text"] else (None, None)
        newer = bool(text and at and r["approved_at"] and at > r["approved_at"] and text != r["approved_text"])
        ev = [names[i] for i in (r["evidence"] or []) if i in names]
        out.append({"id": r.get_id(), "section": r["section"] or "", "question": r["question"], "answer": r["answer"] or "",
                    "status": r["status"] or "open", "approved_text": r["approved_text"] or "",
                    "approved_by": r["approved_by_name"] or "", "approved_at": C.iso(r["approved_at"]),
                    "source": r["source"] or "", "source_label": src[r["source"]]["from"] if r["source"] in src else "",
                    "newer": newer, "from_buyer": bool(r["from_buyer"]), "updated_by": r["updated_by_name"] or "",
                    "evidence": [{"id": e["id"], "title": e["title"], "fresh": e["fresh"], "share": e["share"]} for e in ev],
                    "suggest": _suggest(index, src, r["question"]) if not r["approved_text"] and not (r["answer"] or "").strip() else [],
                    "basis": _basis_now(org, r, states),
                    "can_edit": p["can_edit"], "can_approve": p["can_approve"]})
    return {"ws": W.ws_dict(me), "room": room_dict(room, rows), "rows": out, "ready": len(answers), "pack": Pack.info(org, me),
            "shelf": [{"id": e["id"], "title": e["title"], "fresh": e["fresh"], "share": e["share"]} for e in shelf]}


@anvil.server.callable(require_user=True)
def update_room(room_id, title, intro, expires, code=None):
    """code: None = leave the access code as it is, "" = no code, text = the new code."""
    me, org, m, p = W.ctx("manage")
    room = _room(org, room_id)
    title = C.text(title, 100)
    if len(title) < 3:
        return C.fail("Give the room a title (at least 3 characters).")
    day = None
    if expires:
        try:
            day = dt.date.fromisoformat(str(expires)[:10])
        except ValueError:
            return C.fail("That end date doesn't look right.")
    new = {"title": title, "intro": C.text(intro, 1200, multiline=True), "expires": day}
    if code is not None:
        code = C.text(code, 60)
        if code and len(code) < 6:
            return C.fail("Make the access code at least 6 characters.")
        new.update(code_hash=_hash(code) if code else "", code_fails=0, code_fail_at=None)
    room.update(**new)
    W.log(org, me, "Changed an answer room", title, "Ends %s.%s" % (day or "when you close it", "" if code is None else
                                                                   " Access code %s." % ("set" if code else "removed")))
    return C.ok()


@anvil.server.callable(require_user=True)
def set_room_live(room_id, live):
    me, org, m, p = W.ctx("manage")
    room = _room(org, room_id)
    if live and not room["live"]:
        if room["expires"] and room["expires"] < dt.date.today():
            return C.fail("The end date has passed. Change it first.")
        if not any(r["approved_text"] for r in _rows(room)):
            return C.fail("Approve at least one answer before you open the room.")
        others = [r for r in app_tables.rooms.search(org=org, live=True) if r != room]
        if len(others) >= Pack.FREE_ROOMS and not Pack.unlocked(org, me):
            return dict(C.fail("One answer room can be open at a time for free. Close the other one, or get the Buyer Room pack."), locked=True)
    if bool(room["live"]) != bool(live):
        room["live"] = bool(live)
        W.log(org, me, "Opened an answer room" if live else "Closed an answer room", _label(room))
    return C.ok()


@anvil.server.callable(require_user=True)
def new_room_link(room_id):
    me, org, m, p = W.ctx("manage")
    room = _room(org, room_id)
    room["token"] = pysecrets.token_urlsafe(18)
    W.log(org, me, "Changed an answer room's link", _label(room), "The old link stopped working.")
    return C.ok(token=room["token"])


@anvil.server.callable(require_user=True)
def delete_room(room_id):
    me, org, m, p = W.ctx("manage")
    room = _room(org, room_id)
    W.log(org, me, "Deleted an answer room", _label(room), "%d questions." % len(app_tables.room_rows.search(room=room)))
    for r in list(app_tables.room_rows.search(room=room)):
        r.delete()
    room.delete()
    return C.ok()


# ------------------------------------------------------------------ questions in a room
def _add(org, room, me, found):
    """found: [(section, question)]. Skips ones the room has already. Returns (added, skipped, over the limit)."""
    rows = _rows(room)
    have = {re.sub(r"\W+", " ", r["question"].lower()).strip() for r in rows}
    seq = int(max([r["seq"] or 0 for r in rows] or [0]))
    added = skipped = over = 0
    for section, question in found:
        sig = re.sub(r"\W+", " ", question.lower()).strip()
        if sig in have:
            skipped += 1
            continue
        if len(rows) + added >= MAX_ROWS:
            over += 1
            continue
        have.add(sig)
        seq, added = seq + 1, added + 1
        app_tables.room_rows.add_row(org=org, room=room, seq=seq, section=section, question=question, source="", answer="",
                                     status="open", approved_text="", approved_by_name="", evidence=[], from_buyer=False,
                                     updated=C.now(), updated_by_name=C.name_of(me), is_demo=False)
    return added, skipped, over


def _added_reply(org, me, room, found, how):
    if not found:
        return C.fail("No questions found. Put one question on each line.")
    added, skipped, over = _add(org, room, me, found)
    if added:
        W.log(org, me, "Loaded client questions", _label(room), "%d questions, %s." % (added, how))
    return C.ok(added=added, skipped=skipped, over=over)


@anvil.server.callable(require_user=True)
def add_room_questions(room_id, pasted):
    me, org, m, p = W.ctx("edit")
    return _added_reply(org, me, _room(org, room_id), Sheets.questions_from_text(str(pasted or "")[:200000]), "pasted")


@anvil.server.callable(require_user=True)
def add_room_file(room_id, media):
    me, org, m, p = W.ctx("edit")
    room = _room(org, room_id)
    try:
        found = Sheets.questions_from_file(media)
    except Sheets.BadFile as e:
        return C.fail(str(e))
    return _added_reply(org, me, room, found, "from a file")


@anvil.server.callable(require_user=True)
def add_room_library(room_id):
    """For a client who sends no questionnaire: our buyer questions that already have an approved answer."""
    me, org, m, p = W.ctx("edit")
    room = _room(org, room_id)
    answers = _approved_library(org)
    if not answers:
        return C.fail("No approved answers yet. Approve some under Buyer questions first.")
    qs = [q for q in LB.QUESTIONS if q["code"] in answers]
    added, skipped, over = _add(org, room, me, [(q.get("theme", ""), q["question"]) for q in qs])
    by_q = {q["question"]: q["code"] for q in qs}
    for r in _rows(room):
        code = by_q.get(r["question"])
        if code and r["status"] == "open" and not r["from_buyer"]:
            _fill(r, me, p, answers[code]["approved_text"], code)
    if added:
        W.log(org, me, "Loaded client questions", _label(room), "%d from our own approved answers." % added)
    return C.ok(added=added, skipped=skipped, over=over)


def _fill(r, me, p, text, source):
    """Put a text on a row. With the approve right it is approved on the spot; otherwise it waits as a draft."""
    r.update(answer=text, source=source, basis=None, status="draft", updated=C.now(), updated_by_name=C.name_of(me))
    if p["can_approve"]:
        _approve(r, me)


def _approve(r, me):
    r.update(status="approved", approved_text=r["answer"], approved_by=me, approved_by_name=C.name_of(me), approved_at=C.now())


@anvil.server.callable(require_user=True)
def set_room_row(row_id, action, value=None):
    """action: use (value = source key) | answer (text) | approve | withdraw | evidence (ids) | question (text) | delete"""
    me, org, m, p = W.ctx("approve" if action in ("approve", "withdraw") else "edit")
    r = _row(org, row_id)
    room = r["room"]
    target = "%s: %s" % (_label(room), r["question"][:80])
    if action == "use":
        text, _ = _source_now(org, value if isinstance(value, str) else "")
        if not text:
            return C.fail("That answer isn't approved yet. Approve it under Buyer questions first, or write one here.")
        _fill(r, me, p, text, value)
        W.log(org, me, "Approved a client answer" if p["can_approve"] else "Reused an answer", target, text[:200])
    elif action == "answer":
        text = C.text(value, 4000, multiline=True)
        if text == (r["answer"] or ""):
            return C.ok(row_status=r["status"])
        same = text and text == r["approved_text"]
        r.update(answer=text, status="approved" if same else "draft" if text else "open", updated=C.now(),
                 updated_by_name=C.name_of(me))
        if not same:
            W.log(org, me, "Wrote a client answer", target, text[:200])
    elif action == "approve":
        if not (r["answer"] or "").strip():
            return C.fail("Write an answer first.")
        _approve(r, me)
        W.log(org, me, "Approved a client answer", target, r["answer"][:200])
    elif action == "withdraw":
        if r["approved_text"]:
            W.log(org, me, "Withdrew a client answer", target, "Was approved by %s." % (r["approved_by_name"] or "someone"))
        r.update(status="draft" if (r["answer"] or "").strip() else "open", approved_text="", approved_by=None,
                 approved_by_name="", approved_at=None)
    elif action == "evidence":
        ids = []
        for i in list(value or [])[:12]:
            ids.append(EV.get_row(org, i).get_id())
        r.update(evidence=ids, updated=C.now(), updated_by_name=C.name_of(me))
        W.log(org, me, "Changed the evidence on a client answer", target, "%d attached." % len(ids))
    elif action == "question":
        text = C.text(value, 1000, multiline=True)
        if len(text) < 4:
            return C.fail("Write the question.")
        r["question"] = text
        W.log(org, me, "Reworded a client question", target, text[:200])
    elif action == "delete":
        W.log(org, me, "Removed a client question", target)
        r.delete()
        return C.ok()
    else:
        return C.fail("Unknown change.")
    return C.ok(row_status=r["status"])


@anvil.server.callable(require_user=True)
def use_close_matches(room_id):
    """Every open question whose best match is close AND approved gets that answer as a DRAFT, for a person to read and approve."""
    me, org, m, p = W.ctx("edit")
    room = _room(org, room_id)
    src, index = _sources(org, room, _approved_library(org))
    n = 0
    for r in _rows(room):
        if r["status"] != "open" or r["approved_text"]:
            continue
        best = next(iter(_suggest(index, src, r["question"])), None)
        if best and best["ready"] and best["score"] >= Match.CLOSE:
            r.update(answer=best["text"], source=best["key"], status="draft", updated=C.now(), updated_by_name=C.name_of(me))
            n += 1
    if n:
        W.log(org, me, "Drafted client answers from close matches", _label(room), "%d drafts, waiting for approval." % n)
    return C.ok(drafted=n)


# ------------------------------------------------------------------ a draft from the plan itself
MAX_BASIS = 4


def _item_states(org, cache):
    if "rows" not in cache:
        cache["rows"] = {r["code"]: r["status"] or "open" for r in app_tables.item_state.search(org=org, client=None)}
    return cache["rows"]


def _basis_now(org, r, cache):
    """The plan items a draft was written from, with how they stand today: an item somebody reopened makes the answer worth another look."""
    out = []
    for code in (r["basis"] or {}).get("items", []) if r["basis"] else []:
        if code in LB.ITEMS:
            c, it = LB.ITEMS[code]
            st = _item_states(org, cache).get(code, "open")
            out.append({"code": code, "title": it["title"], "list_code": c["code"], "verified": st == "verified", "reopened": st not in ("done", "verified")})
    return out


def _plan_draft(question, qx, states, proofs):
    """(text, item codes, evidence ids) made only from work that is ticked in the plan, or None. It says what was done, never more."""
    lists = []
    for score, code in qx.rank(question, limit=2):
        lists += [c for c in next(q for q in LB.QUESTIONS if q["code"] == code).get("covered_by", []) if c not in lists]
    done = [(it["code"], it["title"], it["evidence"]) for code in lists if code in LB.BY_CODE for it in LB.BY_CODE[code]["items"] if states.get(it["code"]) in ("done", "verified")]
    if not done:
        return None
    ranked = [k for _, k in Match.Index(done).rank(question, limit=MAX_BASIS, floor=0.12)]
    if not ranked:   # the checklist fits, no single item does: the ones a second person verified say most
        ranked = [d[0] for d in sorted(done, key=lambda d: states[d[0]] != "verified")][:MAX_BASIS]
    lines = ["%s%s" % (LB.ITEMS[k][1]["title"], " (checked by a second person)" if states[k] == "verified" else "") for k in ranked]
    ev = []
    for k in ranked:
        ev += [i for i in proofs.get(k, []) if i not in ev]
    return "Done, from our plan:\n" + "\n".join("- " + x for x in lines), ranked, ev[:6]


@anvil.server.callable(require_user=True)
def draft_from_plan(room_id):
    """Every open question without an approved answer that fits gets a DRAFT made from ticked items, with links to them and their evidence.
    A person rewrites and approves it; nothing here reaches the client by itself."""
    me, org, m, p = W.ctx("edit")
    room = _room(org, room_id)
    src, index = _sources(org, room, _approved_library(org))
    qx = Match.Index([(q["code"], q["question"], q.get("good_answer", "")) for q in LB.QUESTIONS])
    states, proofs = _item_states(org, {}), {}
    for u in app_tables.evidence_use.search(org=org, client=None):
        e = u["evidence"]
        if e is not None and not e["archived"] and EV.freshness(e["expires"])[0] != "expired":
            proofs.setdefault(u["code"], []).append(e.get_id())
    n = left = 0
    for r in _rows(room):
        if r["status"] != "open" or r["approved_text"] or (r["answer"] or "").strip():
            continue
        best = next(iter(_suggest(index, src, r["question"])), None)
        if best and best["ready"] and best["score"] >= Match.CLOSE:
            continue   # an approved answer fits better: "Draft close matches" uses it
        got = _plan_draft(r["question"], qx, states, proofs)
        if got is None:
            left += 1
            continue
        r.update(answer=got[0], source="", status="draft", basis={"items": got[1]}, evidence=got[2] or list(r["evidence"] or []), updated=C.now(), updated_by_name=C.name_of(me))
        n += 1
    if n:
        W.log(org, me, "Drafted client answers from the plan", _label(room), "%d drafts, waiting for a person to rewrite and approve." % n)
    return C.ok(drafted=n, left=left)


# ------------------------------------------------------------------ what the client sees (public, by link)
def _hash(code, salt=None):
    salt = salt or pysecrets.token_hex(8)
    return salt + "$" + hashlib.pbkdf2_hmac("sha256", code.encode("utf-8"), salt.encode("utf-8"), 60000).hex()


def _code_ok(room, code):
    stored = room["code_hash"] or ""
    return hmac.compare_digest(stored, _hash(code or "", stored.split("$")[0]))


def _public_room(token):
    """The open room behind a link, or None. Never says why it isn't there."""
    token = token if isinstance(token, str) else ""
    room = app_tables.rooms.get(token=token) if 20 <= len(token) <= 60 else None
    return room if room is not None and is_open(room) else None


def _enter(token, code):
    """(room, None) or (None, reply for the page)."""
    if C.rate_limited("room_open", 60, 600):
        return None, C.fail("Too many tries. Wait a few minutes.")
    room = _public_room(token)
    if room is None:
        return None, C.fail(CLOSED)
    if room["code_hash"]:
        locked = (room["code_fails"] or 0) >= CODE_TRIES and room["code_fail_at"] and C.now() - room["code_fail_at"] < CODE_LOCK
        if locked:
            return None, dict(C.fail("Too many wrong codes. Try again in 15 minutes."), need_code=True)
        if not code:
            return None, dict(C.fail(""), need_code=True)
        if not _code_ok(room, C.text(code, 60)):
            fresh = room["code_fail_at"] and C.now() - room["code_fail_at"] < CODE_LOCK
            room.update(code_fails=(room["code_fails"] or 0) + 1 if fresh else 1, code_fail_at=C.now())
            return None, dict(C.fail("That code isn't right."), need_code=True)
        if room["code_fails"]:
            room["code_fails"] = 0
    return room, None


def _shown_evidence(org):
    """{id: row} of the evidence a client may know about: marked as shareable, not archived, not expired."""
    today = dt.date.today()
    return {e.get_id(): e for e in app_tables.evidence.search(org=org, archived=False, share=True)
            if EV.freshness(e["expires"], today)[0] != "expired"}


def _public(room):
    org = room["org"]
    shown = _shown_evidence(org)
    rows, waiting, proof = [], [], {}
    for r in _rows(room):
        if not r["approved_text"]:
            waiting.append({"question": r["question"], "asked_here": bool(r["from_buyer"])})
            continue
        ev = [shown[i] for i in (r["evidence"] or []) if i in shown]
        for e in ev:
            proof[e.get_id()] = e
        rows.append({"section": r["section"] or "", "question": r["question"], "answer": r["approved_text"],
                     "approved": C.iso(r["approved_at"]), "evidence": [e["title"] for e in ev]})
    return {"ok": True, "title": _label(room), "intro": room["intro"] or "", "company": org["name"], "product": org["product"] or "",
            "example": bool(org["is_sample"]), "expires": C.iso(room["expires"]), "rows": rows, "waiting": waiting,
            "updated": max([r["approved"] or "" for r in rows] or [""]),
            "evidence": [{"title": e["title"], "kind": EV.KINDS.get(e["kind"] or "other", "Other"), "link": e["link"] or "",
                          "issued": C.iso(e["issued"]), "expires": C.iso(e["expires"])}
                         for e in sorted(proof.values(), key=lambda e: e["title"].lower())]}


@anvil.server.callable
def open_room(token, code=""):
    room, problem = _enter(token, code)
    if problem:
        return problem
    seen = anvil.server.session.get("rooms_seen") or []
    if room.get_id() not in seen:   # one count per visit, and none for the team itself
        if W.member_row(room["org"], anvil.users.get_user()) is None:
            room.update(opens=int(room["opens"] or 0) + 1, last_open=C.now())
        typing.cast(dict, anvil.server.session)["rooms_seen"] = seen + [room.get_id()]
    return _public(room)


@anvil.server.callable
def ask_in_room(token, code, question):
    """A follow-up question from the client. No name or email is asked for or kept."""
    room, problem = _enter(token, code)
    if problem:
        return problem
    question = C.text(question, 600, multiline=True)
    if len(question) < 8:
        return C.fail("Write your question in a full sentence.")
    if C.rate_limited("room_ask", 8, 3600) or len(app_tables.room_rows.search(room=room, from_buyer=True, status="open")) >= MAX_ASKS:
        return C.fail("There are a lot of open questions already. Please wait for answers to those first.")
    rows = _rows(room)
    if len(rows) >= MAX_ROWS:
        return C.fail("This room is full. Please ask your contact directly.")
    app_tables.room_rows.add_row(org=room["org"], room=room, seq=int(max([r["seq"] or 0 for r in rows] or [0])) + 1,
                                 section="Asked in this room", question=question, source="", answer="", status="open",
                                 approved_text="", approved_by_name="", evidence=[], from_buyer=True, updated=C.now(),
                                 updated_by_name="", is_demo=False)
    W.log(room["org"], None, "A client asked a question", _label(room), question[:200])
    return _public(room)


# ------------------------------------------------------------------ files for the client
def _export_rows(org, room):
    """These files go to the client, so they name only the evidence the client may see."""
    names = {i: e["title"] for i, e in _shown_evidence(org).items()}
    return [[r["section"] or "", r["question"], r["approved_text"] or "", C.public_name(r["approved_by"], r["approved_by_name"]) if r["approved_text"] else "",
             (C.iso(r["approved_at"]) or "")[:10], "; ".join(names.get(i, "") for i in (r["evidence"] or []) if i in names)]
            for r in _rows(room)]


HEAD = ["Section", "Question", "Answer", "Approved by", "Approved on", "Evidence"]


@anvil.server.callable(require_user=True)
def export_room(room_id, fmt="csv"):
    """csv (free) | xlsx | html (Buyer Room pack). Only approved answers are filled in, in the client's own order."""
    me, org, m, p = W.ctx()
    room = _room(org, room_id)
    if fmt not in ("csv", "xlsx", "html"):
        return C.fail("Unknown file type.")
    if fmt != "csv" and not Pack.unlocked(org, me):
        return dict(C.fail("The client-ready Excel and print files are part of the Buyer Room pack. The CSV is free."), locked=True)
    rows = _export_rows(org, room)
    if not rows:
        return C.fail("Add the client's questions first.")
    slug = "".join(ch if ch.isalnum() else "-" for ch in _label(room).lower()).strip("-")[:50] or "answers"
    if fmt == "csv":
        buf = io.StringIO()
        w = csv.writer(buf)
        w.writerow(HEAD)
        for r in rows:
            w.writerow([W.safe_cell(c) for c in r])
        media = anvil.BlobMedia("text/csv", ("\ufeff" + buf.getvalue()).encode("utf-8"), name=slug + ".csv")
    elif fmt == "xlsx":
        media = anvil.BlobMedia("application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                                Sheets.write_xlsx(_label(room), HEAD, rows, [22, 52, 80, 22, 14, 36]), name=slug + ".xlsx")
    else:
        media = anvil.BlobMedia("text/html", _html(org, room, rows, me).encode("utf-8"), name=slug + ".html")
    W.log(org, me, "Downloaded client answers", _label(room), "%s, %d of %d answered." % (fmt.upper(), len([r for r in rows if r[2]]), len(rows)))
    return media


@anvil.server.callable(require_user=True)
def fill_room_file(room_id, media):
    """Buyer Room pack: the client's own Excel file with the approved answers written in. The file is not kept."""
    me, org, m, p = W.ctx()
    room = _room(org, room_id)
    if not Pack.unlocked(org, me):
        return dict(C.fail("Filling in the client's own Excel file is part of the Buyer Room pack. The CSV is free."), locked=True)
    if media is None or not (getattr(media, "name", "") or "").lower().endswith(".xlsx"):
        return C.fail("Choose the client's .xlsx file. For another type, copy the answers from the CSV.")
    answers = {}
    for sec, q, a, by, on, ev in _export_rows(org, room):
        key = Sheets.same_question(q)
        if key and not (answers.get(key) or ("",))[0]:
            answers[key] = (a or "", ev or "")
    try:
        data, filled, found, left = Sheets.fill_xlsx(media.get_bytes(), answers)
    except Sheets.BadFile as e:
        return C.fail(str(e))
    if not found:
        return C.fail("None of this room's questions are in that file. Load the file into the room first, with Add questions.")
    if not filled:
        return C.fail("Nothing was written: the answer cells are already filled, are drop-downs, or the answers aren't approved yet.")
    W.log(org, me, "Filled in a client's file", _label(room), "%d of %d questions." % (filled, found))
    name = re.sub(r"(?i)\.xlsx$", "", media.name)[:80] + " answered.xlsx"
    return C.ok(filled=filled, found=found, left=left, media=anvil.BlobMedia(
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", data, name=name))


def _html(org, room, rows, me=None):
    from html import escape as e
    out = ["<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'><title>",
           e(_label(room)), "</title><style>body{font:15px/1.6 system-ui,'Segoe UI',Arial,sans-serif;color:#1f2937;max-width:780px;margin:44px auto;padding:0 24px}",
           "h1{font-size:2rem;letter-spacing:-.02em;margin:0 0 4px}h2{font-size:1.15rem;margin:36px 0 6px;padding-bottom:6px;border-bottom:2px solid #1f2937}",
           ".m{color:#5b6577;font-size:.85rem}.q{padding:14px 0;border-top:1px solid #e3e8ef;break-inside:avoid}.q b{display:block;margin-bottom:4px}",
           ".a{white-space:pre-wrap}.w{color:#a14a00}@media print{body{margin:0}}</style></head><body>", D.strip(me, org), "<h1>", e(_label(room)), "</h1><div class='m'>",
           e(org["name"]), " &middot; ", C.now().strftime("%d %B %Y"), "</div>"]
    if room["intro"]:
        out.append("<p class='a'>%s</p>" % e(room["intro"]))
    last = None
    for sec, q, a, by, on, ev in rows:
        if sec != last and sec:
            out.append("<h2>%s</h2>" % e(sec))
        last = sec
        out.append("<div class='q'><b>%s</b>" % e(q))
        if a:
            out.append("<div class='a'>%s</div><div class='m'>Approved by %s on %s%s</div>" % (e(a), e(by), e(on), ". Evidence: " + e(ev) if ev else ""))
        else:
            out.append("<div class='w'>Answer in progress</div>")
        out.append("</div>")
    out.append("<p class='m'>These are %s's own answers, prepared with Clearstone. They are not an audit, a certification or legal advice.</p></body></html>" % e(org["name"]))
    return "".join(out)
