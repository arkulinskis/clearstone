from anvil import *

from ._anvil_designer import FilterButtonTemplate
from ... import state


class FilterButton(FilterButtonTemplate):
    """One toggle in a row of filters. item: {key, label, on}. Click raises x-filter(key=...) on the panel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        on = bool(self.item.get("on"))
        self.button.role = ["cs-filt", "cs-on"] if on else ["cs-filt"]
        state.set_control_attr(self.button, "aria-pressed", "true" if on else "false")
        state.set_control_attr(self.button, "data-key", self.item["key"])

    @handle("button", "click")
    def button_click(self, **event_args):
        self.parent.raise_event("x-filter", key=self.item["key"])
