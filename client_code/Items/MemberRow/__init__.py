from anvil import *

from ._anvil_designer import MemberRowTemplate
from ... import state

ROLE_ITEMS = [("Owner", "owner"), ("Admin", "admin"), ("Contributor", "contributor"), ("Viewer", "viewer")]


class MemberRow(MemberRowTemplate):
    """#team: one member. Owners and admins change the role and the approve right here (saved straight away) or
    remove the person. The page adds item["manage"] (may I edit) and item["i_am_owner"].
    Raises x-reload on the panel after any change."""

    def __init__(self, **properties):
        super().__init__(**properties)
        m: dict = self.item
        self.initials.name = m.get("name") or ""
        self.name.text = (m.get("name") or "Someone") + (" (you)" if m.get("you") else "")
        bits = []
        if m.get("added"):
            bits.append("Joined %s %s" % (state.short_date(m["added"]), m["added"][:4]))
        if m.get("demo"):
            bits.append("demo person")
        self.added.text = ", ".join(bits)
        manage = bool(m.get("manage"))
        # only an owner may make or change owners (the server checks too)
        editable = manage and (m.get("role") != "owner" or bool(m.get("i_am_owner")))
        self.role_box.items = ROLE_ITEMS if m.get("i_am_owner") or m.get("role") == "owner" else ROLE_ITEMS[1:]
        self.role_box.selected_value = m.get("role")
        state.set_control_attr(self.role_box, "aria-label", "Role of %s" % (m.get("name") or "this member"))
        self.role_box.visible = editable
        self.role_text.text = m.get("role_label") or ""
        self.role_text.visible = not editable
        self.approve_box.checked = bool(m.get("can_approve"))
        self.approve_box.enabled = m.get("role") in ("admin", "contributor")
        self.approve_box.visible = editable
        self.approve_text.text = "Can approve" if m.get("can_approve") else "Can't approve"
        self.approve_text.visible = not editable
        self.remove_button.visible = editable and not m.get("you")
        state.set_control_attr(self.remove_button, "aria-label", "Remove %s" % (m.get("name") or "this member"))

    def _save(self):
        role = self.role_box.selected_value
        approve = bool(self.approve_box.checked) and role in ("admin", "contributor")
        if state.call("set_member", self.item["id"], role, approve):
            state.toast("Access changed", "ok")
        self.parent.raise_event("x-reload")

    @handle("role_box", "change")
    def role_box_change(self, **event_args):
        self._save()

    @handle("approve_box", "change")
    def approve_box_change(self, **event_args):
        if not self.approve_box.checked and self.item.get("can_approve"):
            if not confirm("%s keeps everything they already approved, but can't verify items or sign off checklists from now on."
                           % (self.item.get("name") or "This person"), title="Remove the approve right?",
                           buttons=[("Cancel", False), ("Remove the right", True)], role="app-dialog"):
                self.approve_box.checked = True
                return
        self._save()

    @handle("remove_button", "click")
    def remove_button_click(self, **event_args):
        name = self.item.get("name") or "this person"
        if confirm("%s loses access to this workspace. Their past ticks, approvals and sign-offs stay in the record." % name,
                   title="Remove %s?" % name, buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("remove_member", self.item["id"]) is not None:
                state.toast("Removed", "ok")
            self.parent.raise_event("x-reload")
