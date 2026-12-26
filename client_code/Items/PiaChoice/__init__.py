from anvil import *

from ._anvil_designer import PiaChoiceTemplate
from ... import state


class PiaChoice(PiaChoiceTemplate):
    """One choice of a question. item = {value, label, on, group, many, can_edit}. Raises x-pick(value)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.btn.text, self.btn.enabled = i["label"], i["can_edit"]
        self.btn.role = ["pi-opt"] + (["pi-on"] if i["on"] else []) + (["pi-many"] if i["many"] else [])
        state.set_control_attr(self.btn, "aria-pressed", "true" if i["on"] else "false")
        state.set_control_attr(self.btn, "data-key", "o-%s-%s" % (i["group"], i["value"]))

    @handle("btn", "click")
    def btn_click(self, **event_args):
        self.parent.raise_event("x-pick", value=self.item["value"])
