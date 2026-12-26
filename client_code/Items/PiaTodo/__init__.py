from anvil import *

from ._anvil_designer import PiaTodoTemplate
from ... import state


class PiaTodo(PiaTodoTemplate):
    """A part with answers missing, on the last step. item = {key, title, missing}. Raises x-step(key)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.link.text = "%s: %s left" % (self.item["title"], state.plural(self.item["missing"], "answer"))

    @handle("link", "click")
    def link_click(self, **event_args):
        self.parent.raise_event("x-step", key=self.item["key"])
