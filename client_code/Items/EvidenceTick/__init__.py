from anvil import *

from ._anvil_designer import EvidenceTickTemplate


class EvidenceTick(EvidenceTickTemplate):
    """A tick box for one piece of evidence. item = {id, title, fresh, share, on}; ticking changes item["on"]."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e = self.item
        self.tick.text = e["title"]
        self.tick.checked = e["on"]
        self.why.text = "Expired" if e["fresh"] == "expired" else "Client may see it" if e["share"] else "Team only"

    @handle("tick", "change")
    def tick_change(self, **event_args):
        self.item["on"] = bool(self.tick.checked)
