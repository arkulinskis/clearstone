from anvil import *

from ._anvil_designer import ActivityRowTemplate
from ... import state


class ActivityRow(ActivityRowTemplate):
    """One audit entry (home "recent activity"). item = {seq, when, who, action, target, detail}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self.when.text = state.ago(it["when"])
        self.line.text = "%s: %s%s" % (it["who"], it["action"], (" " + it["target"]) if it["target"] else "")
