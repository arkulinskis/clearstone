from anvil import *

from ._anvil_designer import ShelfChipTemplate
from ... import state


class ShelfChip(ShelfChipTemplate):
    """Shelf evidence on a checklist item. item = {use_id, title, link, expires, fresh, can_edit}. Raises x-off(use_id)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e = self.item
        when = {"expired": "expired %s" % state.short_date(e["expires"]), "soon": "expires %s" % state.short_date(e["expires"])}.get(e["fresh"], "")
        self.title.text = e["title"] + (" (%s)" % when if when else "")
        self.title.url = e["link"] or ""
        self.classes["off"] = e["fresh"] == "expired"
        self.off_button.visible = e["can_edit"]
        state.set_control_attr(self.off_button, "aria-label", "Take off " + e["title"])

    @handle("off_button", "click")
    def off_button_click(self, **event_args):
        self.parent.raise_event("x-off", use_id=self.item["use_id"])
