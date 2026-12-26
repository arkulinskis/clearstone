"""The evidence shelf: one piece of proof (a policy, a report, a screenshot), kept once and used by many items and
clients, with an expiry date. Clearstone keeps the title, the dates and a link; the file stays in the team's own system.

Rules
- Putting evidence on an item never ticks it, and removing it never unticks it (ticks stay a person's own step).
- Archiving keeps the record of where it was used. Deleting is only possible while nothing uses it.
- `share` decides whether clients in an answer room may see the title, the dates and the link. Off by default.
"""
import csv
import datetime as dt
import io

import anvil
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Match
from . import Plan
from . import Workspace as W

KINDS = {"policy": "Policy or procedure", "report": "Report", "certificate": "Certificate or attestation",
         "screenshot": "Screenshot", "record": "Record or log", "contract": "Contract", "other": "Other"}
SOON_DAYS = 30
MAX_EVIDENCE = 600


def _date(value, what):
    """(date or None, error)"""
    if not value:
        return None, None
    try:
        return dt.date.fromisoformat(str(value)[:10]), None
    except ValueError:
        return None, "%s doesn't look like a date." % what


def freshness(expires, today=None):
    """('none' | 'ok' | 'soon' | 'expired', days left or None)"""
    if expires is None:
        return "none", None
    days = (expires - (today or dt.date.today())).days
    return ("expired" if days < 0 else "soon" if days <= SOON_DAYS else "ok"), days


def item_title(code, row=None):
    if code in LB.ITEMS:
        return LB.ITEMS[code][1]["title"]
    return ((row["custom"] or {}).get("title") if row is not None else "") or code


def ev_dict(e, uses=()):
    st, days = freshness(e["expires"])
    return {"id": e.get_id(), "title": e["title"] or "", "kind": e["kind"] or "other",
            "kind_label": KINDS.get(e["kind"] or "other", "Other"), "link": e["link"] or "", "note": e["note"] or "",
            "owner_id": e["owner"].get_id() if e["owner"] is not None else "",
            "owner_name": C.name_of(e["owner"]) if e["owner"] is not None else "",
            "issued": C.iso(e["issued"]), "expires": C.iso(e["expires"]), "fresh": st, "days": days,
            "share": bool(e["share"]), "archived": bool(e["archived"]), "by": e["created_by_name"] or "",
            "uses": list(uses), "n_uses": len(uses), "n_clients": len({u["client_id"] for u in uses if u["client_id"]})}


def _uses(org):
    """{evidence id: [use dicts]} for the workspace."""
    customs = {}
    for r in app_tables.item_state.search(org=org):
        if r["custom"]:
            customs[(r["client"].get_id() if r["client"] is not None else "", r["code"])] = r
    out: dict = {}
    for u in app_tables.evidence_use.search(org=org):
        if u["evidence"] is None:
            continue
        cid = u["client"].get_id() if u["client"] is not None else ""
        out.setdefault(u["evidence"].get_id(), []).append(
            {"id": u.get_id(), "code": u["code"], "list_code": u["list_code"], "client_id": cid,
             "client": u["client"]["name"] if u["client"] is not None else "",
             "title": item_title(u["code"], customs.get((cid, u["code"])))})
    for v in out.values():
        v.sort(key=lambda x: (x["client"], x["code"]))
    return out


def get_row(org, evidence_id):
    e = C.row_by_id(app_tables.evidence, evidence_id)
    if e is None or e["org"] != org:
        raise anvil.server.PermissionDenied("That evidence isn't in this workspace.")
    return e


def shelf(org):
    """Every piece that isn't archived, freshest problems first."""
    rank = {"expired": 0, "soon": 1, "ok": 2, "none": 3}
    uses = _uses(org)
    out = [ev_dict(e, uses.get(e.get_id(), ())) for e in app_tables.evidence.search(org=org)]
    out.sort(key=lambda e: (e["archived"], rank[e["fresh"]], e["expires"] or "9999", e["title"].lower()))
    return out


