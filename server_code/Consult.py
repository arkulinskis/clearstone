"""For a consultant (or anyone in several workspaces): every workspace they were invited to, the most urgent first.

Each line is worked out inside that one workspace, from the caller's own membership. Nothing here takes a workspace id from the browser, so there is
no way to ask about a workspace one isn't in. Switching stays free for any number; the overview covers FREE_WORKSPACES, more are in the pack."""
import datetime as dt

import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Evidence as EV
from . import Library as LB
from . import Pack
from . import Plan
from . import Workspace as W

FREE_WORKSPACES, MAX_SHOWN = 3, 60


def _late_items(org):
    """(overdue, due within two weeks) among open items with a date."""
    today, late, soon = dt.date.today(), 0, 0
    for r in app_tables.item_state.search(org=org):
        if r["due"] and (r["status"] or "open") == "open":
            late += r["due"] < today
            soon += today <= r["due"] <= today + dt.timedelta(days=14)
    return late, soon


def _line(m):
    org = m["org"]
    items, lists = Plan.states(org)
    late, soon = _late_items(org)
    old = len([e for e in app_tables.evidence.search(org=org, archived=False) if EV.freshness(e["expires"])[0] == "expired"])
    asked = sum(len(app_tables.room_rows.search(room=r, from_buyer=True, status="open")) for r in app_tables.rooms.search(org=org, live=True))
    wants = len(app_tables.trust_requests.search(org=org, status="open"))
    deal = min([d["due"] for d in app_tables.deals.search(org=org, done=False) if d["due"]], default=None)
    return {"pct": Plan.roll([Plan.summarize(c, items, lists) for c in LB.GLOBAL])["pct"], "late": late, "soon": soon, "expired": old, "asked": asked + wants, "deal": C.iso(deal),
            "deal_days": (deal - dt.date.today()).days if deal else None}


@anvil.server.callable(require_user=True)
def get_workspaces():
    me = C.require_user()
    mine = [m for m in app_tables.members.search(user=me) if m["org"] is not None]
    mine.sort(key=lambda m: (bool(m["org"]["is_sample"]), m["added"]))
    open_all, n, out = Pack.user_unlocked(me), 0, []
    cur = me["current_org"]
    for m in mine[:MAX_SHOWN]:
        org = m["org"]
        d = {"id": org.get_id(), "name": org["name"], "product": org["product"] or "", "role": W.ROLE_LABEL.get(m["role"], ""), "sample": bool(org["is_sample"]), "here": org == cur, "locked": False}
        if not org["is_sample"]:
            n += 1
            d["locked"] = n > FREE_WORKSPACES and not open_all and org != cur
        if not d["locked"]:
            d.update(_line(m))
        out.append(d)

    def urgency(d):
        if d["locked"]:
            return (2, 0, 0, d["name"].lower())
        days = d["deal_days"]
        return (0 if d["late"] or d["expired"] or d["asked"] or (days is not None and days <= 14) else 1, -(d["late"] * 3 + d["expired"] * 2 + d["asked"] * 2),
                days if days is not None else 9999, d["name"].lower())
    out.sort(key=urgency)
    return {"rows": out, "free": FREE_WORKSPACES, "locked": len([d for d in out if d["locked"]]), "ws": W.ws_dict(me)}
