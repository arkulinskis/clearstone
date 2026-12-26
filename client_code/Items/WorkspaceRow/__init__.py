from anvil import *

from ._anvil_designer import WorkspaceRowTemplate
from ... import state


class WorkspaceRow(WorkspaceRowTemplate):
    """#start -> Your workspaces: one workspace. item = {id, name, current, role_label}. Switch raises x-switch."""

    def __init__(self, **properties):
        super().__init__(**properties)
        current = bool(self.item.get("current"))
        self.current_chip.visible = current
        self.switch_button.visible = not current
        i = self.item
        self.meta.text = " · ".join([i["role"]] + (["sample"] if i["sample"] else []))
        busy = []
        if not i["locked"]:
            busy += ["%s overdue" % state.plural(i["late"], "item")] if i["late"] else []
            busy += ["%s expired" % state.plural(i["expired"], "proof")] if i["expired"] else []
            busy += ["%s waiting" % state.plural(i["asked"], "buyer question")] if i["asked"] else []
            days = i["deal_days"]
            busy += ["a buyer's date %s" % ("passed %s ago" % state.plural(-days, "day") if days < 0 else "today" if days == 0 else "in " + state.plural(days, "day"))] if days is not None else []
            busy += ["%s due within two weeks" % state.plural(i["soon"], "item")] if i["soon"] else []
        self.now.text = "Figures are in the Buyer Room pack." if i["locked"] else ", ".join(busy) + "." if busy else "Nothing is late."
        self.now.role = ["st-now"] + (["st-hot"] if not i["locked"] and (i["late"] or i["expired"] or i["asked"]) else [])
        self.pct.text = "" if i["locked"] else "%d%% ready" % i["pct"]
        state.set_control_attr(self.switch_button, "aria-label", "Switch to " + (self.item.get("name") or "workspace"))

    @handle("switch_button", "click")
    def switch_button_click(self, **event_args):
        self.parent.raise_event("x-switch", org_id=self.item["id"])
