from anvil import *

from ._anvil_designer import IntakeOptionTemplate


class IntakeOption(IntakeOptionTemplate):
    """One answer in the compliance profile intake. item = {key, label, on, kind, group}: a CheckBox for "multi"
    questions, a RadioButton (shared group_name) for "one" questions. Raises x-changed(key, on) on its RepeatingPanel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        multi = it.get("kind") == "multi"
        self.box.visible = multi
        self.radio.visible = not multi
        if multi:
            self.box.text = it["label"]
            self.box.checked = bool(it.get("on"))
        else:
            self.radio.text = it["label"]
            self.radio.group_name = it.get("group") or "q"
            self.radio.value = it["key"]
            self.radio.selected = bool(it.get("on"))

    @handle("box", "change")
    def box_change(self, **event_args):
        self.parent.raise_event("x-changed", key=self.item["key"], on=bool(self.box.checked))

    @handle("radio", "clicked")
    def radio_clicked(self, **event_args):
        self.parent.raise_event("x-changed", key=self.item["key"], on=True)
