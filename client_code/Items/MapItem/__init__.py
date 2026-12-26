from anvil import *

from ._anvil_designer import MapItemTemplate
from ... import router, state


class MapItem(MapItemTemplate):
    """A plan item behind a topic. item = {code, title, list_code, status, signed}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        done = i["status"] in ("done", "verified")
        self.tick.classes["on"] = done
        self.text.text = "%s (%s%s)" % (i["title"], {"open": "open", "done": "ticked", "verified": "verified", "na": "doesn't apply"}[i["status"]], ", checklist signed off" if i["signed"] and not done else "")
        state.set_attr(self.link, "href", router.href("list", i["list_code"]))
