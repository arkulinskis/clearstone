from anvil import *

from ._anvil_designer import FilterChipTemplate
from ... import state


class FilterChip(FilterChipTemplate):
    """A filter toggle. item = {name, on}. Raises x-filter(name) on its RepeatingPanel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.chip.text = self.item["name"]
        self.chip.role = ["cs-filt"] + (["cs-on"] if self.item["on"] else [])
        state.set_control_attr(self.chip, "aria-pressed", "true" if self.item["on"] else "false")
        state.set_control_attr(self.chip, "data-key", "f-" + self.item["name"])

    @handle("chip", "click")
    def chip_click(self, **event_args):
        self.parent.raise_event("x-filter", name=self.item["name"])
