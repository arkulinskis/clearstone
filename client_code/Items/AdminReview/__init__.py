from anvil import *

from ._anvil_designer import AdminReviewTemplate
from ... import state


class AdminReview(AdminReviewTemplate):
    """An outside review on record. item = Reviews._dict. Raises x-changed."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        self.text.text = "%s %s" % (i["code"], i["title"])
        self.meta.text = "%s, %s, %s %s%s" % (i["reviewer"], i["qualification"], state.short_date(i["reviewed"]), i["reviewed"][:4], ". " + i["note"] if i["note"] else "")
        self.chip.text, self.chip.role = ("Current", ["cs-chip", "cs-ok"]) if i["current"] else ("Lapsed, the words changed", ["cs-chip", "cs-part"])

    @handle("drop", "click")
    def drop_click(self, **event_args):
        if confirm("The checklist goes back to its earlier review, or to \"not yet reviewed\".", title="Remove this review?", buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("admin_delete_review", self.item["id"]):
                self.parent.raise_event("x-changed")
