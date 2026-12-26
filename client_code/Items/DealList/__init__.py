from anvil import *

from ._anvil_designer import DealListTemplate
from ... import router, state


class DealList(DealListTemplate):
    """A checklist behind something the buyer asked for, with its smallest open items. item = a list of Deals._steps."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.title.text = "%s %s" % (i["code"], i["title"])
        state.set_attr(self.link, "href", router.href("list", i["code"]))
        n = i["n_open"]
        self.meta.text = "signed off" if i["signed"] else "complete" if i["complete"] else "%d of %d done" % (i["done"], i["applicable"]) + (", listed above already" if i["again"] else "")
        self.open_panel.items = [] if i["again"] or not n else i["open"]
