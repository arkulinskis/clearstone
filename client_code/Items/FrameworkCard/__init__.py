from anvil import *

from ._anvil_designer import FrameworkCardTemplate
from ... import router, state

TONE = {"law": "cs-part", "buyer": "cs-ok", "rec": "cs-open", "later": "cs-na"}


class FrameworkCard(FrameworkCardTemplate):
    """A framework as a link row (frameworks page, overview). item = a Frameworks card without reqs:
    {key, name, short, kind, tier, tier_label, reasons, selected, roll{met, applicable, pct, evidence}}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        r = it.get("roll") or {}
        state.set_attr(self.link, "href", router.href("framework", it["key"]))
        self.chip.text = it["tier_label"]
        self.chip.role = ["cs-chip", TONE.get(it["tier"], "cs-open")]
        self.name.text = "%s · %s" % (it["name"], it["kind"]) if it["name"] != it["short"] else it["kind"]
        self.why.text = (it.get("reasons") or [""])[0]
        self.why.visible = bool(self.why.text)
        self.met.text = "%d/%d" % (r.get("met", 0), r.get("applicable", 0))
        self.meter.value = r.get("pct") or 0
        self.meter.tone = "good" if (r.get("pct") or 0) >= 100 else "brand"
        self.meter.label = "%s requirements met" % it["short"]
        self.evidence.text = "Plan evidence %s" % state.pct(r.get("evidence"))
        self.link.classes["out"] = not it.get("selected")
