from anvil import *

from ._anvil_designer import MeterTemplate
from ... import state

TONES = ("brand", "good", "warn", "stone")


class Meter(MeterTemplate):
    """A thin progress bar (custom component). Properties: value (0-100), tone, label."""

    def __init__(self, **properties):
        self._value, self._tone, self._label, self._ready = 0, "brand", "Progress", False
        super().__init__(**properties)
        self._ready = True
        self._draw()

    def _draw(self):
        if not self._ready:
            return
        v = max(0, min(100, int(self._value or 0)))
        self.fill.style["transform"] = "scaleX(%s)" % (v / 100.0)
        for t in TONES:
            self.track.classes["t-" + t] = t == self._tone
        state.set_attr(self.track, "aria-valuenow", v)
        state.set_attr(self.track, "aria-label", "%s: %d%%" % (self._label, v))

    @property
    def value(self):
        return self._value

    @value.setter
    def value(self, v):
        self._value = v or 0
        self._draw()

    @property
    def tone(self):
        return self._tone

    @tone.setter
    def tone(self, v):
        self._tone = v if v in TONES else "brand"
        self._draw()

    @property
    def label(self):
        return self._label

    @label.setter
    def label(self, v):
        self._label = v or "Progress"
        self._draw()
