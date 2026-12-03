from anvil import *

from ._anvil_designer import ReportThemeTemplate


class ReportTheme(ReportThemeTemplate):
    """#report: one theme of buyer questions. item: {theme, covered, partly, open, na, total, pct, questions}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        t: dict = self.item
        bits = ["%d of %d covered" % (t["covered"], t["total"])]
        if t.get("partly"):
            bits.append("%d partly" % t["partly"])
        if t.get("open"):
            bits.append("%d not yet" % t["open"])
        if t.get("na"):
            bits.append("%d not applicable" % t["na"])
        self.counts.text = ", ".join(bits)
        self.meter.tone = "good" if t["covered"] == t["total"] else "brand"
        self.meter.label = "%s questions covered" % t["theme"]
        self.questions_panel.items = t.get("questions") or []
