import datetime

import anvil.server
from anvil import *

from ._anvil_designer import ClientDialogTemplate
from ... import state


def _date(iso):
    if not iso:
        return None
    return datetime.date(int(iso[:4]), int(iso[5:7]), int(iso[8:10]))


class ClientDialog(ClientDialogTemplate):
    """Add a client, or edit one (client = the client dict from get_client_page). Closes with the client's id after
    a save, None on Cancel. Open with alert(ClientDialog(kinds, client), buttons=[], role="app-dialog")."""

    def __init__(self, kinds, client=None, **properties):
        super().__init__(**properties)
        self.client = client
        self.kind_box.items = [(k[0], k[1]) for k in kinds or []]
        state.set_control_attr(self.name_box, "autocomplete", "organization")
        if client:
            self.heading.text = "Edit client"
            self.intro.visible = False
            self.save_button.text = "Save changes"
            self.name_box.text = client.get("name") or ""
            self.kind_box.selected_value = client.get("kind") or "other"
            self.contact_box.text = client.get("contact") or ""
            self.golive_box.date = _date(client.get("go_live"))
            self.notes_box.text = client.get("notes") or ""
            self.archived_box.checked = bool(client.get("archived"))
        else:
            self.kind_box.selected_value = "pharma"
        self.archive_part.visible = bool(client)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        name = (self.name_box.text or "").strip()
        if len(name) < 2:
            self._error("Give the client a name (at least 2 characters).")
            return
        d = self.golive_box.date
        go_live = d.isoformat() if d else None
        args = [name, self.kind_box.selected_value, self.contact_box.text or "", go_live, self.notes_box.text or ""]
        self.save_button.enabled = False
        try:
            if self.client:
                r = anvil.server.call("update_client", self.client["id"], *(args + [self.archived_box.checked]))
            else:
                r = anvil.server.call("add_client", *args)
        finally:
            self.save_button.enabled = True
        if not r.get("ok"):
            self._error(r.get("error") or "That didn't save.")
            return
        state.toast("Saved" if self.client else "Client added", "ok")
        self.raise_event("x-close-alert", value=r.get("id") or (self.client or {}).get("id"))

    def _error(self, text):
        self.message.text = text
        self.message.visible = True
