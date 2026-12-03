from anvil import *

from ._anvil_designer import PlanTemplate
from ... import state


class Plan(PlanTemplate):
    """#plan: the six milestones and their checklists, with framework filters (SOC 2, HIPAA, Law 25, QA, QC, AI...)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self._filter = "All"
        self.filter_panel.add_event_handler("x-filter", self._pick)
        d = state.call("get_plan")
        state.set_ws(d["ws"])
        self._d = d
        self.sub.text = "%s · %d checklists in scope" % (d["ws"]["name"], d["overall"]["lists"])
        o = d["overall"]
        self.s_pct.text = state.pct(o["pct"])
        self.s_lists.text = "%d/%d" % (o["complete"], o["lists"])
        self.s_signed.text = str(o["signed"])
        self.s_ver.text = "%d/%d" % (o["verified"], o["applicable"])
        self._draw()

    def _pick(self, name, **event_args):
        self._filter = name
        self._draw()
        state.refocus(self.filter_panel, "f-" + name)

    @handle("open_only", "change")
    def open_only_change(self, **event_args):
        self._draw()

    def _draw(self):
        f = self._filter
        hide = self.open_only.checked
        self.filter_panel.items = [{"name": n, "on": n == f} for n in ["All"] + list(self._d["filters"])]
        out = []
        for m in self._d["milestones"]:
            lists = [x for x in m["lists"] if (f == "All" or f in x["tags"]) and not (hide and x["complete"])]
            if lists:
                mm = dict(m)
                mm["lists"] = lists
                out.append(mm)
        self.ms_panel.items = out
        self.empty.visible = not out
