from anvil import *

from ._anvil_designer import MapRowTemplate
from ... import state


class MapRow(MapRowTemplate):
    """One job and the clauses it counts toward. item = a topic of Controls.get_controls."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.heading(self.title, 3)
        self.box.classes["mp-" + i["state"]] = True
        self.items_panel.items = i["items"]
        for el, b in zip((self.soc2, self.iso, self.law25), i["books"]):
            el.text = b["marks"] or "no match"
            el.role = ["mp-mark"] + (["mp-hit"] if b["marks"] and i["state"] == "done" else []) + ([] if b["marks"] else ["mp-none"])
