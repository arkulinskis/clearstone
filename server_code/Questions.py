"""The buyer question map: real questions pharma and health clients ask, each linked to the checklists that answer
it. Coverage comes from the workspace's checklist progress (a signed-off checklist counts as complete)."""
import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Plan
from . import Workspace as W

THEMES = ["Data security", "Availability and recovery", "Privacy and residency", "AI safety", "Quality",
          "Contracts", "People and vendors"]


def coverage(sums_by_code, q):
    lists = [sums_by_code[c] for c in q.get("covered_by", []) if c in sums_by_code]
    lists_in = [s for s in lists if s["in_scope"]]
    if not lists_in:
        return "na", 0, lists
    pct = int(round(sum(s["pct"] for s in lists_in) / float(len(lists_in))))
    if all(s["complete"] for s in lists_in):
        status = "covered"
    elif pct >= 1:
        status = "partly"
    else:
        status = "open"
    return status, pct, lists


def global_sums(org):
    items, lists = Plan.states(org)
    return {c["code"]: Plan.summarize(c, items, lists) for c in LB.GLOBAL}


def counts(org, sums=None):
    sums = sums or global_sums(org)
    out = {"covered": 0, "partly": 0, "open": 0, "na": 0, "total": len(LB.QUESTIONS)}
    for q in LB.QUESTIONS:
        out[coverage(sums, q)[0]] += 1
    return out


@anvil.server.callable(require_user=True)
def get_questions():
    me, org, m, p = W.ctx()
    sums = global_sums(org)
    answers = {r["code"]: r for r in app_tables.answers.search(org=org)}
    out = []
    for q in LB.QUESTIONS:
        status, pct, lists = coverage(sums, q)
        a = answers.get(q["code"])
        out.append({"code": q["code"], "theme": q.get("theme", ""), "question": q["question"],
                    "who_asks": q.get("who_asks", ""), "why": q.get("why_they_ask", ""),
                    "good_answer": q.get("good_answer", ""), "status": status, "pct": pct,
                    "lists": [{"code": s["code"], "title": s["title"], "pct": s["pct"], "complete": s["complete"],
                               "in_scope": s["in_scope"], "milestone": s["milestone"]} for s in lists],
                    "answer": (a["text"] or "") if a else "",
                    "answer_by": (a["updated_by_name"] or "") if a else "",
                    "answer_at": C.iso(a["updated"]) if a else None, "can_edit": p["can_edit"]})
    return {"ws": W.ws_dict(me), "questions": out, "themes": THEMES, "counts": counts(org, sums)}


@anvil.server.callable(require_user=True)
def save_answer(code, text):
    me, org, m, p = W.ctx("edit")
    if code not in {q["code"] for q in LB.QUESTIONS}:
        return C.fail("That question doesn't exist.")
    text = C.text(text, 3000, multiline=True)
    r = app_tables.answers.get(org=org, code=code)
    if r is None:
        r = app_tables.answers.add_row(org=org, code=code, is_demo=False)
    r.update(text=text, updated=C.now(), updated_by_name=C.name_of(me))
    W.log(org, me, "Saved an answer", code, text[:200])
    return C.ok(answer_by=C.name_of(me), answer_at=C.iso(r["updated"]))
