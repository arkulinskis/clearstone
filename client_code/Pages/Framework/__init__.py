from anvil import *

from ._anvil_designer import FrameworkTemplate
from ... import router, state

TONE = {"law": "cs-part", "buyer": "cs-ok", "rec": "cs-open", "later": "cs-na"}


class Framework(FrameworkTemplate):
    """#framework/<key>: one framework: why it applies (from the profile), what it is, who asks, the proof a buyer
    gets, typical effort, and its requirements to tick (ReqRow). Owners and admins add it to or remove it from the plan."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self._key = args[0] if args else ""
        self.req_panel.add_event_handler("x-reload", self._reload)
        self._load()

    def _load(self, keep_open=None):
        import anvil.server
        d = anvil.server.call("get_framework", self._key)
        if not d or d.get("ok") is False:
            self.title.text = "Framework not found"
            self.missing.text = (d or {}).get("error") or "That framework doesn't exist."
            self.missing.visible = True
            for c in (self.why_box, self.toggle_button, self.chip):
                c.visible = False
            return
        state.set_ws(d["ws"])
        f = d["framework"]
        self._f = f
        self.crumb.text = f["short"]
        self.title.text = f["name"]
        self.sub.text = f["kind"]
        self.chip.text = f["tier_label"]
        self.chip.role = ["cs-chip", TONE.get(f["tier"], "cs-open")]
        self.why.text = " ".join(f["reasons"]) or "Not suggested by your profile."
        for k in ("what", "asks", "proof", "time"):
            getattr(self, k).text = f[k]
        self.body.text = "Issued by: " + f["body"]
        r = f["roll"]
        self.s_met.text = "%d/%d" % (r["met"], r["applicable"])
        self.s_pct.text = state.pct(r["pct"])
        self.s_ev.text = state.pct(r["evidence"])
        self.toggle_button.visible = bool(d.get("can_manage"))
        self.toggle_button.text = "Remove from plan" if f["selected"] else "Add to plan"
        self.toggle_button.role = ["btn", "btn-ghost"] if f["selected"] else ["btn", "btn-primary", "ic-plus"]
        reqs = []
        for q in f["reqs"]:
            q = dict(q)
            q["open"] = q["code"] == keep_open
            reqs.append(q)
        self.req_panel.items = reqs

    def _reload(self, code=None, **event_args):
        self._load(keep_open=code)

    @handle("toggle_button", "click")
    def toggle_button_click(self, **event_args):
        on = not self._f["selected"]
        r = state.call("set_framework", self._key, on)
        if r:
            ch = r["changed"]
            state.toast("%s %s the plan. %d checklists switched on, %d off." % (
                self._f["short"], "added to" if on else "removed from", len(ch["on"]), len(ch["off"])), "ok")
            self._load()
