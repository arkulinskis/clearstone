import anvil.server
from anvil import *

from ._anvil_designer import ClientTemplate
from ... import router, state
from ...Items.ClientCard import golive_text

PermissionDenied = getattr(anvil.server, "PermissionDenied")  # raised for a client outside this workspace


class Client(ClientTemplate):
    """#client/<id>: one client: go-live countdown, readiness, its four checklists, the global checklists it relies
    on, notes; Edit (owners and admins)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.client_id = args[0] if args else None
        self.data: dict = {}
        self._load()

    def _load(self):
        d = None
        if self.client_id:
            try:
                d = anvil.server.call("get_client_page", self.client_id)
            except PermissionDenied:
                d = None
        self.missing.visible = d is None
        self.page.visible = d is not None
        if d is None:
            self.title.text = "Client not found"
            return
        state.set_ws(d["ws"])
        self.data = d
        c: dict = d["client"]
        self.title.text = c["name"]
        self.kind.text = c.get("kind_label") or ""
        self.archived.visible = bool(c.get("archived"))
        self.contact.text = c.get("contact") or ""
        self.contact.visible = bool(c.get("contact"))
        self.golive.text = golive_text(c.get("go_live"), c.get("days"))
        self.edit_button.visible = state.can("manage")
        roll: dict = c.get("roll") or {}
        self.s_ready.text = state.pct(c.get("ready_pct"))
        self.s_own.text = state.pct(roll.get("pct"))
        self.s_global.text = state.pct(c.get("global_pct"))
        self.s_complete.text = str(roll.get("complete", 0))
        lists = []
        for s in c.get("lists") or []:
            row = dict(s)
            row["client_id"] = c["id"]
            lists.append(row)
        self.lists_panel.items = lists
        self.foundation_panel.items = c.get("foundation") or []
        rooms = state.call_quiet("get_rooms", self.client_id) or {}
        self.rooms_panel.items = rooms.get("rooms") or []
        self.rooms_none.visible = not rooms.get("rooms")
        self.room_button.visible = state.can("edit")
        self.notes.text = c.get("notes") or "No notes yet."
        self.notes.role = ["cl-notes"] if c.get("notes") else ["cl-notes", "fine-print"]

    @handle("room_button", "click")
    def room_button_click(self, **event_args):
        r = state.call("create_room", self.client_id, "")
        if r:
            router.go("desk", r["id"])

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        from ...Dialogs.ClientDialog import ClientDialog
        if alert(ClientDialog(self.data.get("kinds"), self.data.get("client")), buttons=[], role="app-dialog"):
            self._load()
