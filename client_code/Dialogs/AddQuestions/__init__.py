import anvil.server
from anvil import *

from ._anvil_designer import AddQuestionsTemplate
from ... import state


class AddQuestions(AddQuestionsTemplate):
    """Paste a client's questions or choose their file. Closes with True once something was loaded."""

    def __init__(self, room_id, **properties):
        super().__init__(**properties)
        self._id = room_id

    def _done(self, r):
        if not r["ok"]:
            self.message.text, self.message.visible = r["error"], True
            return
        text = "Loaded %s" % state.plural(r["added"], "question")
        if r["skipped"]:
            text += ", skipped %d the room had already" % r["skipped"]
        if r["over"]:
            text += ". %d didn't fit: a room holds 400" % r["over"]
        state.toast(text + ".", "ok")
        self.raise_event("x-close-alert", value=True)

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self.add_button.enabled = False
        try:
            r = anvil.server.call("add_room_questions", self._id, self.paste_box.text or "")
        finally:
            self.add_button.enabled = True
        self._done(r)

    @handle("file_box", "change")
    def file_box_change(self, file, **event_args):
        if file is None:
            return
        r = anvil.server.call("add_room_file", self._id, file)
        self.file_box.clear()
        self._done(r)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)
