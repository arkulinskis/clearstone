from anvil import *

from ._anvil_designer import LineRowTemplate
from ... import state


class LineRow(LineRowTemplate):
    """One line that opens something. item = {href, title, detail, chip, tone}; tone: ok | part | open | na."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        state.set_attr(self.link, "href", i["href"])
        self.chip.role = ["cs-chip", "cs-" + (i.get("tone") or "open")]
        self.chip.visible, self.detail.visible = bool(i.get("chip")), bool(i.get("detail"))
