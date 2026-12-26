from anvil import *

from ._anvil_designer import TrustIdeaTemplate
from ... import state


class TrustIdea(TrustIdeaTemplate):
    """A checklist that could become a line on the trust page. item = {code, title, status}. Raises x-idea(idea)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.meta.text = "%s is %s in your plan" % (self.item["code"], "complete" if self.item["status"] == "done" else "well under way")
        state.set_control_attr(self.use, "aria-label", "Write a line about " + self.item["title"])

    @handle("use", "click")
    def use_click(self, **event_args):
        self.parent.raise_event("x-idea", idea=self.item)
