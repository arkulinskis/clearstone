from anvil import *

from ._anvil_designer import PiaStepTemplate
from ... import state


class PiaStep(PiaStepTemplate):
    """One part of the assessment in the side list. item = {key, n, title, missing, on}. Raises x-step(key)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.redraw()

    def redraw(self):
        i = self.item
        done = i["missing"] == 0
        self.num.text = "✓" if done else str(i["n"])
        self.mark.classes["done"], self.btn.classes["on"] = done, i["on"]
        self.left.text = "done" if done else "%d left" % i["missing"] if i["missing"] is not None else ""
        state.set_attr(self.btn, "aria-current", "step" if i["on"] else None)
        state.set_attr(self.btn, "data-key", "s-" + i["key"])

    def pick(self, event):
        self.parent.raise_event("x-step", key=self.item["key"])
