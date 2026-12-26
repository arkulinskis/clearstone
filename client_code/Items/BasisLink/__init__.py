from anvil import *

from ._anvil_designer import BasisLinkTemplate
from ... import router, state


class BasisLink(BasisLinkTemplate):
    """A plan item a draft was written from. item = {code, title, list_code, verified, reopened}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.text.text = i["code"] + (" (reopened since)" if i["reopened"] else " (verified)" if i["verified"] else " (ticked)")
        state.set_attr(self.link, "href", router.href("list", i["list_code"]))
        state.set_attr(self.link, "title", i["title"])
        self.link.classes["bad"] = i["reopened"]
