from anvil import *

from ._anvil_designer import BigQuestionTemplate
from ... import state

STATUS = {"covered": ("Ready to answer", "cs-ok"), "partly": ("Partly covered", "cs-part"),
          "open": ("Not covered yet", "cs-open"), "na": ("Out of scope", "cs-na")}


class BigQuestion(BigQuestionTemplate):
    """Q-01 / Q-02 on the overview. item = {code, question, status, pct, lists[{code, title, pct}]}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        text, tone = STATUS.get(it["status"], STATUS["open"])
        self.chip.text = text
        self.chip.role = ["cs-chip", tone]
        self.meter.value = it["pct"]
        self.meter.tone = "good" if it["status"] == "covered" else "brand"
        self.lead.text = "%d%% across the checklists that answer it:" % it["pct"]
        self.lists_panel.items = it["lists"]