def for_list(org, cl, list_code):
    """{item code: [{use_id, title, link, expires, fresh}]} for one checklist in one scope."""
    out: dict = {}
    for u in app_tables.evidence_use.search(org=org, client=cl, list_code=list_code):
        e = u["evidence"]
        if e is None:
            continue
        st, days = freshness(e["expires"])
        out.setdefault(u["code"], []).append({"use_id": u.get_id(), "evidence_id": e.get_id(), "title": e["title"] or "",
                                              "link": e["link"] or "", "expires": C.iso(e["expires"]), "fresh": st,
                                              "days": days})
    return out


# ------------------------------------------------------------------ the page
@anvil.server.callable(require_user=True)
def get_evidence():
    me, org, m, p = W.ctx()
    rows = shelf(org)
    live = [e for e in rows if not e["archived"]]
    linked = sum(e["n_uses"] for e in live)
    return {"ws": W.ws_dict(me), "evidence": rows, "kinds": [[v, k] for k, v in KINDS.items()], "people": Plan.people_of(org),
            "me_id": me.get_id(), "counts": {"nobody": len([e for e in live if not e["owner_id"]]), "mine": len([e for e in live if e["owner_id"] == me.get_id()]), "total": len(live), "uses": linked, "expired": len([e for e in live if e["fresh"] == "expired"]),
                       "soon": len([e for e in live if e["fresh"] == "soon"]),
                       "saved": max(0, linked - len([e for e in live if e["n_uses"]]))}}


@anvil.server.callable(require_user=True)
def save_evidence(evidence_id, vals):
    """Add (evidence_id empty) or change one piece. vals: title, kind, link, note, owner, issued, expires, share."""
    me, org, m, p = W.ctx("edit")
    vals = vals if isinstance(vals, dict) else {}
    title = C.text(vals.get("title"), 140)
    if len(title) < 3:
        return C.fail("Give it a title people will recognise (at least 3 characters).")
    link = C.text(vals.get("link"), 600)
    if link and not link.lower().startswith(("https://", "http://")):
        return C.fail("The link has to start with https://. For anything else, use the note.")
    issued, err = _date(vals.get("issued"), "The date it was made")
    if err:
        return C.fail(err)
    expires, err = _date(vals.get("expires"), "The expiry date")
    if err:
        return C.fail(err)
    if issued and expires and expires < issued:
        return C.fail("It can't expire before it was made.")
    owner = None
    if vals.get("owner"):
        owner = C.row_by_id(app_tables.users, vals.get("owner"))
        if owner is None or W.member_row(org, owner) is None:
            return C.fail("Pick an owner from this workspace.")
    new = {"title": title, "kind": vals.get("kind") if vals.get("kind") in KINDS else "other", "link": link,
           "note": C.text(vals.get("note"), 1000, multiline=True), "owner": owner, "issued": issued, "expires": expires,
           "share": bool(vals.get("share")), "updated": C.now()}
    if evidence_id:
        e = get_row(org, evidence_id)
        was = e["expires"]
        shared = bool(e["share"])
        e.update(**new)
        bits = []
        if was != expires:
            bits.append("Expires %s (was %s)." % (expires or "never", was or "never"))
        if shared != new["share"]:
            bits.append("Clients in an answer room %s." % ("may see it" if new["share"] else "no longer see it"))
        W.log(org, me, "Changed evidence", title, " ".join(bits))
    else:
        if len(app_tables.evidence.search(org=org)) >= MAX_EVIDENCE:
            return C.fail("The shelf holds %d pieces. Delete ones nothing uses first." % MAX_EVIDENCE)
        e = app_tables.evidence.add_row(org=org, archived=False, created=C.now(), created_by_name=C.name_of(me),
                                        is_demo=False, **new)
        W.log(org, me, "Added evidence", title, "Expires %s." % (expires or "never"))
    return C.ok(id=e.get_id())


