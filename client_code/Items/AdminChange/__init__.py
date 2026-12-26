from anvil import *

from ._anvil_designer import AdminChangeTemplate
from ... import state


class AdminChange(AdminChangeTemplate):
    """A rule change on the admin's list. item = Changes._dict. Raises x-edit(row)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.meta.text = "%s, source read on %s %s, touches %s" % (state.month_year(i["changed"]), state.short_date(i["checked"]), i["checked"][:4], ", ".join(i["codes"]))
        self.chip.visible = not i["live"]
        state.set_control_attr(self.edit, "aria-label", "Change: " + i["title"])

    @handle("edit", "click")
    def edit_click(self, **event_args):
        self.parent.raise_event("x-edit", row=self.item)
