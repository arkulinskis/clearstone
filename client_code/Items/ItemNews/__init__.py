from anvil import *

from ._anvil_designer import ItemNewsTemplate
from ... import state


class ItemNews(ItemNewsTemplate):
    """A rule change nobody looked at yet, on the item it touches. item = {title, changed}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.text.text = "%s (%s)." % (self.item["title"], state.month_year(self.item["changed"]))
