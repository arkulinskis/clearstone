import anvil.server
from anvil import *

from ._anvil_designer import AskDialogTemplate
from ... import state


class AskDialog(AskDialogTemplate):
    """A visitor asks for a document. Closes with the private request's token."""

    def __init__(self, token, row, **properties):
        super().__init__(**properties)
        self._token, self._row = token, row
        self.heading.text = "Ask for: " + row["title"]
        state.heading(self.heading, 2)
        state.set_control_attr(self.name_box, "autocomplete", "name")
        state.set_control_attr(self.company_box, "autocomplete", "organization")

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = anvil.server.call("ask_document", self._token, self._row["id"], self.name_box.text or "", self.company_box.text or "", self.why_box.text or "")
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=r["ask"])
