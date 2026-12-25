from anvil import *

from ._anvil_designer import HomeTemplate
from ... import router, state


class Home(HomeTemplate):
    """#home, the workspace overview: readiness, the compliance profile (frameworks in scope, warnings), the two big buyer questions, milestones, what helps most, what went stale, clients,
    the readiness arch (Components/Arch),
    my items, recent activity. Everything in one server call."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        d = state.call("get_home")
        if not d or not d.get("ws"):
            state.set_ws(None)
            router.go("start")
            return
        ws = d["ws"]
        state.set_ws(ws)
        self.title.text = ws["name"]
        self.sub.text = (ws["product"] + " · " if ws["product"] else "") + "You are %s%s." % (
            ws["role_label"].lower(), " with the approve right" if ws["can_approve"] and ws["role"] != "owner" else "")
        self.sample_badge.visible = ws["sample"]
        o, q = d["overall"], d["questions"]
        self.s_pct.text = state.pct(o["pct"])
        self.s_lists.text = "%d/%d" % (o["complete"], o["lists"])
        self.s_q.text = "%d/%d" % (q["covered"], q["total"] - q["na"])
        self.s_ver.text = "%d/%d" % (o["verified"], o["done"]) if o["done"] else "0"
        self.cta.visible = not d.get("answered")
        self.flag_panel.items = d.get("flags") or []
        self.fw_panel.items = d.get("frameworks") or []
        self.fw_empty.visible = not d.get("frameworks")
        self.big_panel.items = d["big"]
        self.ms_panel.items = d["milestones"]
        self.focus_panel.items = d["focus"]
        self.next_empty.visible = not d["focus"]
        self.cl_panel.items = d["clients"]
        self.cl_empty.visible = not d["clients"]
        self._mine = d["mine"]
        self.work_panel.items = self._mine[:5]
        self.work_more.visible = len(self._mine) > 5
        self.work_more.text = "Show all %d" % len(self._mine)
        self.work_empty.visible = not d["mine"]
        self.act_panel.items = d["recent"]
        self.at_panel.items = d["attention"]
        self.at_box.visible, self.at_none.visible = bool(d["attention"]), not d["attention"]
        self.arch.show_stones([dict(s, href=router.href("list", s["code"])) for s in d["stones"]])

    @handle("work_more", "click")
    def work_more_click(self, **event_args):
        self.work_panel.items = self._mine
        self.work_more.visible = False
