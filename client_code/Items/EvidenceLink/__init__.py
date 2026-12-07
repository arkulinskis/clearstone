from anvil import *

from ._anvil_designer import EvidenceLinkTemplate
from ... import router, state


class EvidenceLink(EvidenceLinkTemplate):
    """A plan checklist behind a framework requirement. item = {code, title, pct, in_scope, per_client}.
    Per-client checklists show the average over active clients and link to the clients page."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.set_attr(self.link, "href", router.href("clients") if i.get("per_client") else router.href("list", i["code"]))
        pct = i.get("pct") or 0
        if not i.get("in_scope", True):
            text, role = "Not applicable", "cs-na"
        elif i.get("per_client"):
            text, role = "Per client", "cs-open"
        elif pct >= 100:
            text, role = "Complete", "cs-ok"
        elif pct > 0:
            text, role = "In progress", "cs-part"
        else:
            text, role = "Not started", "cs-open"
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        self.pct.text = state.pct(pct)
        self.meter.tone = "good" if pct >= 100 else ("stone" if not i.get("in_scope", True) else "brand")
        self.meter.label = i.get("title") or "Checklist"
