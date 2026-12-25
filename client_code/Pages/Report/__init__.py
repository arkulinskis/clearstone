from anvil import *
from anvil.js import window

from ._anvil_designer import ReportTemplate
from ... import state


def _themes(questions):
    """Group the report's questions by theme, in the order the themes first appear."""
    order, groups = [], {}
    for q in questions:
        th = q.get("theme") or "Other"
        if th not in groups:
            order.append(th)
            groups[th] = []
        groups[th].append(q)
    out = []
    for th in order:
        qs = groups[th]
        n = {"covered": 0, "partly": 0, "open": 0, "na": 0}
        for q in qs:
            n[q.get("status") or "open"] = n.get(q.get("status") or "open", 0) + 1
        total = len(qs)
        out.append({"theme": th, "covered": n["covered"], "partly": n["partly"], "open": n["open"], "na": n["na"],
                    "total": total, "pct": int(round(100.0 * n["covered"] / total)) if total else 0, "questions": qs})
    return out


class Report(ReportTemplate):
    """#report: the printable readiness report (milestones, frameworks, clients, sign-offs, scope, buyer questions,
    stack gaps). Print uses the browser's print dialog; controls carry cs-noprint."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        d = state.call("get_report")
        if not d:
            return
        state.set_ws(d["ws"])
        ws: dict = d["ws"] or {}
        bits = [ws.get("name") or ""]
        if ws.get("product"):
            bits.append(ws["product"])
        self.org_line.text = ". ".join(b for b in bits if b)
        g: dict = d["overall"]
        self.s_pct.text = state.pct(g.get("pct"))
        self.s_complete.text = str(g.get("complete", 0))
        self.s_complete_label.text = "of %d checklists complete" % g.get("lists", 0)
        self.s_signed.text = str(g.get("signed", 0))
        self.s_verified.text = str(g.get("verified", 0))
        self.s_verified_label.text = "of %d items verified by a second person" % g.get("applicable", 0)
        qc: dict = d["qcounts"]
        self.s_questions.text = str(qc.get("covered", 0))
        self.s_questions_label.text = "of %d buyer questions covered" % qc.get("total", 0)

        if window.get("CSArch") and d["stones"]:
            self.dom_nodes["arch"].innerHTML = window.CSArch.still(d["stones"])
        self.ms_panel.items = d["milestones"]
        self.fw_panel.items = d["frameworks"]
        self.fw_empty.visible = not d["frameworks"]
        self.cl_panel.items = d["clients"]
        self.cl_empty.visible = not d["clients"]
        self.so_panel.items = d["signoffs"]
        self.so_empty.visible = not d["signoffs"]
        self.sc_panel.items = d["out_of_scope"]
        self.sc_empty.visible = not d["out_of_scope"]
        self.q_line.text = "%d covered, %d partly covered, %d not yet, %d not applicable. A question is covered when every checklist behind it is complete." % (
            qc.get("covered", 0), qc.get("partly", 0), qc.get("open", 0), qc.get("na", 0))
        self.theme_panel.items = _themes(d["questions"])

        stack = d.get("stack")
        self.stack_part.visible = bool(stack)
        if stack:
            self.stack_name.text = stack.get("name") or ""
            self.stack_summary.text = stack.get("summary") or ""
            self.gap_panel.items = stack.get("gaps") or []
            self.gap_empty.visible = not stack.get("gaps")

        gen = d.get("generated") or ""
        when = "%s %s, %s UTC" % (state.short_date(gen), gen[:4], gen[11:16]) if gen else ""
        self.foot.text = "Generated %s by %s. The audit log holds %s." % (
            when, d.get("by") or "", state.plural(d.get("audit_entries") or 0, "entry", "entries"))

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()
