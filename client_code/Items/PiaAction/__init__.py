from anvil import *

from ._anvil_designer import PiaActionTemplate
from ... import state


class PiaAction(PiaActionTemplate):
    """One action of the plan at the end. item = {id, n, what, who, by, done, can_edit}. Raises x-edit(row) and x-off(row)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        bits = (["done"] if i["done"] else []) + [i["who"] or "nobody yet"] + (["by %s %s" % (state.short_date(i["by"]), i["by"][:4])] if i["by"] else ["no date yet"])
        self.meta.text = " · ".join(bits)
        self.edit.visible = self.off.visible = i["can_edit"]

    @handle("edit", "click")
    def edit_click(self, **event_args):
        self.parent.raise_event("x-edit", row=self.item)

    @handle("off", "click")
    def off_click(self, **event_args):
        self.parent.raise_event("x-off", row=self.item)
