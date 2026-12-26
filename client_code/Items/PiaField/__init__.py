from anvil import *

from ._anvil_designer import PiaFieldTemplate
from ... import state


class PiaField(PiaFieldTemplate):
    """One question of an assessment. item = Pia._field. Saves by itself when you leave the box: raises x-save(field, value, old) and the page calls
    saved() or problem()."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self._kind, self._busy = i["kind"], False
        self.optional.visible, self.help.visible = not i["must"], bool(i["help"])
        self.short.visible, self.long.visible = self._kind == "text", self._kind == "long"
        self.group.visible, self.note.visible = self._kind in ("one", "many", "duty"), self._kind == "duty"
        self.opts.add_event_handler("x-pick", self._picked)
        state.set_attr(self.group, "aria-label", i["label"])
        state.live(self.said)
        for box in (self.short, self.long):
            state.set_control_attr(box, "aria-label", i["label"])
            state.set_control_attr(box, "data-key", "f-" + i["key"])
            box.enabled = i["can_edit"]
        state.set_control_attr(self.note, "aria-label", "How: " + i["label"])
        self.note.placeholder, self.note.enabled = "How, or what is missing", i["can_edit"]
        self._draw()

    def _draw(self):
        v = self.item["value"]
        if self._kind == "text":
            self.short.text = v
        elif self._kind == "long":
            self.long.text = v
        else:
            on = v if self._kind == "many" else [v["v"]] if self._kind == "duty" else [v]
            self.opts.items = [{"value": o[0], "label": o[1], "on": o[0] in on, "group": self.item["key"], "many": self._kind == "many", "can_edit": self.item["can_edit"]} for o in self.item["options"]]
            if self._kind == "duty":
                self.note.text = v["note"]

    def _now(self):
        if self._kind == "text":
            return (self.short.text or "").strip()
        if self._kind == "long":
            return (self.long.text or "").strip()
        if self._kind == "duty":
            return {"v": self.item["value"]["v"], "note": (self.note.text or "").strip()}
        return self.item["value"]

    def _send(self, value):
        old = self.item["value"]
        if value != old and self.item["can_edit"]:
            self.parent.raise_event("x-save", field=self, value=value, old=old)

    def _picked(self, value, **event_args):
        v = self.item["value"]
        if self._kind == "many":
            new = [x for x in v if x != value] if value in v else v + [value]
        elif self._kind == "duty":
            new = {"v": value, "note": (self.note.text or "").strip()}
        else:
            new = value
        self._send(new)

    def saved(self, value):
        keep = state.focus_key()
        self.item["value"] = value
        if self._kind in ("one", "many", "duty"):
            self._draw()
            state.refocus(self.opts, keep)
        self.said.text, self.said.role = "Saved", ["pi-said"]

    def problem(self, r):
        self.said.text, self.said.role = r["error"], ["pi-said", "pi-bad"]
        if r.get("conflict"):
            mine = self._now()
            self.item["value"] = r["value"]
            self._draw()
            if self._kind in ("text", "long") and mine:
                self.said.text = r["error"] + " You had written: " + mine

    @handle("short", "lost_focus")
    def short_lost_focus(self, **event_args):
        self._send(self._now())

    @handle("long", "lost_focus")
    def long_lost_focus(self, **event_args):
        self._send(self._now())

    @handle("note", "lost_focus")
    def note_lost_focus(self, **event_args):
        self._send(self._now())

    @handle("", "hide")
    def form_hide(self, **event_args):
        self._send(self._now())   # left with the back button while still typing
