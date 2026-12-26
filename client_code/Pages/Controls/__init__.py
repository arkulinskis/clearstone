from anvil import *

from ._anvil_designer import ControlsTemplate
from ... import state


FILTERS = [("All", None), ("Done", "done"), ("Started", "part"), ("Not started", "open")]


class Controls(ControlsTemplate):
    """#controls: the shared-control map. It shows credit; it never ticks an item or a requirement."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self._pick = "All"
        self.filter_panel.add_event_handler("x-filter", self._filter)
        self._d = state.call("get_controls")
        if not self._d:
            return
        state.set_ws(self._d["ws"])
        done = [t for t in self._d["topics"] if t["state"] == "done"]
        self.line.text = "%d of %d jobs are done, and they count toward %s." % (len(done), len(self._d["topics"]), ", ".join("%d of %d lines for %s" % (b["done"], b["total"], b["label"]) for b in self._d["books"]))
        self.note.text = ("Our reading, not official. We wrote the topics in our own words and name the standards by clause number only. Neither ISO, the AICPA nor the CAI made or checked this map, "
                          "and an auditor may read a clause differently. It ticks nothing in your plan. Read again on %s %s." % (state.short_date(self._d["checked"]), self._d["checked"][:4]))
        self._draw()

    def _filter(self, name, **event_args):
        self._pick = name.rsplit(" (", 1)[0]
        self._draw()
        state.refocus(self.filter_panel, "f-" + name)

    def _draw(self):
        want, rows = dict(FILTERS)[self._pick], self._d["topics"]
        self.filter_panel.items = [{"name": "%s (%d)" % (n, len([t for t in rows if k is None or t["state"] == k])), "on": n == self._pick} for n, k in FILTERS]
        self.rows_panel.items = [t for t in rows if want is None or t["state"] == want]
