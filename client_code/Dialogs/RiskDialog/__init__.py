import anvil.server
from anvil import *

from ._anvil_designer import RiskDialogTemplate
from ... import state

LEVELS = [(2, "low", "Very low"), (4, "medium", "Moderate"), (8, "high", "High"), (12, "very", "Very high"), (16, "stop", "Not acceptable")]


class RiskDialog(RiskDialogTemplate):
    """One risk of an assessment, scored before and after a measure. Closes with True after a save."""

    def __init__(self, assessment_id, d, row=None, **properties):
        super().__init__(**properties)
        self._id, self._row = assessment_id, row or {}
        r = self._row
        self.heading.text = "Change the risk" if r else "Add a risk"
        state.heading(self.heading, 2)
        self.what_box.text, self.effect_box.text = r.get("what", ""), r.get("effect", "")
        self.measure_box.text, self.keeper_box.text = r.get("measure", ""), r.get("keeper", "")
        self.phase_box.items = [(x[0], x[1]) for x in d["phases"]]
        self.phase_box.selected_value = r.get("phase") or d["phases"][0][1]
        for box, key, scale in ((self.sev, "sev", "severity"), (self.lik, "lik", "likely"), (self.sev2, "sev2", "severity"), (self.lik2, "lik2", "likely")):
            box.items = [("Choose", 0)] + [(x[0], x[1]) for x in d[scale]]
            box.selected_value = r.get(key) or 0
            box.add_event_handler("change", self._levels)
        self._levels()

    def _levels(self, **event_args):
        for el, a, b in ((self.now_level, self.sev, self.lik), (self.then_level, self.sev2, self.lik2)):
            n = int(a.selected_value or 0) * int(b.selected_value or 0)
            hit = next((x for x in LEVELS if n <= x[0]), LEVELS[-1]) if n else None
            el.text = "Level: %s (%d)" % (hit[2], n) if hit else "Level: choose both"
            el.role = ["pi-lv", "pi-lv-" + (hit[1] if hit else "none")]

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        vals = {"what": self.what_box.text or "", "effect": self.effect_box.text or "", "measure": self.measure_box.text or "", "keeper": self.keeper_box.text or "",
                "phase": self.phase_box.selected_value, "sev": self.sev.selected_value, "lik": self.lik.selected_value, "sev2": self.sev2.selected_value, "lik2": self.lik2.selected_value}
        r = anvil.server.call("pia_row", self._id, "risks", self._row.get("id", ""), vals, self._row.get("n", 0))
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=True)
