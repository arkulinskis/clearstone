from anvil import *

from ._anvil_designer import AuditRowTemplate
from ... import state


class AuditRow(AuditRowTemplate):
    """#audit: one entry of the audit log (times shown in UTC, as stored)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        a: dict = self.item
        self.seq.text = "#%d" % a["seq"]
        w = a.get("when") or ""
        self.when.text = "%s %s, %s UTC" % (state.short_date(w), w[:4], w[11:16]) if w else ""
        self.target.visible = bool(a.get("target"))
        self.detail.visible = bool(a.get("detail"))
