from anvil import *

from ._anvil_designer import RoomWaitingTemplate


class RoomWaiting(RoomWaitingTemplate):
    """A question without an approved answer yet, as the client sees it. item = {question, asked_here}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.asked.visible = self.item["asked_here"]
