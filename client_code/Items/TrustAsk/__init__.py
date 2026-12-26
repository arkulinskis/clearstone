from anvil import *

from ._anvil_designer import TrustAskTemplate
from ... import state


class TrustAsk(TrustAskTemplate):
    """Someone asked for a document. item = Trust._request + can_approve, can_manage. Raises x-decide(ask) and x-changed."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.who.text = "%s, %s, asks for %s" % (i["name"], i["company"], i["document"])
        text, tone = {"open": ("Waiting", "cs-part"), "granted": ("Granted", "cs-ok"), "refused": ("Refused", "cs-na")}.get(i["status"], ("Closed", "cs-na"))
        self.chip.text, self.chip.role = text, ["cs-chip", tone]
        bits = ["asked " + state.ago(i["created"])]
        if i["decided_by"]:
            bits.append("decided by " + i["decided_by"])
        if i["status"] == "granted" and i["until"]:
            bits.append("link works until %s %s" % (state.short_date(i["until"]), i["until"][:4]))
        self.meta.text = " · ".join(bits)
        self.decide.visible, self.drop.visible = i["can_approve"] and i["status"] in ("open", "granted"), i["can_manage"]
        self.decide.text = "Decide" if i["status"] == "open" else "Change"
        state.set_control_attr(self.decide, "aria-label", "%s: request from %s" % (self.decide.text, i["name"]))
        state.set_control_attr(self.drop, "aria-label", "Delete the request from " + i["name"])

    @handle("decide", "click")
    def decide_click(self, **event_args):
        self.parent.raise_event("x-decide", ask=self.item)

    @handle("drop", "click")
    def drop_click(self, **event_args):
        if confirm("The name, the company and the reason are deleted. Their private link stops working.", title="Delete this request?", buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_trust_request", self.item["id"]):
                self.parent.raise_event("x-changed")
