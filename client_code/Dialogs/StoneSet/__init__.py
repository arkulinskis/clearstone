from anvil import *

from ._anvil_designer import StoneSetTemplate


class StoneSet(StoneSetTemplate):
    """Shown after a real sign-off: the arch as it was, then the new stone is laid. Closes with "home" or None."""

    def __init__(self, code, title, stones, **properties):
        super().__init__(**properties)
        self._code = code
        signed = len([s for s in stones if s["signed"]])
        left = len(stones) - signed
        self.heading.text = "%s is signed off" % title
        self.line.text = "%d of %d checklists set." % (signed, len(stones)) + (
            " The arch stands on its own now." if not left else " %d to go." % left)
        self.arch.show_stones([dict(s, signed=False, pct=s["pct"] or 1) if s["code"] == code else dict(s) for s in stones], False)
        self.timer.interval = 1.2

    @handle("timer", "tick")
    def timer_tick(self, **event_args):
        self.timer.interval = 0
        self.arch.sign_code(self._code)

    @handle("stay_button", "click")
    def stay_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("home_button", "click")
    def home_button_click(self, **event_args):
        self.raise_event("x-close-alert", value="home")
