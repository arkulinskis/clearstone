from anvil import *

from ._anvil_designer import ChangeRowTemplate
from ... import state


class ChangeRow(ChangeRowTemplate):
    """One rule change. item = Changes._dict + can_edit. Raises x-changed after "We looked at it" or taking that back."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.heading(self.title, 2)
        self.when.text = state.month_year(i["changed"])
        state.set_attr(self.source_link, "href", i["url"])
        self.read.text = "Read by us on %s %s." % (state.short_date(i["checked"]), i["checked"][:4])
        self.items_panel.items = i["items"]
        self.look.visible = i["can_edit"]
        self.look.text = "Put it back on the list" if i["looked"] else "We looked at it"
        self.look.role = ["btn", "btn-sm", "btn-ghost"] if i["looked"] else ["btn", "btn-sm", "ic-check"]
        state.set_control_attr(self.look, "aria-label", "%s: %s" % (self.look.text, i["title"]))
        self.looked.text = "%s looked at it, %s%s" % (i["looked_by"], state.short_date(i["looked_at"]), ": " + i["looked_note"] if i["looked_note"] else "") if i["looked"] else ""
        self.looked.visible = i["looked"]
        self.box.classes["ch-seen"] = i["looked"]

    @handle("look", "click")
    def look_click(self, **event_args):
        if self.item["looked"]:
            done = state.call("undo_look", self.item["id"])
        else:
            from ...Dialogs.ReasonDialog import ReasonDialog
            note = alert(ReasonDialog(title="What did you decide?", caption="A note for your team (optional)", intro="It goes in the audit log with your name. No item is ticked or changed.",
                                      placeholder="Doesn't change our plan: we don't sell in the US.", button="We looked at it", required=False), buttons=[], role="app-dialog")
            if note is None:
                return
            done = state.call("look_at_change", self.item["id"], note)
        if done:
            self.parent.raise_event("x-changed")
