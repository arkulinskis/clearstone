from anvil import *

from ._anvil_designer import ChecklistRowTemplate
from ... import router, state


class ChecklistRow(ChecklistRowTemplate):
    """One checklist in a list (plan, home "next up"). item = a summary dict from Plan.summarize, plus an optional
    client_id. The whole row is a link to the checklist page."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        state.set_attr(self.link, "href", router.href("list", it["code"], it.get("client_id") or ""))
        parts = ["%d of %d ticked" % (it["done"], it["applicable"])]
        if it["verified"]:
            parts.append("%d verified" % it["verified"])
        if it["na"]:
            parts.append("%d not applicable" % it["na"])
        self.meta.text = " · ".join(parts)
        self.meter.value = it["pct"]
        self.pct.text = state.pct(it["pct"])
        roles = ["cs-chip"]
        if not it["in_scope"]:
            self.chip.text, tone = "Not applicable", "cs-na"
            self.meta.text = it["na_reason"] or "Out of scope"
            self.meter.tone = "stone"
        elif it["signed_off"]:
            self.chip.text, tone = "Signed off", "cs-ok"
            self.meter.tone = "good"
        elif it["complete"]:
            self.chip.text, tone = "All ticked", "cs-ok"
            self.meter.tone = "good"
        elif it["done"]:
            self.chip.text, tone = "In progress", "cs-part"
        else:
            self.chip.text, tone = "Not started", "cs-open"
        self.chip.role = roles + [tone]
        self.link.classes["out"] = not it["in_scope"]
