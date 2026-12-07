from anvil import *

from ._anvil_designer import FlagNoteTemplate


class FlagNote(FlagNoteTemplate):
    """A headline warning from the compliance profile (medical device, drug advertising ...). item = {tone, title, text}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.box.classes["note"] = self.item.get("tone") == "note"
