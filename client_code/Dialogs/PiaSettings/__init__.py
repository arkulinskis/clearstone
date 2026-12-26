import anvil.server
from anvil import *

from ._anvil_designer import PiaSettingsTemplate
from ... import state


class PiaSettings(PiaSettingsTemplate):
    """Title, language and client of an assessment; archive or delete it. Closes with True, "gone" or None."""

    def __init__(self, a, clients, **properties):
        super().__init__(**properties)
        self._a = a
        self.heading.text = "Settings"
        state.heading(self.heading, 2)
        self.title_box.text = a["title"]
        self.lang_box.items = [("English", "en"), ("Français", "fr")]
        self.lang_box.selected_value = a["lang"]
        self.client_box.items = [(c[0], c[1]) for c in clients]
        self.client_box.include_placeholder, self.client_box.placeholder = True, "No client"
        self.client_box.selected_value = a["client_id"] if any(c[1] == a["client_id"] for c in clients) else None
        self.archive_button.text = "Bring it back" if a["archived"] else "Archive"
        self.archive_button.visible = state.can("manage")
        self.delete_button.visible = state.can("manage") and not a["version"]
        self.save_button.visible = not a["archived"]

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = anvil.server.call("pia_update", self._a["id"], self.title_box.text or "", self.lang_box.selected_value, self.client_box.selected_value)
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=True)

    @handle("archive_button", "click")
    def archive_button_click(self, **event_args):
        if state.call("pia_archive", self._a["id"], not self._a["archived"]):
            self.raise_event("x-close-alert", value=True)

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Every answer in it is deleted for good.", title="Delete this draft?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("pia_delete", self._a["id"]):
                self.raise_event("x-close-alert", value="gone")
