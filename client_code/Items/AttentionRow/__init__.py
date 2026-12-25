from anvil import *

from ._anvil_designer import AttentionRowTemplate
from ... import router, state


class AttentionRow(AttentionRowTemplate):
    """Something that went stale or is waiting (overview). item = {tone, page, arg, text, detail, action}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        a = self.item
        state.set_attr(self.link, "href", router.href(a["page"], a["arg"]))
        self.link.classes["at-" + a["tone"]] = True
