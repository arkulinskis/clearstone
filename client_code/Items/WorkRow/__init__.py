from anvil import *

from ._anvil_designer import WorkRowTemplate
from ... import router, state


class WorkRow(WorkRowTemplate):
    """An open item assigned to me (home). item = {code, list_code, title, client_id, client, due}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        state.set_attr(self.link, "href", router.href("list", it["list_code"], it["client_id"]))
        bits = [it["client"] or "Global plan"]
        if it["due"]:
            bits.append("due " + state.short_date(it["due"]))
        self.meta.text = " · ".join(bits)
