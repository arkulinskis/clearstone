import datetime

import anvil.server
from anvil import *

from ._anvil_designer import ChangeDialogTemplate
from ... import state


class ChangeDialog(ChangeDialogTemplate):
    """Admin: write or change a rule change. Closes with True after a save."""

    def __init__(self, row=None, **properties):
        super().__init__(**properties)
        self._row = row or {}
        r = self._row
        self.heading.text = "Change the entry" if r else "Add a rule change"
        state.heading(self.heading, 2)
        self.title_box.text, self.what_box.text, self.source_box.text, self.url_box.text = r.get("title", ""), r.get("what", ""), r.get("source", ""), r.get("url", "")
        self.codes_box.text, self.live_box.checked = ", ".join(r.get("codes", [])), r.get("live", True)
        self.changed_box.date = datetime.date.fromisoformat(r["changed"]) if r else None
        self.checked_box.date = datetime.date.fromisoformat(r["checked"]) if r else datetime.date.today()

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        vals = {"title": self.title_box.text or "", "what": self.what_box.text or "", "source": self.source_box.text or "", "url": self.url_box.text or "", "codes": self.codes_box.text or "",
                "changed": self.changed_box.date.isoformat() if self.changed_box.date else "", "checked": self.checked_box.date.isoformat() if self.checked_box.date else "", "live": bool(self.live_box.checked)}
        r = anvil.server.call("admin_save_change", self._row.get("id", ""), vals)
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=True)
