from anvil import *

from ._anvil_designer import MiniListTemplate
from ... import router, state


class MiniList(MiniListTemplate):
    """A compact checklist link with its percent. item = {code, title, pct}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        state.set_attr(self.link, "href", router.href("list", self.item["code"]))
        self.pct.text = state.pct(self.item["pct"])
