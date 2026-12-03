from anvil import *

from ._anvil_designer import InitialsTemplate
from ... import state


class Initials(InitialsTemplate):
    """A round avatar with someone's initials (example custom component)."""

    def __init__(self, **properties):
        self._name, self._ready = "", False
        super().__init__(**properties)
        self._ready = True
        self._draw()

    def _draw(self):
        if self._ready:
            self.letters.text = state.initials(self._name)

    @property
    def name(self):
        return self._name

    @name.setter
    def name(self, value):
        self._name = value or ""
        self._draw()
