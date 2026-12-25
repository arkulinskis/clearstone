from anvil import *

from ._anvil_designer import FocusRowTemplate
from ... import router, state


class FocusRow(FocusRowTemplate):
    """One of the items that help most (overview). item = {code, title, list_code, questions, effort}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        f = self.item
        state.set_attr(self.link, "href", router.href("list", f["list_code"]))
        self.n.text = str(f["questions"])
        self.meta.text = "%s · %s job" % (f["code"], f["effort"])