@anvil.server.callable(require_user=True)
def archive_evidence(evidence_id, archived):
    me, org, m, p = W.ctx("edit")
    e = get_row(org, evidence_id)
    e.update(archived=bool(archived), updated=C.now())
    W.log(org, me, "Archived evidence" if archived else "Brought evidence back", e["title"] or "")
    return C.ok()


@anvil.server.callable(require_user=True)
def delete_evidence(evidence_id):
    me, org, m, p = W.ctx("manage")
    e = get_row(org, evidence_id)
    if len(app_tables.evidence_use.search(evidence=e)):
        return C.fail("Items still use this evidence. Archive it instead, so the record stays complete.")
    if len(app_tables.trust_items.search(org=org, evidence=e)):
        return C.fail("A line on the trust page still names this evidence. Change that line first.")
    if any(e.get_id() in (r["evidence"] or []) for r in app_tables.room_rows.search(org=org)):
        return C.fail("An answer for a client still names this evidence. Archive it instead.")
    W.log(org, me, "Deleted evidence", e["title"] or "")
    e.delete()
    return C.ok()


# ------------------------------------------------------------------ putting it to use
@anvil.server.callable(require_user=True)
def use_evidence(evidence_id, code, client_id=None):
    """Put a piece of evidence on an item (global plan, or one client's checklist)."""
    me, org, m, p = W.ctx("edit")
    e = get_row(org, evidence_id)
    if e["archived"]:
        return C.fail("That evidence is archived. Bring it back first.")
    cl = Plan.get_client(org, client_id)
    list_code = Plan._check_item(code, cl, org)
    if app_tables.evidence_use.get(org=org, evidence=e, client=cl, code=code) is None:
        app_tables.evidence_use.add_row(org=org, evidence=e, client=cl, code=code, list_code=list_code, added=C.now(),
                                        added_by_name=C.name_of(me), is_demo=False)
        W.log(org, me, "Used evidence on an item", Plan._scope_label(code, cl), e["title"] or "")
    return C.ok()


@anvil.server.callable(require_user=True)
def unuse_evidence(use_id):
    me, org, m, p = W.ctx("edit")
    u = C.row_by_id(app_tables.evidence_use, use_id)
    if u is None or u["org"] != org:
        return C.ok()
    W.log(org, me, "Took evidence off an item", Plan._scope_label(u["code"], u["client"]),
          (u["evidence"]["title"] if u["evidence"] is not None else "") or "")
    u.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
def evidence_fits(evidence_id):
    """Other plan items this piece could prove too: word matches on the title, the note and what it already proves."""
    me, org, m, p = W.ctx()
    e = get_row(org, evidence_id)
    items, lists = Plan.states(org)
    used = {u["code"] for u in app_tables.evidence_use.search(org=org, evidence=e, client=None)}
    out_of_scope = {k for k, r in lists.items() if r["applicable"] is False}
    entries = [(it["code"], it["title"], it["evidence"]) for c in LB.GLOBAL if c["code"] not in out_of_scope
               for it in c["items"] if it["code"] not in used
               and not (it["code"] in items and items[it["code"]]["status"] == "na")]
    ix = Match.Index(entries)
    out = []
    for score, code in ix.rank("%s %s" % (e["title"] or "", KINDS.get(e["kind"] or "", "")), limit=6, floor=0.2):
        c, it = LB.ITEMS[code]
        out.append({"code": code, "title": it["title"], "list_code": c["code"], "hint": it["evidence"], "score": score})
    return {"ok": True, "fits": out}


