from anvil import *

from ._anvil_designer import HomeMilestoneTemplate
from ... import state


class HomeMilestone(HomeMilestoneTemplate):
    """A milestone line on the overview. item = {key, title, goal, roll}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item["roll"]
        self.meter.value = r["pct"]
        self.meter.tone = "good" if r["lists"] and r["complete"] == r["lists"] else "brand"
        self.pct.text = state.pct(r["pct"])
        state.set_attr(self.link, "href", "#plan")
        state.set_attr(self.link, "aria-label", "%s %s, %d%%" % (self.item["key"], self.item["title"], r["pct"]))
