from anvil import *

from ._anvil_designer import ChangesTemplate
from ... import state


class Changes(ChangesTemplate):
    """#changes: dated, sourced rule changes and the items they touch."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        for p in (self.rows_panel, self.other_panel):
            p.add_event_handler("x-changed", self._load)
        self._load()

    def _load(self, **event_args):
        d = state.call("get_changes")
        if not d:
            return
        state.set_ws(d["ws"])
        mine = sorted([r for r in d["rows"] if r["touches"]], key=lambda r: r["looked"])
        self.rows_panel.items, self.none.visible = mine, not mine
        other = [r for r in d["rows"] if not r["touches"]]
        self.other_panel.items, self.other_box.visible = other, bool(other)
