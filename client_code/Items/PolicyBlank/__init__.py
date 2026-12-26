from anvil import *

from ._anvil_designer import PolicyBlankTemplate
from ... import state


class PolicyBlank(PolicyBlankTemplate):
    """One blank of the policies. item = a field of Policies.get_policy. Saves when you leave it: raises x-save(field, value, old)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.box.text, self.box.enabled = i["value"], i["can_edit"]
        state.set_control_attr(self.box, "aria-label", i["label"])
        state.set_control_attr(self.box, "data-key", "b-" + i["key"])
        state.live(self.said)
        self.use.visible = bool(i["from_answer"]) and i["can_edit"]
        self.use.text = "Use our approved answer to " + i["answer_code"]
        self.other.text, self.other.visible = "In the other language: " + i["other"], bool(i["other"])

    def _send(self):
        value, old = (self.box.text or "").strip(), self.item["value"].strip()
        if value != old and self.item["can_edit"]:
            self.parent.raise_event("x-save", field=self, value=value, old=old)

    def saved(self, value):
        self.item["value"] = value
        self.said.text, self.said.role = "Saved", ["pi-said"]
        self.use.visible = self.use.visible and not value

    def problem(self, r):
        mine = (self.box.text or "").strip()
        self.said.text, self.said.role = r["error"], ["pi-said", "pi-bad"]
        if r.get("conflict"):
            self.item["value"] = self.box.text = r["value"]
            self.said.text = r["error"] + " You had written: " + mine

    @handle("box", "lost_focus")
    def box_lost_focus(self, **event_args):
        self._send()

    @handle("use", "click")
    def use_click(self, **event_args):
        self.box.text = self.item["from_answer"]
        self._send()

    @handle("", "hide")
    def form_hide(self, **event_args):
        self._send()
