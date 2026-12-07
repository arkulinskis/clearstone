from anvil import *

from ._anvil_designer import ScopeTemplate
from ... import router, state


class Scope(ScopeTemplate):
    """#scope: the compliance profile. Eight questions about the business (customers, users, what the product does,
    data, AI, regions, GxP records, stage) -> suggested frameworks by tier with the reasons -> "Apply to my plan"
    saves the profile and the ticked frameworks and switches plan checklists in or out of scope.
    Answers preview live (preview_scope); nothing is saved until Apply."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.q_panel.add_event_handler("x-changed", self._changed)
        self.sug_panel.add_event_handler("x-picked", self._picked)
        state.live(self.plan_line)
        d = state.call("get_scope")
        if not d:
            return
        state.set_ws(d["ws"])
        self._can = bool(d["ws"].get("can_manage"))
        self.sub.text = ("Tell Clearstone about %s. The answers decide which laws, standards and buyer frameworks apply, "
                         "and which checklists your plan needs." % d["ws"]["name"])
        self._p = {}
        for q in d["intake"]:
            on = [o["key"] for o in q["options"] if o["on"]]
            self._p[q["key"]] = on if q["kind"] == "multi" else (on[0] if on else q["options"][0]["key"])
        self.q_panel.items = d["intake"]
        self.apply_button.visible = self._can
        self.no_manage.visible = not self._can
        self._draw(d, saved=d["answered"])

    def _profile(self):
        return dict(self._p)

    def _draw(self, d, saved=False):
        self._sel = list(d.get("selected") or [])
        seen = set()
        rows = []
        for s in d["suggestions"]:
            s = dict(s)
            s["on"] = s["key"] in self._sel
            s["first"] = s["tier"] not in seen
            seen.add(s["tier"])
            rows.append(s)
        self._rows = rows
        self.sug_panel.items = rows
        self.flag_panel.items = d.get("flags") or []
        n_law = len([r for r in rows if r["tier"] == "law"])
        n_buy = len([r for r in rows if r["tier"] == "buyer"])
        self.result_sub.text = ("%d required by law and %d your buyers will ask for. Untick a framework to leave it out "
                                "of the plan; tick a later one to start early." % (n_law, n_buy))
        self._preview(d.get("preview"), saved)

    def _preview(self, pv, saved):
        if not pv:
            return
        self.plan_line.text = ("Your plan: %d of %d checklists in scope." if saved else
                               "Applying this puts %d of %d checklists in scope.") % (pv["in_scope"], pv["total"])
        out = pv.get("out") or []
        self.plan_out.text = ("Not applicable: " + ", ".join(o["code"] for o in out) + ".") if out else "Every checklist applies."

    def _changed(self, key, value, **event_args):
        self._p[key] = value
        self._seq = getattr(self, "_seq", 0) + 1
        seq = self._seq
        d = state.call_quiet("preview_scope", self._profile())
        if d and seq == self._seq:  # quick clicks: only the newest answer set draws
            self._draw(d)

    def _picked(self, **event_args):
        self._sel = [r["key"] for r in self._rows if r.get("on")]
        self.plan_line.text = "%d frameworks ticked. Apply to update the plan." % len(self._sel)

    @handle("apply_button", "click")
    def apply_button_click(self, **event_args):
        p = self._profile()
        problem = "" if p.get("regions") else "Tick at least one region, so the plan knows which laws apply."
        self.error.text, self.error.visible = problem, bool(problem)
        if problem:
            return
        sel = [r["key"] for r in self._rows if r.get("on")]
        self.apply_button.enabled = False
        try:
            r = state.call("apply_scope", p, sel)
        finally:
            self.apply_button.enabled = True
        if r:
            state.set_ws(r["ws"])
            ch = r["changed"]
            state.toast("Profile saved: %d frameworks. %d checklists switched on, %d switched off." %
                        (len(sel), len(ch["on"]), len(ch["off"])), "ok")
            router.go("frameworks")
