from anvil import *

from ._anvil_designer import ReasonDialogTemplate
from ... import state


class ReasonDialog(ReasonDialogTemplate):
    """A short text for an action: a sign-off note, why something doesn't apply, why a sign-off is reopened.
    Closes with the text (str) or None when cancelled. required=True needs at least 3 characters."""

    def __init__(self, title="", caption="", button="Save", intro="", required=True, placeholder="", **properties):
        super().__init__(**properties)
        self._required = required
        self.title.text = title
        state.heading(self.title, 2)
        self.caption.text = caption
        self.intro.text = intro
        self.intro.visible = bool(intro)
        self.text_box.placeholder = placeholder
        state.set_control_attr(self.text_box, "aria-label", caption or title)
        self.ok_button.text = button

    @handle("", "show")
    def form_show(self, **event_args):
        self.text_box.focus()

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("ok_button", "click")
    def ok_button_click(self, **event_args):
        text = (self.text_box.text or "").strip()
        if self._required and len(text) < 3:
            self.message.text, self.message.visible = "Write a few words (at least 3 characters).", True
            return
        self.raise_event("x-close-alert", value=text)
