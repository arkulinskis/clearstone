from anvil import *

from ._anvil_designer import RoomAnswerTemplate
from ... import state


class RoomAnswer(RoomAnswerTemplate):
    """An approved answer as the client reads it. item = {head, question, answer, approved, evidence[titles]}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        a = self.item
        self.head.visible = bool(a["head"])
        state.heading(self.head, 2)
        state.heading(self.question, 3)
        self.when.text = "Approved %s %s" % (state.short_date(a["approved"]), (a["approved"] or "")[:4]) + (
            ". Backed by: " + ", ".join(a["evidence"]) if a["evidence"] else "")
