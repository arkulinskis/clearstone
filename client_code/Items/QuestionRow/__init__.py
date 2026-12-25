from anvil import *

from ._anvil_designer import QuestionRowTemplate
from ... import state

STATUS = {"covered": ("Covered", "cs-ok"), "partly": ("Partly covered", "cs-part"), "open": ("Not yet", "cs-open"),
          "na": ("Not applicable", "cs-na")}
BIG = ("Q-01", "Q-02")


ANSWER = {"approved": ("Answer approved", "cs-ok"), "changed": ("Change needs approval", "cs-part"), "draft": ("Answer needs approval", "cs-part"),
          "late": ("Answer past its review date", "cs-part")}
MONTHS = [("in 3 months", 3), ("in 6 months", 6), ("in 12 months", 12)]


def saved_line(by, at):
    if not by:
        return ""
    return "Saved by %s, %s" % (by, state.ago(at)) if at else "Saved by " + by


class QuestionRow(QuestionRowTemplate):
    """#questions: one buyer question. Click the top to open it: why they ask, a good answer, the checklists that
    answer it, and your team's answer (editable by owners, admins and contributors).
    item["open"] keeps it open when the page redraws the list."""

    def __init__(self, **properties):
        super().__init__(**properties)
        q: dict = self.item
        text, role = STATUS.get(q.get("status"), STATUS["open"])
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        self.pct.text = state.pct(q.get("pct"))
        self.pct.visible = q.get("status") != "na"
        self.meter.tone = "good" if q.get("status") == "covered" else ("stone" if q.get("status") == "na" else "brand")
        self.who.text = "Asked by " + q["who_asks"] if q.get("who_asks") else ""
        self.who.visible = bool(q.get("who_asks"))
        self.row.classes["qu-big"] = q.get("code") in BIG
        self.lists_panel.items = q.get("lists") or []
        self.no_lists.visible = not q.get("lists")
        can_edit = bool(q.get("can_edit"))
        self.edit_part.visible = can_edit
        self.answer_box.text = q.get("answer") or ""
        state.set_control_attr(self.answer_box, "aria-label", "Your answer to %s" % q.get("code"))
        self.saved_by.text = saved_line(q.get("answer_by"), q.get("answer_at"))
        self.answer_text.text = q.get("answer") or "No answer saved yet."
        self.answer_text.visible = not can_edit
        self.review_box.items = MONTHS
        self.review_box.selected_value = 12
        self._approval()
        self.answer_meta.text = saved_line(q.get("answer_by"), q.get("answer_at"))
        self.answer_meta.visible = not can_edit and bool(q.get("answer_by"))
        self._show(bool(q.get("open")))

    def _approval(self):
        """The chip in the closed row and the approval line under the answer (Questions.answer_dict)."""
        q: dict = self.item
        st = q.get("answer_state") or "none"
        text, role = ANSWER.get(st, ("", "cs-open"))
        self.answer_chip.text, self.answer_chip.role, self.answer_chip.visible = text, ["cs-chip", role], bool(text)
        when = "Approved by %s, %s. Review by %s %s." % (q.get("approved_by") or "someone", state.short_date(q.get("approved_at")),
                                                         state.short_date(q.get("review_by")), (q.get("review_by") or "")[:4])
        line = {"approved": when, "late": when + " That date has passed: read it again and approve it.",
                "changed": "Clients still read the version approved on %s." % state.short_date(q.get("approved_at")),
                "draft": "Clients can't see it until someone approves it."}.get(st, "")
        self.approval.text, self.approval.visible = line, bool(line)
        approve = bool(q.get("can_approve"))
        self.approve_part.visible = approve and st in ("draft", "changed", "late")
        self.withdraw_button.visible = approve and st in ("approved", "changed", "late")

    def _took(self, r):
        self.item.update({k: v for k, v in r.items() if k != "ok"})
        self.saved_by.text = saved_line(r["answer_by"], r["answer_at"])
        self._approval()

    @handle("approve_button", "click")
    def approve_button_click(self, **event_args):
        r = state.call("approve_answer", self.item["code"], self.answer_box.text or "", self.review_box.selected_value)
        if r:
            self._took(r)
            state.toast("Approved. It is ready to use in answer rooms.", "ok")

    @handle("withdraw_button", "click")
    def withdraw_button_click(self, **event_args):
        r = state.call("withdraw_answer", self.item["code"])
        if r:
            self._took(r)
            state.toast("Withdrawn. Rooms that already use it keep their own approved copy.", "ok")

    def _show(self, is_open):
        self.item["open"] = is_open
        self.body.visible = is_open
        self.row.classes["qu-open"] = is_open
        state.set_attr(self.toggle, "aria-expanded", "true" if is_open else "false")
        state.set_attr(self.toggle, "aria-label", ("Hide details of " if is_open else "Show details of ") + self.item["code"])

    def top_click(self, event):
        self._show(not self.item.get("open"))

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        text = self.answer_box.text or ""
        self.save_button.enabled = False
        try:
            r = state.call("save_answer", self.item["code"], text)
        finally:
            self.save_button.enabled = True
        if r:
            self._took(r)
            state.toast("Answer saved", "ok")
