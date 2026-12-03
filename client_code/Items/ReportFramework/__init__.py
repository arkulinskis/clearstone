from anvil import *

from ._anvil_designer import ReportFrameworkTemplate
from ... import state


class ReportFramework(ReportFrameworkTemplate):
    """#report: one framework (SOC 2, HIPAA, Law 25 ...) across the checklists tagged with it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r: dict = self.item.get("roll") or {}
        self.complete.text = "%d of %d checklists" % (r.get("complete", 0), r.get("lists", 0))
        self.item_count.text = "%d of %d items" % (r.get("report_done", 0), r.get("applicable", 0))
        self.pct.text = state.pct(r.get("pct"))
        self.meter.value = r.get("pct") or 0
        self.meter.tone = "good" if (r.get("pct") or 0) >= 100 else "brand"
        self.meter.label = self.item.get("name") or "Framework"
