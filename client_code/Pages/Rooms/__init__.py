from anvil import *

from ._anvil_designer import RoomsTemplate
from ... import router, state


class Rooms(RoomsTemplate):
    """#rooms: every client answer room, and starting a new one."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        d = state.call("get_rooms", None)
        if not d:
            return
        state.set_ws(d["ws"])
        self.rooms_panel.items = d["rooms"]
        self.rooms_box.visible = bool(d["rooms"])
        edit = state.can("edit")
        self.start_box.visible = edit
        self.client_box.items = [(c[0], c[1]) for c in d["clients"]]
        self.client_box.include_placeholder = True
        self.client_box.placeholder = "Choose a client"
        self.pick_box.visible = bool(d["clients"])
        self.no_clients.visible = not d["clients"]
        self.ready.text = ("You have %s ready to reuse." % state.plural(d["ready"], "approved answer")) if d["ready"] else \
            "You have no approved answers yet. You can write them in the room, or start with Buyer questions."
        p = d["pack"]
        self.pack_line.visible = p["gate"] and not p["unlocked"]

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        if not self.client_box.selected_value:
            state.toast("Choose a client first.", "error")
            return
        r = state.call("create_room", self.client_box.selected_value, "")
        if r:
            router.go("desk", r["id"])

    @handle("pack_link", "click")
    def pack_link_click(self, **event_args):
        from ... import lifetime
        lifetime.offer("Having more than one answer room open")
