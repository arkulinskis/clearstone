from anvil import *

from ._anvil_designer import DeskRowTemplate
from ... import state


class DeskRow(DeskRowTemplate):
    """One client question on the desk. item = a row of Rooms.get_room + n, head. Left: the question. Right: suggestions,
    the answer, or the editor. Every change goes to the server and raises x-changed."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item
        edit, approve = r["can_edit"], r["can_approve"]
        self.head.visible = bool(r["head"])
        self.num.text = str(r["n"])
        self.asked.visible = r["from_buyer"]
        text, role = {"approved": ("Approved", "cs-ok"), "draft": ("Needs approval", "cs-part")}.get(r["status"], ("Needs an answer", "cs-open"))
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        has = bool(r["answer"].strip())
        self.answer.visible = has
        line = []
        if r["status"] == "approved":
            line.append("Approved by %s, %s" % (r["approved_by"] or "someone", state.short_date(r["approved_at"])))
        elif has:
            line.append("Written by %s" % (r["updated_by"] or "someone"))
            if r["approved_text"]:
                line.append("the client still reads the version approved on " + state.short_date(r["approved_at"]))
        if r["source_label"]:
            line.append("from " + r["source_label"][0].lower() + r["source_label"][1:])
        self.byline.text, self.byline.visible = " · ".join(line), bool(line)
        self.newer_box.visible = r["newer"]
        self.newer_button.visible = r["newer"] and edit
        self.sug_panel.items = [dict(s, can_edit=edit) for s in r["suggest"]] if edit else []
        self.sug_panel.add_event_handler("x-use", self._use)
        self.sug_box.visible = bool(self.sug_panel.items)
        self.no_match.visible = r["status"] == "open" and not r["suggest"] and edit
        self.ev_panel.items = r["evidence"]
        self.basis_panel.items, self.basis_box.visible = r["basis"], bool(r["basis"])
        self.approve_button.visible = r["status"] == "draft" and approve
        self.edit_button.visible = edit
        self.edit_button.text = "Change" if has else "Write an answer"
        self.ev_button.visible = edit and has
        self.ev_button.text = "Change evidence" if r["evidence"] else "Add evidence"
        self.withdraw_button.visible = approve and bool(r["approved_text"])
        self.delete_button.visible = edit
        self.editor.visible = False
        state.set_control_attr(self.box_text, "aria-label", "Answer to question %d" % r["n"])
        state.set_control_attr(self.approve_button, "data-key", "a-" + r["id"])
        state.set_control_attr(self.edit_button, "data-key", "e-" + r["id"])

    def _do(self, action, value=None):
        done = state.call("set_room_row", self.item["id"], action, value)
        if done:
            self.parent.raise_event("x-changed", key="e-" + self.item["id"])
        return done

    def _use(self, key, **event_args):
        done = self._do("use", key)
        if done:
            state.toast("Approved for this client" if done["row_status"] == "approved" else "Added. Someone with the approve right checks it next.", "ok")

    @handle("newer_button", "click")
    def newer_button_click(self, **event_args):
        self._use(self.item["source"])

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.editor.visible, self.view.visible = True, False
        self.box_text.text = self.item["answer"]
        self.box_text.focus()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.editor.visible, self.view.visible = False, True
        state.focus(self.edit_button)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self._do("answer", self.box_text.text or "")

    @handle("approve_button", "click")
    def approve_button_click(self, **event_args):
        if self._do("approve"):
            state.toast("Approved", "ok")

    @handle("withdraw_button", "click")
    def withdraw_button_click(self, **event_args):
        if confirm("The client stops seeing this answer right away. The audit log keeps who approved it.", title="Withdraw this answer?",
                   buttons=[("Cancel", False), ("Withdraw", True)], role="app-dialog"):
            self._do("withdraw")

    @handle("ev_button", "click")
    def ev_button_click(self, **event_args):
        self.parent.raise_event("x-evidence", row=self.item)

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The question and its answer leave this room.", title="Remove this question?",
                   buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            self._do("delete")
