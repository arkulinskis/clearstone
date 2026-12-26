from anvil import *

from ._anvil_designer import TrustShownTemplate
from ... import state


class TrustShown(TrustShownTemplate):
    """One line a visitor reads. item = {kind, status, title, detail, proof, until, link, id}. Raises x-ask(row)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.heading(self.title, 3)
        self.detail.visible = bool(i["detail"])
        self.meta.visible = i["kind"] == "certificate"
        if i["kind"] == "certificate":
            self.meta.text = "%s, valid until %s %s" % (i["proof"], state.short_date(i["until"]), i["until"][:4])
        self.proof.visible, self.proof.url = bool(i.get("link")), i.get("link") or ""
        self.ask.visible = i["kind"] == "document"
        state.set_control_attr(self.ask, "aria-label", "Ask for " + i["title"])

    @handle("ask", "click")
    def ask_click(self, **event_args):
        self.parent.raise_event("x-ask", row=self.item)
