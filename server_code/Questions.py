"""The buyer question map: real questions pharma and health clients ask, each linked to the checklists that answer
it. Coverage comes from the workspace's checklist progress (a signed-off checklist counts as complete).

An answer has a working text and an approved text. Approving copies the first into the second with the approver's name, the time and a
review date. Editing afterwards changes only the working text: clients (answer rooms) keep reading the approved one until someone with
the approve right approves the change. Revoking that right keeps past approvals."""
import datetime as dt

import anvil.server
from anvil.tables import app_tables

from . import common as C
from . import Docs as D
from . import Library as LB
from . import Plan
from . import Workspace as W

THEMES = ["Data security", "Availability and recovery", "Privacy and residency", "Regulatory", "AI safety", "Quality",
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


REVIEW_MONTHS = (3, 6, 12)


def answer_dict(a):
    """The answer part of a question, for pages. state: none | draft | approved | changed (approved, then edited) | late."""
    if a is None:
        return {"answer": "", "answer_by": "", "answer_at": None, "approved_text": "", "approved_by": "", "approved_at": None,
                "review_by": None, "answer_state": "none"}
    text, ok_text = (a["text"] or "").strip(), (a["approved_text"] or "").strip()
    if ok_text:
        st = "changed" if text != ok_text else "late" if a["review_by"] and a["review_by"] < dt.date.today() else "approved"
    else:
        st = "draft" if text else "none"
    return {"answer": a["text"] or "", "answer_by": a["updated_by_name"] or "", "answer_at": C.iso(a["updated"]),
            "approved_text": a["approved_text"] or "", "approved_by": a["approved_by_name"] or "",
            "approved_at": C.iso(a["approved_at"]), "review_by": C.iso(a["review_by"]), "answer_state": st}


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
        out.append({"code": q["code"], "theme": q.get("theme", ""), "question": q["question"],
                    "who_asks": q.get("who_asks", ""), "why": q.get("why_they_ask", ""),
                    "good_answer": q.get("good_answer", ""), "status": status, "pct": pct,
                    "lists": [{"code": s["code"], "title": s["title"], "pct": s["pct"], "complete": s["complete"],
                               "in_scope": s["in_scope"], "milestone": s["milestone"]} for s in lists],
                    "can_edit": p["can_edit"], "can_approve": p["can_approve"]})
        out[-1].update(answer_dict(answers.get(q["code"])))
    return {"ws": W.ws_dict(me), "questions": out, "themes": THEMES, "counts": counts(org, sums),
            "answers": {k: len([q for q in out if q["answer_state"] == k]) for k in ("none", "draft", "approved", "changed", "late")}}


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
    return C.ok(**answer_dict(r))


@anvil.server.callable(require_user=True)
def approve_answer(code, text, months=12):
    """Approve the text on the screen (it must be the saved one, so nobody approves words they didn't see)."""
    me, org, m, p = W.ctx("approve")
    r = app_tables.answers.get(org=org, code=code)
    if r is None or not (r["text"] or "").strip():
        return C.fail("Save an answer first.")
    if C.text(text, 3000, multiline=True) != r["text"]:
        return C.fail("The answer changed since you opened it. Save it, read it again, then approve.")
    months = months if months in REVIEW_MONTHS else 12
    r.update(approved_text=r["text"], approved_by=me, approved_by_name=C.name_of(me), approved_at=C.now(),
             review_by=dt.date.today() + dt.timedelta(days=int(round(months * 30.4))))
    W.log(org, me, "Approved an answer", code, "Written by %s. Review by %s." % (r["updated_by_name"] or "someone", r["review_by"]))
    return C.ok(**answer_dict(r))


@anvil.server.callable(require_user=True)
def withdraw_answer(code):
    me, org, m, p = W.ctx("approve")
    r = app_tables.answers.get(org=org, code=code)
    if r is None or not r["approved_text"]:
        return C.ok(**answer_dict(r))
    W.log(org, me, "Withdrew an approved answer", code, "Was approved by %s." % (r["approved_by_name"] or "someone"))
    r.update(approved_text="", approved_by=None, approved_by_name="", approved_at=None, review_by=None)
    return C.ok(**answer_dict(r))


# ------------------------------------------------------------------ answer pack (download)
STATUS_LABEL = {"covered": "Covered", "partly": "Partly covered", "open": "Not covered yet", "na": "Out of scope"}


def approval_line(d):
    if d["answer_state"] in ("approved", "late"):
        return "Approved by %s, %s" % (d["approved_by"] or "someone", (d["approved_at"] or "")[:10])
    if d["answer_state"] == "changed":
        return "Edited since it was approved on %s" % (d["approved_at"] or "")[:10]
    return "Not approved yet" if d["answer_state"] == "draft" else ""


def _pack_rows(org):
    """Every question with coverage, the team's answer and the evidence behind it (global plan)."""
    items, lists = Plan.states(org)
    sums = {c["code"]: Plan.summarize(c, items, lists) for c in LB.GLOBAL}
    answers = {r["code"]: r for r in app_tables.answers.search(org=org)}
    on_shelf = {u["code"] for u in app_tables.evidence_use.search(org=org, client=None) if u["evidence"] is not None}
    rows = []
    for q in LB.QUESTIONS:
        status, pct, lst = coverage(sums, q)
        a = answers.get(q["code"])
        support = []
        for s in lst:
            ev = len([1 for k, r in items.items() if r["list_code"] == s["code"] and ((r["evidence"] or "").strip() or k in on_shelf)
                      and (r["status"] or "") in ("done", "verified")])
            support.append({"code": s["code"], "title": s["title"], "pct": s["pct"], "in_scope": s["in_scope"],
                            "signed_by": s["signed_by"], "signed_at": s["signed_at"], "verified": s["verified"],
                            "done": s["done"], "applicable": s["applicable"], "evidence": ev})
        rows.append({"code": q["code"], "theme": q.get("theme", ""), "who": q.get("who_asks", ""),
                     "question": q["question"], "good": q.get("good_answer", ""), "status": status, "pct": pct,
                     "answer": (a["text"] or "").strip() if a else "", "by": (a["updated_by_name"] or "") if a else "",
                     "at": C.iso(a["updated"]) if a else None, "support": support, "approval": approval_line(answer_dict(a))})
    return rows


def _csv(org, rows):
    import csv, io
    buf = io.StringIO()
    w = csv.writer(buf)
    w.writerow(["code", "theme", "who_asks", "question", "status", "coverage_pct", "our_answer", "answered_by",
                "answered_at_utc", "supporting_checklists", "approval"])
    for r in rows:
        w.writerow([W.safe_cell(x) for x in (
            r["code"], r["theme"], r["who"], r["question"], STATUS_LABEL[r["status"]], r["pct"], r["answer"], r["by"],
            r["at"] or "", "; ".join("%s %s (%d%%)" % (s["code"], s["title"], s["pct"]) for s in r["support"]), r["approval"])])
    return buf.getvalue()


def _html(org, rows, me):
    from html import escape as e
    n = {"covered": 0, "partly": 0, "open": 0, "na": 0}
    for r in rows:
        n[r["status"]] += 1
    answered = len([r for r in rows if r["answer"]])
    today = C.now().strftime("%d %B %Y")
    out = ["<!doctype html><html lang='en'><head><meta charset='utf-8'><meta name='viewport' content='width=device-width,initial-scale=1'>",
           "<title>%s answer pack</title><style>" % e(org["name"]),
           "body{font:15px/1.55 Georgia,'Times New Roman',serif;color:#1c2321;background:#fff;max-width:820px;margin:40px auto;padding:0 24px}",
           "h1{font-weight:400;font-size:2.2rem;margin:0 0 4px}h2{font-weight:400;font-size:1.5rem;margin:36px 0 8px;border-bottom:2px solid #1c2321;padding-bottom:6px}",
           ".meta,.fine{font-family:system-ui,sans-serif;color:#4b544f;font-size:.85rem}.sum{display:flex;gap:24px;flex-wrap:wrap;font-family:system-ui,sans-serif;margin:18px 0}",
           ".sum b{display:block;font-size:1.6rem;font-weight:500}.q{border-top:1px solid #d9d6cc;padding:14px 0;break-inside:avoid}",
           ".qh{display:flex;justify-content:space-between;gap:12px}.qh h3{font-size:1.05rem;margin:0}.code{font:500 .8rem ui-monospace,Consolas,monospace;color:#1f6b55}",
           ".st{font:600 .75rem system-ui,sans-serif;white-space:nowrap;padding:2px 8px;border:1px solid #d9d6cc;border-radius:3px}.covered{color:#1d6e47;background:#e1f0e7}.partly{color:#8a5600;background:#f7ecd6}",
           ".ans{margin:8px 0;white-space:pre-wrap}.todo{margin:8px 0;color:#8a5600;font-family:system-ui,sans-serif;font-size:.9rem}",
           "ul{margin:6px 0 0;padding-left:18px;font-family:system-ui,sans-serif;font-size:.85rem;color:#4b544f}.note{margin-top:36px;padding:12px 14px;border:1px solid #d9d6cc;font-family:system-ui,sans-serif;font-size:.85rem;color:#4b544f}",
           "@media print{body{margin:0}a{color:inherit}}</style></head><body>", D.strip(me, org),
           "<h1>%s</h1><div class='meta'>Answer pack for buyer security, privacy and quality reviews &middot; %s &middot; prepared by %s</div>" % (
               e(org["name"]), e(today), e(C.public_name(me)))]
    if org["product"]:
        out.append("<p>%s</p>" % e(org["product"]))
    out.append("<div class='sum'><div><b>%d</b>covered</div><div><b>%d</b>partly covered</div><div><b>%d</b>not covered yet</div><div><b>%d of %d</b>answered</div></div>" % (
        n["covered"], n["partly"], n["open"], answered, len(rows)))
    for theme in THEMES + sorted({r["theme"] for r in rows} - set(THEMES)):
        mine = [r for r in rows if r["theme"] == theme]
        if not mine:
            continue
        out.append("<h2>%s</h2>" % e(theme))
        for r in mine:
            out.append("<div class='q'><div class='qh'><h3><span class='code'>%s</span> %s</h3><span class='st %s'>%s &middot; %d%%</span></div>" % (
                e(r["code"]), e(r["question"]), r["status"], STATUS_LABEL[r["status"]], r["pct"]))
            out.append("<div class='fine'>Usually asked by: %s</div>" % e(r["who"]))
            if r["answer"]:
                out.append("<div class='ans'>%s</div><div class='fine'>Answer saved by %s, %s. %s.</div>" % (
                    e(r["answer"]), e(r["by"] or "the team"), e((r["at"] or "")[:10]), e(r["approval"])))
            else:
                out.append("<div class='todo'>Not answered yet. A strong answer includes: %s</div>" % e(r["good"]))
            if r["support"]:
                out.append("<ul>")
                for s in r["support"]:
                    if not s["in_scope"]:
                        line = "%s %s: out of scope" % (s["code"], s["title"])
                    else:
                        line = "%s %s: %d%% (%d of %d items done, %d verified%s)%s" % (
                            s["code"], s["title"], s["pct"], s["done"], s["applicable"], s["verified"],
                            ", %d with evidence" % s["evidence"] if s["evidence"] else "",
                            "; signed off by %s, %s" % (s["signed_by"], (s["signed_at"] or "")[:10]) if s["signed_by"] else "")
                    out.append("<li>%s</li>" % e(line))
                out.append("</ul>")
            out.append("</div>")
    out.append("<div class='note'>Prepared with Clearstone. It shows what %s recorded in its plan: answers, checklist progress, "
               "independent verifications and sign-offs. It is not an audit, a certification or legal advice. Evidence "
               "is available on request.</div></body></html>" % e(org["name"]))
    return "".join(out)


@anvil.server.callable(require_user=True)
def export_answer_pack(fmt="html"):
    """The buyer question map as a download: html (printable answer pack) or csv (paste into a questionnaire)."""
    me, org, m, p = W.ctx()
    rows = _pack_rows(org)
    import anvil
    slug = "".join(ch if ch.isalnum() else "-" for ch in (org["name"] or "workspace").lower()).strip("-")[:40] or "workspace"
    if fmt == "csv":
        media = anvil.BlobMedia("text/csv", _csv(org, rows).encode("utf-8"), name="%s-answer-pack.csv" % slug)
    else:
        fmt = "html"
        media = anvil.BlobMedia("text/html", _html(org, rows, me).encode("utf-8"), name="%s-answer-pack.html" % slug)
    W.log(org, me, "Downloaded the answer pack", fmt.upper(),
          "%d questions, %d answered." % (len(rows), len([r for r in rows if r["answer"]])))
    return media
