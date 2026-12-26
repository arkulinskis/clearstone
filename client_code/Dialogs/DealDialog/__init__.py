import datetime

import anvil.server
from anvil import *

from ._anvil_designer import DealDialogTemplate
from ... import state


class DealDialog(DealDialogTemplate):
    """Set or change a buyer's date. Closes with the deadline's id, "gone" or None."""

    def __init__(self, clients, deal=None, **properties):
        super().__init__(**properties)
        self._deal = deal or {}
        d = self._deal
        self.heading.text = "Change the date" if d else "A buyer gave you a date"
        state.heading(self.heading, 2)
        self.client_box.items = [(c[0], c[1]) for c in clients]
        self.client_box.include_placeholder, self.client_box.placeholder = True, "Not a client yet"
        self.client_box.selected_value = d.get("client_id") if any(c[1] == d.get("client_id") for c in clients) else None
        self.client_part.visible = bool(clients)
        self.buyer_box.text, self.asked_box.text = d.get("buyer", ""), "\n".join(d.get("asked", []))
        if d.get("due"):
            self.due_box.date = datetime.date.fromisoformat(d["due"])
        self.delete_button.visible = bool(d)

    @handle("client_box", "change")
    def client_box_change(self, **event_args):
        if self.client_box.selected_value and not (self.buyer_box.text or "").strip():
            self.buyer_box.text = next(x[0] for x in self.client_box.items if x[1] == self.client_box.selected_value)

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = anvil.server.call("save_deal", self._deal.get("id", ""), self.buyer_box.text or "", self.due_box.date.isoformat() if self.due_box.date else "", self.asked_box.text or "",
                              self.client_box.selected_value)
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=r["id"])

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The plan and its ticks stay exactly as they are.", title="Remove this date?", buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("delete_deal", self._deal["id"]):
                self.raise_event("x-close-alert", value="gone")
