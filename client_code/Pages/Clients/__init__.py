from anvil import *

from ._anvil_designer import ClientsTemplate
from ... import router, state


class Clients(ClientsTemplate):
    """#clients: every client with go-live, readiness and its own checklists; Add a client (owners and admins)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.kinds = []
        self._load()

    def _load(self):
        d = state.call("get_clients", bool(self.archived_box.checked))
        if not d:
            return
        state.set_ws(d["ws"])
        manage = state.can("manage")
        self.kinds = d["kinds"]
        clients = d["clients"]
        self.add_button.visible = manage
        self.clients_panel.items = clients
        self.empty.visible = not clients
        self.empty_viewer.visible = not manage
        self.stats.visible = bool(clients)
        live = [c for c in clients if not c.get("archived")]
        self.s_count.text = str(len(live))
        self.s_count_label.text = "client" if len(live) == 1 else "clients"
        soon = [c for c in live if c.get("days") is not None and 0 <= c["days"] <= 30]
        self.s_soon.text = str(len(soon))
        self.s_global.text = state.pct((d.get("global") or {}).get("pct"))

    @handle("archived_box", "change")
    def archived_box_change(self, **event_args):
        self._load()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        from ...Dialogs.ClientDialog import ClientDialog
        new_id = alert(ClientDialog(self.kinds), buttons=[], role="app-dialog")
        if new_id:
            router.go("client", new_id)
