from anvil import *
from anvil.js import window

from ._anvil_designer import TeamTemplate
from ... import router, state

INVITE_ROLES = [("Contributor", "contributor"), ("Admin", "admin"), ("Viewer", "viewer")]
STACKS = [("Cloud platform (AWS, Azure, GCP)", "cloud"), ("Anvil app + self-hosted worker", "anvil"),
          ("Something else / not sure", "other")]


class Team(TeamTemplate):
    """#team: members (role + approve right, saved straight away), invites with codes, workspace settings,
    leave. Viewers and contributors see the list read-only."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.regions = {"Canada": self.reg_canada, "Quebec": self.reg_quebec, "Ontario": self.reg_ontario,
                        "United States": self.reg_us, "Europe": self.reg_europe}
        self.invite_role_box.items = INVITE_ROLES
        self.invite_role_box.selected_value = "contributor"
        self.stack_box.items = STACKS
        state.set_control_attr(self.email_box, "autocomplete", "email")
        self.code_part.visible = False
        self.members_panel.add_event_handler("x-reload", self._reload)
        self.invites_panel.add_event_handler("x-reload", self._reload)
        self._load()
        self._show_settings()

    def _load(self):
        d = state.call("get_team")
        if not d:
            return
        state.set_ws(d["ws"])
        ws: dict = d["ws"] or {}
        manage = state.can("manage")
        i_am_owner = ws.get("role") == "owner"
        self.sub.text = "%s. You are %s here%s." % (ws.get("name") or "This workspace", (ws.get("role_label") or "a member").lower(),
                                                    ", with the approve right" if ws.get("can_approve") and not i_am_owner else "")
        members = []
        for m in d["members"]:
            row = dict(m)
            row["manage"], row["i_am_owner"] = manage, i_am_owner
            members.append(row)
        self.members_panel.items = members
        self.member_count.text = state.plural(len(members), "person", "people")
        self.invite_part.visible = manage
        self.invites_part.visible = manage
        self.settings_part.visible = manage
        self.invites_panel.items = d["invites"]
        self.no_invites.visible = not d["invites"]

    def _reload(self, **event_args):
        self._load()

    def _show_settings(self):
        ws: dict = state.ws() or {}
        self.org_name_box.text = ws.get("name") or ""
        self.product_box.text = ws.get("product") or ""
        self.stack_box.selected_value = ws.get("stack") or "other"
        have = ws.get("regions") or []
        for name, box in self.regions.items():
            box.checked = name in have

    @handle("invite_role_box", "change")
    def invite_role_box_change(self, **event_args):
        viewer = self.invite_role_box.selected_value == "viewer"
        self.invite_approve_box.enabled = not viewer
        if viewer:
            self.invite_approve_box.checked = False

    @handle("invite_button", "click")
    def invite_button_click(self, **event_args):
        role = self.invite_role_box.selected_value
        r = state.call("invite", (self.email_box.text or "").strip(), role,
                       bool(self.invite_approve_box.checked) and role != "viewer")
        if not r:
            return
        self.new_code.text = r["code"]
        self.code_part.visible = True
        self.email_box.text = ""
        self.invite_approve_box.checked = False
        state.toast("Invite code made", "ok")
        self._load()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        window.navigator.clipboard.writeText(self.new_code.text)
        state.toast("Code copied", "ok")

    @handle("save_org_button", "click")
    def save_org_button_click(self, **event_args):
        name = (self.org_name_box.text or "").strip()
        if len(name) < 2:
            state.toast("Give the workspace a name (at least 2 characters).", "error")
            return
        regions = [n for n, box in self.regions.items() if box.checked]
        r = state.call("update_org", name, self.product_box.text or "", self.stack_box.selected_value, regions)
        if r:
            state.set_ws(r["ws"])
            state.toast("Settings saved", "ok")
            router.go("team")  # reopen, so the header shows the new workspace name

    @handle("leave_button", "click")
    def leave_button_click(self, **event_args):
        name = (state.ws() or {}).get("name") or "this workspace"
        if not confirm("You lose access to %s straight away. Your past work stays in the record." % name,
                       title="Leave %s?" % name, buttons=[("Stay", False), ("Leave workspace", True)], role="app-dialog"):
            return
        r = state.call("leave_org")
        if r:
            state.set_ws(r["ws"])
            state.toast("You left %s" % name, "ok")
            router.go("home" if r["ws"] else "start")
