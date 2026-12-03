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
        self.meta.text = ("You are " + self.item["role_label"]) if current and self.item.get("role_label") else ""
        self.meta.visible = bool(self.meta.text)
        state.set_control_attr(self.switch_button, "aria-label", "Switch to " + (self.item.get("name") or "workspace"))

    @handle("switch_button", "click")
    def switch_button_click(self, **event_args):
        self.parent.raise_event("x-switch", org_id=self.item["id"])
