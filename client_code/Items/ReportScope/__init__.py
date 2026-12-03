from anvil import *

from ._anvil_designer import ReportScopeTemplate


class ReportScope(ReportScopeTemplate):
    """#report: one checklist marked not applicable, with the reason given."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.reason.text = self.item.get("reason") or "No reason recorded."
