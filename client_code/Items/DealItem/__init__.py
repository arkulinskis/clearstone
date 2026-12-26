from anvil import *

from ._anvil_designer import DealItemTemplate
from ... import router, state


class DealItem(DealItemTemplate):
    """An open item behind something the buyer asked for. item = {code, title, effort, list_code, owner, due}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.set_attr(self.link, "href", router.href("list", i["list_code"]))
        self.meta.text = " · ".join([i["code"], i["effort"] + " job"] + ([i["owner"]] if i["owner"] else []) + (["due " + state.short_date(i["due"])] if i["due"] else []))
