import datetime

import anvil.server
from anvil import *

from ._anvil_designer import ActionDialogTemplate
from ... import state


class ActionDialog(ActionDialogTemplate):
    """One action at the end of an assessment. Closes with True after a save."""

    def __init__(self, assessment_id, row=None, **properties):
        super().__init__(**properties)
        self._id, self._row = assessment_id, row or {}
        self.heading.text = "Change the action" if row else "Add an action"
        state.heading(self.heading, 2)
        self.what_box.text, self.who_box.text, self.done_box.checked = self._row.get("what", ""), self._row.get("who", ""), bool(self._row.get("done"))
        if self._row.get("by"):
            self.by_box.date = datetime.date.fromisoformat(self._row["by"])

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        vals = {"what": self.what_box.text or "", "who": self.who_box.text or "", "by": self.by_box.date.isoformat() if self.by_box.date else "", "done": bool(self.done_box.checked)}
        r = anvil.server.call("pia_row", self._id, "actions", self._row.get("id", ""), vals, self._row.get("n", 0))
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=True)
