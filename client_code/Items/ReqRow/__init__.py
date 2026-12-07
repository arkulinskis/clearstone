from anvil import *

from ._anvil_designer import ReqRowTemplate
from ... import state

STATUS = {"met": ("Met", "cs-ok"), "na": ("Not applicable", "cs-na"), "open": ("Open", "cs-open")}


class ReqRow(ReqRowTemplate):
    """#framework: one requirement. Open it to see the plan checklists behind it (the evidence) and, with the
    approve right, mark it met, not applicable (with a reason) or reopen it. The tick is independent of the
    checklists. item = Frameworks._req_dict + {"open": bool}. Raises x-reload on its RepeatingPanel after a change."""

    def __init__(self, **properties):
        super().__init__(**properties)
        q = self.item
        text, role = STATUS.get(q["status"], STATUS["open"])
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        if q["status"] != "open" and q.get("by"):
            self.who.text = "%s by %s, %s" % (text, q["by"], state.short_date(q["at"])) if q.get("at") else "%s by %s" % (text, q["by"])
        else:
            self.who.text = ""
        self.who.visible = bool(self.who.text)
        self.meter.value = q.get("evidence") or 0
        self.meter.tone = "good" if (q.get("evidence") or 0) >= 100 else "brand"
        self.ev.text = "Plan evidence %s" % state.pct(q.get("evidence"))
        self.lists_panel.items = q.get("lists") or []
        self.note.text = q.get("note") or ""
        self.note.visible = bool(q.get("note"))
        can = bool(q.get("can_approve"))
        self.actions.visible = can
        self.no_right.visible = not can
        self.met_button.visible = q["status"] != "met"
        self.na_button.visible = q["status"] == "open"
        self.open_button.visible = q["status"] != "open"
        self._show(bool(q.get("open")))

    def _show(self, is_open):
        self.item["open"] = is_open
        self.body.visible = is_open
        self.row.classes["qu-open"] = is_open
        state.set_attr(self.toggle, "aria-expanded", "true" if is_open else "false")
        state.set_attr(self.toggle, "aria-label", ("Hide details of " if is_open else "Show details of ") + self.item["code"])

    def top_click(self, event):
        self._show(not self.item.get("open"))

    def _do(self, action, note=""):
        if state.call("set_requirement", self.item["code"], action, note) is not None:
            state.toast({"met": "Marked met", "na": "Marked not applicable", "open": "Reopened"}[action], "ok")
            self.parent.raise_event("x-reload", code=self.item["code"])

    @handle("met_button", "click")
    def met_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        note = alert(ReasonDialog(title="Mark %s met?" % self.item["code"], caption="Evidence or note (optional)",
                                  intro="Your name and the time go on record. The checklists behind it stay as they are.",
                                  placeholder="Policy v2 approved 2026-11-30, link in the evidence folder.",
                                  button="Mark met", required=False), buttons=[], role="app-dialog")
        if note is not None:
            self._do("met", note)

    @handle("na_button", "click")
    def na_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        why = alert(ReasonDialog(title="%s doesn't apply?" % self.item["code"], caption="Why",
                                 intro="Auditors and buyers read this reason in the report.", button="Not applicable"),
                    buttons=[], role="app-dialog")
        if why:
            self._do("na", why)

    @handle("open_button", "click")
    def open_button_click(self, **event_args):
        self._do("open")
