from anvil import *
from anvil.js import window

from ._anvil_designer import InviteRowTemplate
from ... import state


class InviteRow(InviteRowTemplate):
    """#team: one invite nobody has used yet. Copy the code, or cancel it (raises x-reload on the panel)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i: dict = self.item
        bits = [i.get("role_label") or ""]
        if i.get("can_approve"):
            bits.append("can approve")
        if i.get("created"):
            bits.append("made " + state.ago(i["created"]))
        self.meta.text = ", ".join(b for b in bits if b)

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        window.navigator.clipboard.writeText(self.item["code"])
        state.toast("Code copied", "ok")

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        if confirm("The code %s stops working." % self.item["code"], title="Cancel this invite?",
                   buttons=[("Keep it", False), ("Cancel invite", True)], role="app-dialog"):
            if state.call("revoke_invite", self.item["id"]) is not None:
                state.toast("Invite cancelled", "ok")
            self.parent.raise_event("x-reload")
