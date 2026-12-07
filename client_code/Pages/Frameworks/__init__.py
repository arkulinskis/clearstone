from anvil import *

from ._anvil_designer import FrameworksTemplate
from ... import state


class Frameworks(FrameworksTemplate):
    """#frameworks: the frameworks in the workspace's plan (with requirements met and the plan evidence behind them)
    and the ones left out, each with the reason from the compliance profile."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        d = state.call("get_frameworks")
        if not d:
            return
        state.set_ws(d["ws"])
        fws = d["frameworks"]
        mine = [f for f in fws if f["selected"]]
        self.sub.text = "%s · chosen from the compliance profile. Each one lists its requirements and the checklists that prove them." % d["ws"]["name"]
        self.cta.visible = not d["answered"]
        self.flag_panel.items = d.get("flags") or []
        self.in_panel.items = mine
        self.in_empty.visible = not mine
        self.out_panel.items = [f for f in fws if not f["selected"]]
        met = sum(f["roll"]["met"] for f in mine)
        app = sum(f["roll"]["applicable"] for f in mine)
        ev = [f["roll"]["evidence"] for f in mine]
        self.s_n.text = str(len(mine))
        self.s_law.text = str(len([f for f in mine if f["tier"] == "law"]))
        self.s_met.text = "%d/%d" % (met, app)
        self.s_ev.text = state.pct(int(round(sum(ev) / len(ev))) if ev else 0)
