from anvil import *

from ._anvil_designer import EvidenceChipTemplate


class EvidenceChip(EvidenceChipTemplate):
    """Evidence on a client answer. item = {id, title, fresh, share}. Says why a client wouldn't see it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e = self.item
        why = "expired, hidden from the client" if e["fresh"] == "expired" else "only your team sees it" if not e["share"] else "expires soon" if e["fresh"] == "soon" else ""
        self.title.text = e["title"] + (" (%s)" % why if why else "")
        self.classes["off"] = bool(why) and why != "expires soon"