# ------------------------------------------------------------------ reminders
def attention(org):
    """What went stale, or will soon: expired evidence, answers past their review date, client questions waiting."""
    today, out = dt.date.today(), []
    ev = [e for e in app_tables.evidence.search(org=org, archived=False)]
    dead = [e for e in ev if freshness(e["expires"], today)[0] == "expired"]
    soon = [e for e in ev if freshness(e["expires"], today)[0] == "soon"]
    for rows, tone, one, many in ((dead, "bad", "has expired", "pieces of evidence have expired"),
                                  (soon, "warn", "expires within %d days" % SOON_DAYS, "pieces of evidence expire within %d days" % SOON_DAYS)):
        if rows:
            rows.sort(key=lambda e: e["expires"])
            out.append({"tone": tone, "page": "evidence", "arg": "",
                        "text": "%s %s" % (rows[0]["title"], one) if len(rows) == 1 else "%d %s" % (len(rows), many),
                        "detail": ", ".join("%s (%s)" % (e["title"] or "", C.name_of(e["owner"]) if e["owner"] is not None else "nobody keeps it") for e in rows[:3]) if len(rows) > 1
                        else "%s Renew it, then change the date." % ("%s keeps it." % C.name_of(rows[0]["owner"]) if rows[0]["owner"] is not None else "Nobody keeps it yet."),
                        "action": "Open the shelf"})
    late = [a for a in app_tables.answers.search(org=org) if a["review_by"] and a["review_by"] < today and a["approved_text"]]
    if late:
        out.append({"tone": "warn", "page": "questions", "arg": "",
                    "text": "%d approved %s past the review date" % (len(late), "answer is" if len(late) == 1 else "answers are"),
                    "detail": ", ".join(sorted(a["code"] for a in late)[:8]), "action": "Review answers"})
    for room in app_tables.rooms.search(org=org, live=True):
        n = len(app_tables.room_rows.search(room=room, from_buyer=True, status="open"))
        if n:
            out.append({"tone": "info", "page": "desk", "arg": room.get_id(),
                        "text": "%s asked %d new %s" % (room["client"]["name"] if room["client"] is not None else room["title"], n,
                                                        "question" if n == 1 else "questions"),
                        "detail": "Asked in their answer room.", "action": "Answer"})
    return out + _more_attention(org, today)


def _more_attention(org, today):
    """What the newer pages need someone for. One line each, and only when there is something to do."""
    from . import Changes
    out = []
    asked = len(app_tables.trust_requests.search(org=org, status="open"))
    if asked:
        out.append({"tone": "info", "page": "trustdesk", "arg": "", "text": "%d %s for a document" % (asked, "visitor asks" if asked == 1 else "visitors ask"),
                    "detail": "Asked on your trust page.", "action": "Decide"})
    ended = [r for r in app_tables.trust_items.search(org=org, kind="certificate") if r["shown"] and not (
        r["evidence"] is not None and not r["evidence"]["archived"] and r["evidence"]["expires"] and r["evidence"]["expires"] >= today)]
    if ended:
        out.append({"tone": "bad", "page": "trustdesk", "arg": "", "text": "%s left your trust page" % ended[0]["title"], "detail": "Its proof has ended or is gone.", "action": "Open the page"})
    late = [r for r in app_tables.assessments.search(org=org, archived=False) if r["next_review"] and r["next_review"] < today]
    if late:
        out.append({"tone": "warn", "page": "pia", "arg": late[0].get_id(), "text": "%s is due for its privacy review" % late[0]["title"],
                    "detail": "It was approved by %s." % (late[0]["approved_name"] or "someone"), "action": "Review it"})
    old = [r for r in app_tables.policies.search(org=org) if r["next_review"] and r["next_review"] < today]
    if old:
        out.append({"tone": "warn", "page": "policies", "arg": "", "text": "%d %s past the review date" % (len(old), "policy is" if len(old) == 1 else "policies are"), "detail": "Read them again, then approve.",
                    "action": "Open policies"})
    new = Changes.open_for(org)
    if new:
        out.append({"tone": "info", "page": "changes", "arg": "", "text": new[0]["title"] if len(new) == 1 else "%d rule changes touch your plan" % len(new),
                    "detail": "Nobody here has looked at %s yet." % ("it" if len(new) == 1 else "them"), "action": "Read"})
    return out


def _ics(text):
    return (text or "").replace("\\", "\\\\").replace(";", "\\;").replace(",", "\\,").replace("\n", " ").replace("\r", " ")


