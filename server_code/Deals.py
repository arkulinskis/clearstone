"""Working to a buyer's date: who, when, and what they asked for first, in their own words.

It only changes the ORDER things are shown in on one page. Nothing in the plan is changed, ticked or hidden by it."""
import datetime as dt

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Match
from . import Plan
from . import Workspace as W

MAX_ASKS, MAX_DEALS = 30, 60


def _index():
    return Match.Index([(q["code"], q["question"], q.get("good_answer", "")) for q in LB.QUESTIONS]), \
        Match.Index([(c["code"], c["title"], c.get("summary", "") + " " + " ".join(c.get("frameworks") or [])) for c in LB.GLOBAL])


def _match(line, qx, lx):
    """The checklists behind one thing the buyer asked for: through the closest buyer question, else by the checklists' own words."""
    by_code = {q["code"]: q for q in LB.QUESTIONS}
    lists, q = [], None
    for score, code in qx.rank(line, limit=2):
        q = q or code
        lists += [c for c in by_code[code].get("covered_by", []) if c in LB.BY_CODE and LB.BY_CODE[c]["milestone"] != "PC"]
    if len(lists) < 1:
        lists = [code for score, code in lx.rank(line, limit=2, floor=0.2)]
    out = []
    for c in lists:
        if c not in out:
            out.append(c)
    return {"text": line, "q": q or "", "lists": out[:4]}


def _row(org, deal_id):
    r = C.row_by_id(app_tables.deals, deal_id)
    if r is None or r["org"] != org:
        raise anvil.server.PermissionDenied("That deadline isn't in this workspace.")
    return r


def _head(r):
    return {"id": r.get_id(), "buyer": r["buyer"] or "", "client_id": r["client"].get_id() if r["client"] is not None else "", "due": C.iso(r["due"]),
            "days": (r["due"] - dt.date.today()).days if r["due"] else None, "done": bool(r["done"]), "asked": [a["text"] for a in r["asked"] or []]}


def _steps(org, r):
    """The buyer's own order: for each thing they asked, the checklists behind it with their open items, smallest first. A checklist shows once."""
    items, lists = Plan.states(org)
    seen, out = set(), []
    for n, a in enumerate(r["asked"] or [], 1):
        rows = []
        for code in a["lists"]:
            c = LB.BY_CODE.get(code)
            if c is None:
                continue
            s = Plan.summarize(c, items, lists)
            if not s["in_scope"]:
                continue
            todo = [it for it in c["items"] if ((items[it["code"]]["status"] if it["code"] in items else "open") or "open") == "open"]
            todo.sort(key=lambda it: Plan.EFFORT.get(it["effort"], Plan.EFFORT["M"])[0])
            rows.append({"code": code, "title": c["title"], "done": s["done"], "applicable": s["applicable"], "signed": s["signed_off"], "complete": s["complete"], "again": code in seen,
                         "open": [{"code": it["code"], "title": it["title"], "effort": Plan.EFFORT.get(it["effort"], Plan.EFFORT["M"])[1], "list_code": code,
                                   "owner": C.name_of(items[it["code"]]["owner"]) if it["code"] in items and items[it["code"]]["owner"] is not None else "",
                                   "due": C.iso(items[it["code"]]["due"]) if it["code"] in items else None} for it in todo[:3]], "n_open": 0 if s["complete"] else len(todo)})
            seen.add(code)
        out.append({"n": n, "text": a["text"], "lists": rows, "ready": bool(rows) and all(x["complete"] for x in rows), "none": not rows})
    left = {x["code"]: x["n_open"] for st in out for x in st["lists"]}
    return out, sum(left.values())


@anvil.server.callable(require_user=True)
def get_deals(deal_id=""):
    me, org, m, p = W.ctx()
    rows = sorted(app_tables.deals.search(org=org), key=lambda r: (bool(r["done"]), r["due"] or dt.date.max))
    cur = _row(org, deal_id) if deal_id else next((r for r in rows if not r["done"]), None)
    d = None
    if cur is not None:
        d = _head(cur)
        d["steps"], d["left"] = _steps(org, cur)
        d["ready"] = len([s for s in d["steps"] if s["ready"]])
    return {"ws": W.ws_dict(me), "deals": [_head(r) for r in rows], "deal": d, "can_edit": p["can_edit"],
            "clients": [[c["name"], c.get_id()] for c in app_tables.clients.search(tables.order_by("name"), org=org, archived=False)]}


@anvil.server.callable(require_user=True)
def save_deal(deal_id, buyer, due, asked, client_id=None):
    me, org, m, p = W.ctx("edit")
    cl = Plan.get_client(org, client_id)
    buyer = C.text(buyer, 80) or (cl["name"] if cl is not None else "")
    if len(buyer) < 2:
        return C.fail("Who is the buyer? Pick a client or write a name.")
    try:
        day = dt.date.fromisoformat(str(due or "")[:10])
    except ValueError:
        return C.fail("Pick the date they gave you.")
    r = _row(org, deal_id) if deal_id else None
    if day < dt.date.today() and (r is None or r["due"] != day):
        return C.fail("That date has passed. Pick a day from today on.")
    lines = [C.text(x, 240).lstrip("-*0123456789.) ") for x in str(asked or "").replace("\r", "\n").split("\n")]
    lines = [x for x in lines if len(x) > 3][:MAX_ASKS]
    if not lines:
        return C.fail("Write what they asked for first, one thing on each line.")
    qx, lx = _index()
    new = {"buyer": buyer, "client": cl, "due": day, "asked": [_match(x, qx, lx) for x in lines], "updated": C.now()}
    if r is None:
        if len(app_tables.deals.search(org=org)) >= MAX_DEALS:
            return C.fail("There are %d deadlines already. Remove an old one first." % MAX_DEALS)
        r = app_tables.deals.add_row(org=org, done=False, created=C.now(), created_by_name=C.name_of(me), is_demo=False, **new)
        W.log(org, me, "Set a buyer's date", buyer, "%s, %d things asked." % (day, len(lines)))
    else:
        r.update(**new)
        W.log(org, me, "Changed a buyer's date", buyer, "%s, %d things asked." % (day, len(lines)))
    return C.ok(id=r.get_id())


@anvil.server.callable(require_user=True)
def deal_done(deal_id, done):
    me, org, m, p = W.ctx("edit")
    r = _row(org, deal_id)
    r["done"] = bool(done)
    W.log(org, me, "Closed a buyer's date" if done else "Reopened a buyer's date", r["buyer"])
    return C.ok()


@anvil.server.callable(require_user=True)
def delete_deal(deal_id):
    me, org, m, p = W.ctx("edit")
    r = _row(org, deal_id)
    W.log(org, me, "Removed a buyer's date", r["buyer"], "The plan is unchanged.")
    r.delete()
    return C.ok()
