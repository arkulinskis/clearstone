import anvil.server
from anvil import *

from ._anvil_designer import DecideDialogTemplate
from ... import state


class DecideDialog(DecideDialogTemplate):
    """Answer a request for a document. Closes with True once decided."""

    def __init__(self, ask, **properties):
        super().__init__(**properties)
        self._ask = ask
        self.heading.text = ask["document"]
        state.heading(self.heading, 2)
        self.intro.text = "%s from %s wrote: %s" % (ask["name"], ask["company"], ask["why"])
        self.link_box.text, self.reply_box.text = ask["link"] or ask["proof_link"], ask["reply"]
        self.no_button.text = "End the access" if ask["status"] == "granted" else "Say no"

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    def _send(self, decision):
        r = anvil.server.call("decide_trust_request", self._ask["id"], decision, self.reply_box.text or "", self.link_box.text or "")
        if not r["ok"]:
            self._error(r["error"])
            return
        state.toast("Decided. They see it on their private page: nothing is emailed.", "ok")
        self.raise_event("x-close-alert", value=True)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        self._send("grant")

    @handle("no_button", "click")
    def no_button_click(self, **event_args):
        self._send("close" if self._ask["status"] == "granted" else "refuse")