@anvil.server.callable(require_user=True)
def evidence_index():
    """The whole shelf as a CSV: one line for each item a piece proves, the list an auditor asks for. Always free."""
    me, org, m, p = W.ctx()
    rows = shelf(org)
    if not rows:
        return C.fail("The shelf is empty. Add a piece of evidence first.")
    say = {"ok": "Current", "none": "No expiry date", "soon": "Expires within %d days" % SOON_DAYS, "expired": "Expired"}
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["Evidence", "Kind", "Status", "Made on", "Good until", "Kept by", "Link", "Checklist", "Item", "What it proves", "Client", "Note"])
    for e in rows:
        for u in e["uses"] or [{"list_code": "", "code": "", "title": "", "client": ""}]:
            w.writerow([W.safe_cell(c) for c in (
                e["title"], e["kind_label"], "Archived" if e["archived"] else say[e["fresh"]], e["issued"], e["expires"], e["owner_name"],
                e["link"], u["list_code"], u["code"], u["title"], u["client"], e["note"])])
    W.log(org, me, "Downloaded the evidence list", "", "%d pieces." % len(rows))
    return anvil.BlobMedia("text/csv", ("\ufeff" + buf.getvalue()).encode("utf-8"), name="evidence-list.csv")


@anvil.server.callable(require_user=True)
def evidence_calendar():
    """Every expiry and review date as a calendar file (all-day events with an alert two weeks ahead)."""
    me, org, m, p = W.ctx()
    stamp = C.now().strftime("%Y%m%dT%H%M%SZ")
    dates = [(e["expires"], "Evidence expires: %s, kept by %s" % (e["title"] or "", C.name_of(e["owner"]) if e["owner"] is not None else "nobody yet"), "ev-" + e.get_id())
             for e in app_tables.evidence.search(org=org, archived=False) if e["expires"]]
    dates += [(a["review_by"], "Review our answer to " + a["code"], "an-" + org.get_id() + a["code"])
              for a in app_tables.answers.search(org=org) if a["review_by"] and a["approved_text"]]
    dates += [(r["next_review"], "Review the privacy assessment: " + (r["title"] or ""), "pia-" + r.get_id()) for r in app_tables.assessments.search(org=org, archived=False) if r["next_review"]]
    dates += [(r["next_review"], "Review the policy: %s (%s)" % (r["key"], (r["lang"] or "").upper()), "pol-" + r.get_id()) for r in app_tables.policies.search(org=org) if r["next_review"]]
    dates += [(r["due"], "Buyer's date: " + (r["buyer"] or ""), "deal-" + r.get_id()) for r in app_tables.deals.search(org=org, done=False) if r["due"]]
    if not dates:
        return C.fail("Nothing has a date yet. Give a piece of evidence an expiry date first.")
    out = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Clearstone//Evidence dates//EN", "CALSCALE:GREGORIAN"]
    for day, title, uid in sorted(dates, key=lambda d: d[0]):
        safe = "".join(ch if ch.isalnum() else "-" for ch in uid)
        out += ["BEGIN:VEVENT", "UID:%s@clearstone" % safe, "DTSTAMP:" + stamp, "DTSTART;VALUE=DATE:" + day.strftime("%Y%m%d"),
                "DTEND;VALUE=DATE:" + (day + dt.timedelta(days=1)).strftime("%Y%m%d"),
                "SUMMARY:" + _ics("%s (%s)" % (title, org["name"]))[:200], "BEGIN:VALARM", "ACTION:DISPLAY",
                "DESCRIPTION:" + _ics(title)[:200], "TRIGGER:-P14D", "END:VALARM", "END:VEVENT"]
    out.append("END:VCALENDAR")
    W.log(org, me, "Downloaded the date calendar", "", "%d dates." % len(dates))
    return anvil.BlobMedia("text/calendar", ("\r\n".join(out) + "\r\n").encode("utf-8"), name="clearstone-dates.ics")
