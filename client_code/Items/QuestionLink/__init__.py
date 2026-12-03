from anvil import *

from ._anvil_designer import QuestionLinkTemplate


class QuestionLink(QuestionLinkTemplate):
    """A buyer question linking to the question map. item = {code, question}."""

    def __init__(self, **properties):
        super().__init__(**properties)
