import datetime

import anvil.server
from anvil import *

from ._anvil_designer import EvidenceDialogTemplate
from ... import state


def _date(iso):
    return datetime.date.fromisoformat(iso[:10]) if iso else None


class EvidenceDialog(EvidenceDialogTemplate):
    """Add or change one piece of evidence. Closes with its id, or None."""

    def __init__(self, kinds, people, evidence=None, **properties):
        super().__init__(**properties)
        self.evidence = evidence
        self.kind_box.items = [(k[0], k[1]) for k in kinds or []]
        self.owner_box.items = [("Nobody yet", "")] + [(p["name"], p["id"]) for p in people or []]
        e = evidence or {}
        if evidence:
            self.heading.text, self.save_button.text = "Change or renew", "Save"
        self.title_box.text = e.get("title") or ""
        self.kind_box.selected_value = e.get("kind") or "policy"
        self.link_box.text, self.note_box.text = e.get("link") or "", e.get("note") or ""
        owner = e.get("owner_id") or ""
        self.owner_box.selected_value = owner if any(p["id"] == owner for p in people or []) else ""
        self.issued_box.date, self.expires_box.date = _date(e.get("issued")), _date(e.get("expires"))
        self.share_box.checked = bool(e.get("share"))

    def _in(self, days):
        start = datetime.date.today()
        if self.evidence or not self.issued_box.date:
            self.issued_box.date = start   # a renewal starts today
        self.expires_box.date = start + datetime.timedelta(days=days)

    @handle("three_button", "click")
    def three_button_click(self, **event_args):
        self._in(91)

    @handle("year_button", "click")
    def year_button_click(self, **event_args):
        self._in(365)

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        vals = {"title": self.title_box.text or "", "kind": self.kind_box.selected_value, "link": self.link_box.text or "",
                "note": self.note_box.text or "", "owner": self.owner_box.selected_value or "", "share": bool(self.share_box.checked),
                "issued": self.issued_box.date.isoformat() if self.issued_box.date else "",
                "expires": self.expires_box.date.isoformat() if self.expires_box.date else ""}
        self.save_button.enabled = False
        try:
            r = anvil.server.call("save_evidence", (self.evidence or {}).get("id") or "", vals)
        finally:
            self.save_button.enabled = True
        if not r.get("ok"):
            self.message.text, self.message.visible = r.get("error") or "That didn't save.", True
            return
        state.toast("Saved", "ok")
        self.raise_event("x-close-alert", value=r["id"])
