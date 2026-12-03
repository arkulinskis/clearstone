from anvil import *

from ._anvil_designer import ReportSignoffTemplate
from ... import state


class ReportSignoff(ReportSignoffTemplate):
    """#report: one line of the sign-off register (checklist, client, who signed, when, their note)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        s: dict = self.item
        self.client.text = "For " + s["client"] if s.get("client") else "Global plan"
        at = s.get("at")
        self.at.text = "%s %s" % (state.short_date(at), at[:4]) if at else ""
        self.note.text = s.get("note") or "No note"
        self.note.role = ["rp-note"] if s.get("note") else ["rp-note", "fine-print"]
