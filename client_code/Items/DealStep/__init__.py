from anvil import *

from ._anvil_designer import DealStepTemplate
from ... import state


class DealStep(DealStepTemplate):
    """One thing the buyer asked for, in their order. item = a step of Deals._steps."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.heading(self.text, 3)
        self.num.text = "✓" if i["ready"] else str(i["n"])
        self.mark.classes["done"] = i["ready"]
        self.meta.text = "Ready to answer." if i["ready"] else "Nothing in your plan matches these words. Try other words, or answer it in their answer room." if i["none"] else ""
        self.meta.visible = bool(self.meta.text)
        self.lists_panel.items = i["lists"]
