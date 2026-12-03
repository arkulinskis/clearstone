from anvil import *

from ._anvil_designer import ReportGapTemplate


class ReportGap(ReportGapTemplate):
    """#report: one known gap of the workspace's stack, with the checklists that close it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        codes = self.item.get("checklists") or []
        self.lists.text = "Closed by " + ", ".join(codes) if codes else ""
        self.lists.visible = bool(codes)
