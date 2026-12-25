from anvil import *

from ._anvil_designer import EvidencePickTemplate


class EvidencePick(EvidencePickTemplate):
    """Tick the evidence that backs an answer. Closes with the list of ids, or None on Cancel."""

    def __init__(self, shelf, chosen=(), **properties):
        super().__init__(**properties)
        self._rows = [dict(e, on=e["id"] in chosen) for e in shelf or []]
        self.rows_panel.items = self._rows
        self.empty.visible = not self._rows
        self.save_button.visible = bool(self._rows)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=[e["id"] for e in self._rows if e["on"]])
