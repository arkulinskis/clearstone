from anvil import *

from ._anvil_designer import SuggestAnswerTemplate
from ... import state


class SuggestAnswer(SuggestAnswerTemplate):
    """A possible answer for a client's question. item = {key, from, question, text, score, label, ready, late, by, at}. Raises x-use(key)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        s = self.item
        self.label.text = s["label"]
        self.origin.text = "%s: %s" % (s["from"], s["question"])
        ready = s["ready"]
        self.text.visible = self.use_button.visible = ready
        self.todo.visible = not ready
        if ready:
            self.text.text = s["text"]
            self.by.text = "Approved by %s, %s%s" % (s["by"] or "someone", state.short_date(s["at"]), ". Past its review date, so read it closely" if s["late"] else "")
        self.by.visible = ready
        self.classes["ready"] = ready

    @handle("use_button", "click")
    def use_button_click(self, **event_args):
        self.parent.raise_event("x-use", key=self.item["key"])
