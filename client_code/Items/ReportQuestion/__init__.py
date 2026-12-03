from anvil import *

from ._anvil_designer import ReportQuestionTemplate
from ... import state

STATUS = {"covered": ("Covered", "cs-ok"), "partly": ("Partly", "cs-part"), "open": ("Not yet", "cs-open"),
          "na": ("Not applicable", "cs-na")}


class ReportQuestion(ReportQuestionTemplate):
    """#report: one buyer question with its coverage."""

    def __init__(self, **properties):
        super().__init__(**properties)
        text, role = STATUS.get(self.item.get("status"), STATUS["open"])
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        self.pct.text = state.pct(self.item.get("pct"))
        self.pct.visible = self.item.get("status") != "na"
