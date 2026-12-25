from anvil import *

from ._anvil_designer import EvidenceUseTemplate
from ... import router, state


class EvidenceUse(EvidenceUseTemplate):
    """An item a piece of evidence is on. item = {id, code, list_code, client_id, client, title, can_edit}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        u = self.item
        state.set_attr(self.link, "href", router.href("list", u["list_code"], u["client_id"]))
        self.where.text = u["client"] or "Global plan"
        self.off_button.visible = u["can_edit"]
        state.set_control_attr(self.off_button, "aria-label", "Take this evidence off " + u["code"])

    @handle("off_button", "click")
    def off_button_click(self, **event_args):
        self.parent.raise_event("x-off", use_id=self.item["id"])
