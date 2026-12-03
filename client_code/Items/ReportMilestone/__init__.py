from anvil import *

from ._anvil_designer import ReportMilestoneTemplate
from ... import state


class ReportMilestone(ReportMilestoneTemplate):
    """#report: one milestone line (checklists complete, signed off, percent done)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        m: dict = self.item
        r: dict = m.get("roll") or {}
        self.answers.text = "Answers: " + m["answers"] if m.get("answers") else ""
        self.answers.visible = bool(m.get("answers"))
        self.complete.text = "%d of %d complete" % (r.get("complete", 0), r.get("lists", 0))
        self.signed.text = "%d signed off" % r.get("signed", 0)
        self.pct.text = state.pct(r.get("pct"))
        self.meter.value = r.get("pct") or 0
        self.meter.tone = "good" if r.get("lists") and r.get("complete") == r.get("lists") else "brand"
        self.meter.label = m.get("title") or "Milestone"
