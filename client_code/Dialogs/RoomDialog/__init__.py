import datetime

import anvil.server
from anvil import *

from ._anvil_designer import RoomDialogTemplate
from ... import state


class RoomDialog(RoomDialogTemplate):
    """An answer room's settings. Closes with True after a save, "deleted" after deleting, None on Cancel."""

    def __init__(self, room, **properties):
        super().__init__(**properties)
        self.room = room
        self.title_box.text, self.intro_box.text = room["title"], room["intro"]
        self.expires_box.date = datetime.date.fromisoformat(room["expires"][:10]) if room["expires"] else None
        self.code_tick.checked = room["has_code"]
        self.code_box.placeholder = "Leave empty to keep the current code" if room["has_code"] else "At least 6 characters"
        self.code_part.visible = room["has_code"]

    @handle("code_tick", "change")
    def code_tick_change(self, **event_args):
        self.code_part.visible = bool(self.code_tick.checked)

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        typed = (self.code_box.text or "").strip()
        code = None
        if not self.code_tick.checked:
            code = "" if self.room["has_code"] else None
        elif typed:
            code = typed
        elif not self.room["has_code"]:
            self._error("Type the access code, or untick the box.")
            return
        r = anvil.server.call("update_room", self.room["id"], self.title_box.text or "", self.intro_box.text or "",
                              self.expires_box.date.isoformat() if self.expires_box.date else "", code)
        if not r["ok"]:
            self._error(r["error"])
            return
        state.toast("Saved", "ok")
        self.raise_event("x-close-alert", value=True)

    @handle("link_button", "click")
    def link_button_click(self, **event_args):
        if confirm("The link you sent stops working. You'll have to send the new one.", title="Make a new link?",
                   buttons=[("Cancel", False), ("Make a new link", True)], role="app-dialog"):
            if state.call("new_room_link", self.room["id"]):
                state.toast("New link made", "ok")
                self.raise_event("x-close-alert", value=True)

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The questions and answers in it are deleted for good. Your library answers stay.", title="Delete this room?",
                   buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_room", self.room["id"]):
                self.raise_event("x-close-alert", value="deleted")
