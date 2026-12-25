"""Home overview and the readiness report. Reports count a signed-off checklist as all its items done."""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Clients
from . import Evidence
from . import Frameworks as F
from . import Library as LB
from . import Plan
from . import Questions
from . import Workspace as W


def _stack(org):
    i = {"cloud": 0, "anvil": 1}.get(org["stack"] or "other")
    if i is None or i >= len(LB.STACKS):
        return None
    s = LB.STACKS[i]
    return {"name": s["name"], "summary": s["summary"],
            "gaps": [{"title": g["title"], "detail": g["detail"], "checklists": list(g.get("checklists", []))}
                     for g in s.get("gaps", [])]}


def _stones(sums):
    """One stone of the readiness arch per checklist in scope."""
    return [{"code": s["code"], "title": s["title"], "milestone": s["milestone"], "pct": s["tick_pct"], "signed": s["signed_off"],
             "by": s["signed_by"], "done": s["done"], "applicable": s["applicable"]} for s in sums if s["in_scope"]]


@anvil.server.callable(require_user=True)
def get_stones():
    """The arch alone, for the moment after a sign-off."""
    me, org, m, p = W.ctx()
    items, lists = Plan.states(org, None)
    return C.ok(stones=_stones([Plan.summarize(c, items, lists) for c in LB.GLOBAL]))


@anvil.server.callable(require_user=True)
def get_home():
    me = C.require_user()
    ws = W.ws_dict(me)
    if ws is None:
        return {"ws": None}
    me, org, m, p = W.ctx()
    scopes = Plan.all_states(org)
    items, lists = scopes.get("", ({}, {}))
    sums = [Plan.summarize(c, items, lists) for c in LB.GLOBAL]
    by_code = {s["code"]: s for s in sums}
    ms = []
    for mi in LB.MILESTONES:
        if mi["key"] == "PC":
            continue
        mine = [s for s in sums if s["milestone"] == mi["key"]]
        ms.append({"key": mi["key"], "title": mi["title"], "goal": mi["goal"], "roll": Plan.roll(mine)})
    nxt = [s for s in sums if s["in_scope"] and not s["complete"]][:5]
    stones = _stones(sums)
    g = Plan.roll(sums)
    clients = [Clients.client_dict(cl, scopes, g) for cl in
               app_tables.clients.search(tables.order_by("go_live"), org=org, archived=False)][:6]
    recent = [W._audit_row(r) for r in app_tables.audit.search(tables.order_by("seq", ascending=False), org=org)[:8]]
    big = []
    for code in ("Q-01", "Q-02"):
        q = next((x for x in LB.QUESTIONS if x["code"] == code), None)
        if q:
            st, pct, lst = Questions.coverage(by_code, q)
            big.append({"code": code, "question": q["question"], "status": st, "pct": pct,
                        "lists": [{"code": s["code"], "title": s["title"], "pct": s["pct"]} for s in lst]})
    prof = F.profile_of(org)
    return {"ws": ws, "overall": g, "milestones": ms, "next": nxt, "stones": stones, "focus": Plan.best_next(items, by_code),
            "attention": Evidence.attention(org), "clients": clients, "recent": recent,
            "questions": Questions.counts(org, by_code), "big": big, "mine": Plan.my_work(),
            "frameworks": F.summary_for(org, me), "answered": bool(prof.get("answered")), "flags": F.flags(prof)}


@anvil.server.callable(require_user=True)
def get_report():
    me, org, m, p = W.ctx()
    scopes = Plan.all_states(org)
    items, lists = scopes.get("", ({}, {}))
    sums = [Plan.summarize(c, items, lists) for c in LB.GLOBAL]
    by_code = {s["code"]: s for s in sums}
    ms = []
    for mi in LB.MILESTONES:
        if mi["key"] == "PC":
            continue
        mine = [s for s in sums if s["milestone"] == mi["key"]]
        ms.append({"key": mi["key"], "title": mi["title"], "answers": mi["answers"], "roll": Plan.roll(mine),
                   "lists": mine})
    fw = F.summary_for(org, me)
    g = Plan.roll(sums)
    clients = [Clients.client_dict(cl, scopes, g) for cl in
               app_tables.clients.search(tables.order_by("name"), org=org, archived=False)]
    signoffs = []
    for r in app_tables.list_state.search(org=org, signed_off=True):
        c = LB.BY_CODE.get(r["code"])
        signoffs.append({"code": r["code"], "title": c["title"] if c else r["code"],
                         "client": r["client"]["name"] if r["client"] is not None else "",
                         "by": r["signed_by_name"] or "", "at": C.iso(r["signed_at"]), "note": r["sign_note"] or ""})
    signoffs.sort(key=lambda x: x["at"] or "", reverse=True)
    qs = []
    for q in LB.QUESTIONS:
        st, pct, lst = Questions.coverage(by_code, q)
        qs.append({"code": q["code"], "theme": q.get("theme", ""), "question": q["question"], "status": st, "pct": pct})
    out_scope = [{"code": s["code"], "title": s["title"], "reason": s["na_reason"]} for s in sums if not s["in_scope"]]
    return {"ws": W.ws_dict(me), "overall": g, "milestones": ms, "frameworks": fw, "clients": clients,
            "stones": _stones(sums), "signoffs": signoffs, "questions": qs, "qcounts": Questions.counts(org, by_code),
            "out_of_scope": out_scope, "stack": _stack(org), "audit_entries": int(org["audit_seq"] or 0),
            "generated": C.iso(C.now()), "by": C.name_of(me)}
