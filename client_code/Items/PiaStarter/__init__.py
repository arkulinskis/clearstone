from anvil import *

from ._anvil_designer import PiaStarterTemplate
from ... import state


class PiaStarter(PiaStarterTemplate):
    """A common risk to start from. item = {key, text, effect}. Raises x-add(key)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.set_control_attr(self.add, "aria-label", "Add this risk: " + self.item["text"])

    @handle("add", "click")
    def add_click(self, **event_args):
        self.parent.raise_event("x-add", key=self.item["key"])
