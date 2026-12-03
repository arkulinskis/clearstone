from anvil import *

from ._anvil_designer import ListLinkTemplate
from ... import router, state


def list_status(i):
    """(chip text, chip role) for a checklist summary."""
    if not i.get("in_scope", True):
        return "Not applicable", "cs-na"
    if i.get("signed_off"):
        return "Signed off", "cs-ok"
    if i.get("complete"):
        return "Complete", "cs-ok"
    if (i.get("pct") or 0) > 0:
        return "In progress", "cs-part"
    return "Not started", "cs-open"


class ListLink(ListLinkTemplate):
    """One checklist as a link with its meter (client page, client cards, buyer questions).
    item: a checklist summary; item["client_id"] (optional) links to that client's copy."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i: dict = self.item
        state.set_attr(self.link, "href", router.href("list", i["code"], i.get("client_id") or ""))
        text, role = list_status(i)
        self.chip.text = text
        self.chip.role = ["cs-chip", role]
        self.pct.text = state.pct(i.get("pct"))
        self.meter.tone = "good" if i.get("complete") else ("stone" if not i.get("in_scope", True) else "brand")
        self.meter.label = i.get("title") or "Checklist"
