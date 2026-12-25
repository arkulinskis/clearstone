from anvil import *

from ._anvil_designer import EvidenceFitTemplate
from ... import router, state


class EvidenceFit(EvidenceFitTemplate):
    """An item this evidence may prove too. item = {code, title, list_code, hint, score}. Raises x-use(code)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.set_attr(self.link, "href", router.href("list", self.item["list_code"]))
        state.set_control_attr(self.use_button, "aria-label", "Use it on " + self.item["code"])

    @handle("use_button", "click")
    def use_button_click(self, **event_args):
        self.parent.raise_event("x-use", code=self.item["code"])
