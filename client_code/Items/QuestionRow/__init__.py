from anvil import *

from ._anvil_designer import QuestionRowTemplate
from ... import state

STATUS = {"covered": ("Covered", "cs-ok"), "partly": ("Partly covered", "cs-part"), "open": ("Not yet", "cs-open"),
          "na": ("Not applicable", "cs-na")}
BIG = ("Q-01", "Q-02")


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
        self.answer_meta.text = saved_line(q.get("answer_by"), q.get("answer_at"))
        self.answer_meta.visible = not can_edit and bool(q.get("answer_by"))
        self._show(bool(q.get("open")))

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
            self.item["answer"], self.item["answer_by"], self.item["answer_at"] = text, r["answer_by"], r["answer_at"]
            self.saved_by.text = saved_line(r["answer_by"], r["answer_at"])
            state.toast("Answer saved", "ok")
