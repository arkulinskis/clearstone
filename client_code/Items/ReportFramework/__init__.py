from anvil import *

from ._anvil_designer import ReportFrameworkTemplate
from ... import state


class ReportFramework(ReportFrameworkTemplate):
    """#report: one framework in the workspace's scope: why it applies, requirements met, plan evidence behind it.
    item = a Frameworks.summary_for card {key, name, short, tier_label, reasons, roll{met, applicable, pct, evidence}}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r: dict = self.item.get("roll") or {}
        self.why.text = self.item.get("tier_label") or ""
        self.complete.text = "%d of %d met" % (r.get("met", 0), r.get("applicable", 0))
        self.item_count.text = state.pct(r.get("evidence"))
        self.pct.text = state.pct(r.get("pct"))
        self.meter.value = r.get("pct") or 0
        self.meter.tone = "good" if (r.get("pct") or 0) >= 100 else "brand"
        self.meter.label = self.item.get("name") or "Framework"
