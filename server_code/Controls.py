"""The shared-control map: which one job counts toward SOC 2, ISO 27001 and Law 25 at the same time. Credit is only shown; nothing is ticked."""
import typing

import anvil.server

from . import Library as LB
from . import Plan
from . import Workspace as W
from .controls_data import CHECKED, TOPICS

BOOKS = [("soc2", "SOC 2"), ("iso", "ISO 27001"), ("law25", "Law 25")]


def _marks(t):
    return {"soc2": list(t[4]), "iso": list(t[5]), "law25": ["s. " + x for x in t[6]]}


def for_list(code):
    """What a checklist's items also count toward, for the checklist page: {item code: 'SOC 2 CC6.1 · ISO 27001 A.8.24'}"""
    out: dict = {}
    for t in TOPICS:
        marks = _marks(t)
        line = " · ".join("%s %s" % (label, ", ".join(marks[k])) for k, label in BOOKS if marks[k])
        for it in t[3]:
            if it.startswith(code + "."):
                out[it] = line
    return out


@anvil.server.callable(require_user=True)
def get_controls():
    me, org, m, p = W.ctx()
    items, lists = Plan.states(org)
    signed = {k for k, r in lists.items() if r["signed_off"]}
    out = []
    for t in TOPICS:
        rows = []
        for code in t[3]:
            c, it = LB.ITEMS[code]
            st = (items[code]["status"] if code in items else "open") or "open"
            rows.append({"code": code, "title": it["title"], "list_code": c["code"], "status": st, "signed": c["code"] in signed})
        live = [r for r in rows if r["status"] != "na"]
        done = len([r for r in live if r["status"] in ("done", "verified")])
        marks = _marks(t)
        out.append({"key": t[0], "title": t[1], "what": t[2], "items": rows, "done": done, "total": len(live), "state": "done" if live and done == len(live) else "part" if done else "open",
                    "books": [{"key": k, "label": label, "marks": ", ".join(marks[k])} for k, label in BOOKS], "n_books": len([1 for k, _ in BOOKS if marks[k]])})
    books = []
    topics: typing.List[dict] = out
    for k, label in BOOKS:
        mine = [t for t in topics if next(b["marks"] for b in t["books"] if b["key"] == k)]
        books.append({"key": k, "label": label, "done": len([t for t in mine if t["state"] == "done"]), "total": len(mine)})
    return {"ws": W.ws_dict(me), "topics": out, "books": books, "checked": CHECKED}
