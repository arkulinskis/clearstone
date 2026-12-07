from anvil import *

from ._anvil_designer import SuggestRowTemplate
from ... import router, state


class SuggestRow(SuggestRowTemplate):
    """#scope: one suggested framework with its tier, the reasons (citing the answers) and an "in my plan" tick.
    item = {key, name, short, kind, tier, tier_label, reasons[], on, n_reqs, first}. first = show the tier heading."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.tier_head.text = it["tier_label"]
        self.tier_head.visible = bool(it.get("first"))
        self.tier_head.role = ["sc-tier", "sc-tier-" + it["tier"]]
        if it.get("first"):
            state.heading(self.tier_head, 3)
        self.box.checked = bool(it.get("on"))
        self.box.text = ""
        state.set_control_attr(self.box, "aria-label", "Include %s in my plan" % it["short"])
        self.reasons.text = " ".join(it.get("reasons") or [])
        self.link_text.text = "%d requirements" % it.get("n_reqs", 0)
        state.set_attr(self.link, "href", router.href("framework", it["key"]))
        self.row.classes["on"] = bool(it.get("on"))

    @handle("box", "change")
    def box_change(self, **event_args):
        self.item["on"] = bool(self.box.checked)
        self.row.classes["on"] = self.item["on"]
        self.parent.raise_event("x-picked")
