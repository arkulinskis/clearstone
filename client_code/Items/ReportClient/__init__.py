from anvil import *

from ._anvil_designer import ReportClientTemplate
from ... import state
from ..ClientCard import golive_text


class ReportClient(ReportClientTemplate):
    """#report: one client (go-live, its own checklists, readiness)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        c: dict = self.item
        r: dict = c.get("roll") or {}
        self.golive.text = golive_text(c.get("go_live"), c.get("days"))
        self.own.text = "%d of %d own checklists" % (r.get("complete", 0), r.get("lists", 0))
        self.pct.text = state.pct(c.get("ready_pct")) + " ready"
        self.meter.label = "%s readiness" % (c.get("name") or "Client")
