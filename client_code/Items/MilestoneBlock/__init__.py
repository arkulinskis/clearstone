from anvil import *

from ._anvil_designer import MilestoneBlockTemplate
from ... import state


class MilestoneBlock(MilestoneBlockTemplate):
    """A milestone on the plan page: its goal, the buyer questions it answers, progress, and its checklists.
    item = {key, title, goal, answers, roll, lists (already filtered by the page)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        r = it["roll"]
        state.heading(self.title, 2)
        state.set_attr(self.box, "id", "ms-" + it["key"])
        self.answers.text = "Answers: " + it["answers"]
        self.pct.text = state.pct(r["pct"])
        self.meter.value = r["pct"]
        self.meter.tone = "good" if r["lists"] and r["complete"] == r["lists"] else "brand"
        self.count.text = "%d of %d checklists complete" % (r["complete"], r["lists"])
        self.lists_panel.items = it["lists"]
