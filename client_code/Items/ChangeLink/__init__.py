from anvil import *

from ._anvil_designer import ChangeLinkTemplate
from ... import router, state


class ChangeLink(ChangeLinkTemplate):
    """A plan item a rule change touches. item = {code, title, list_code}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.text.text = "%s %s" % (self.item["code"], self.item["title"])
        state.set_attr(self.link, "href", router.href("list", self.item["list_code"]))
