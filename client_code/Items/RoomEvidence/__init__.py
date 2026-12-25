from anvil import *

from ._anvil_designer import RoomEvidenceTemplate
from ... import state


class RoomEvidence(RoomEvidenceTemplate):
    """Evidence a client may see. item = {title, kind, link, issued, expires}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e = self.item
        bits = [e["kind"]]
        if e["issued"]:
            bits.append("made %s %s" % (state.short_date(e["issued"]), e["issued"][:4]))
        if e["expires"]:
            bits.append("good until %s %s" % (state.short_date(e["expires"]), e["expires"][:4]))
        self.meta.text = " · ".join(bits)
        self.link.visible = bool(e["link"])
        self.link.url = e["link"] or ""
