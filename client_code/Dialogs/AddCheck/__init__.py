import anvil.server
from anvil import *

from ._anvil_designer import AddCheckTemplate
from ... import state


class AddCheck(AddCheckTemplate):
    """Add a custom item to a checklist (global or a client's). Closes with the new code, or None."""

    def __init__(self, list_code="", client_id=None, **properties):
        super().__init__(**properties)
        self._list, self._client = list_code, client_id
        self.kind_box.items = [("Build or configure", "do"), ("QA: testing", "qa"), ("QC: independent check", "qc"),
                               ("Policy or agreement", "policy")]
        self.kind_box.selected_value = "do"

    @handle("", "show")
    def form_show(self, **event_args):
        self.title_box.focus()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        title = (self.title_box.text or "").strip()
        if len(title) < 3:
            self.message.text, self.message.visible = "Say what needs to be done (at least 3 characters).", True
            return
        self.save_button.enabled = False
        try:
            r = anvil.server.call("add_custom_item", self._list, self._client, title, self.detail_box.text or "",
                                  self.done_box.text or "", self.kind_box.selected_value or "do")
        finally:
            self.save_button.enabled = True
        if not r.get("ok"):
            self.message.text, self.message.visible = r.get("error") or "That didn't work.", True
            return
        self.raise_event("x-close-alert", value=r["code"])
