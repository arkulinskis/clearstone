from anvil import *

from ._anvil_designer import PiaRiskTemplate
from ... import state


class PiaRisk(PiaRiskTemplate):
    """One risk. item = Pia risk row + n. Raises x-edit(row) and x-off(row)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.num.text = str(i["pos"])
        self.effect.visible = bool(i["effect"])
        self.measure.text, self.measure.visible = "Measure: " + i["measure"] + (" (%s)" % i["keeper"] if i["keeper"] else ""), bool(i["measure"])
        for el, lv, word in ((self.before, i["before"], "Before"), (self.after, i["after"], "After")):
            el.text = "%s: %s" % (word, "%s (%d)" % (lv[1], lv[2]) if lv else "not scored")
            el.role = ["pi-lv", "pi-lv-" + (lv[0] if lv else "none")]
        self.edit.text = "Change" if i["before"] and i["after"] else "Score it"
        self.edit.visible = self.off.visible = i["can_edit"]
        state.set_control_attr(self.edit, "aria-label", "%s risk %d" % (self.edit.text, i["pos"]))
        state.set_control_attr(self.off, "aria-label", "Remove risk %d" % i["pos"])
        state.set_control_attr(self.edit, "data-key", "r-" + i["id"])

    @handle("edit", "click")
    def edit_click(self, **event_args):
        self.parent.raise_event("x-edit", row=self.item)

    @handle("off", "click")
    def off_click(self, **event_args):
        self.parent.raise_event("x-off", row=self.item)
