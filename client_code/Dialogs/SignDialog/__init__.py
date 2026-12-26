import datetime

from anvil import *

from ._anvil_designer import SignDialogTemplate
from ... import state


class SignDialog(SignDialogTemplate):
    """A named approval: name, title, next review. `send(name, title, next day)` asks the server and returns its reply; the dialog stays
    open with the reason while the answer is no. Closes with True, or None on Cancel."""

    def __init__(self, title, intro, name="", send=None, **properties):
        super().__init__(**properties)
        self._send = send or (lambda name, job, day: {"ok": True})
        self.heading.text, self.intro.text, self.name_box.text = title, intro, name
        state.heading(self.heading, 2)
        day = datetime.date.today() + datetime.timedelta(days=365)
        self.next_box.date = day

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        r = self._send(self.name_box.text or "", self.job_box.text or "", self.next_box.date.isoformat() if self.next_box.date else "")
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=True)
