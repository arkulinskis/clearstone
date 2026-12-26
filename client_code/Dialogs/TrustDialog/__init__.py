import anvil.server
from anvil import *

from ._anvil_designer import TrustDialogTemplate
from ... import state

KINDS = [("Something we do", "practice"), ("A certificate we hold", "certificate"), ("A document people can ask for", "document")]


class TrustDialog(TrustDialogTemplate):
    """Write or change one line of the trust page. Saving publishes nothing. Closes with True after a save."""

    def __init__(self, d, row=None, **properties):
        super().__init__(**properties)
        self._d, self._row = d, row or {}
        r = self._row
        self.heading.text = "Change the line" if r.get("id") else "Add a line"
        state.heading(self.heading, 2)
        self.kind_box.items, self.kind_box.selected_value = KINDS, r.get("kind") or "practice"
        self.status_box.items = [("In place", "done"), ("Under way", "underway")]
        self.status_box.selected_value = r.get("status") if r.get("status") in ("done", "underway") else "underway"
        self.title_box.text, self.detail_box.text = r.get("title", ""), r.get("detail", "")
        self.list_box.items = [(x[0], x[1]) for x in d["lists"]]
        self.list_box.include_placeholder, self.list_box.placeholder = True, "None"
        self.list_box.selected_value = r.get("list_code") or None
        self._kind()

    @handle("kind_box", "change")
    def kind_box_change(self, **event_args):
        self._kind()

    def _kind(self):
        k = self.kind_box.selected_value
        self.status_part.visible = self.list_part.visible = k == "practice"
        self.proof_part.visible = k != "practice"
        if k != "practice":
            rows = [e for e in self._d["shelf"] if k == "document" or (e["kind"] == "certificate" and e["expires"] and e["fresh"] != "expired")]
            self.proof_box.items = [(e["title"], e["id"]) for e in rows]
            self.proof_box.include_placeholder, self.proof_box.placeholder = True, "Choose"
            self.proof_box.selected_value = self._row.get("evidence_id") if any(e["id"] == self._row.get("evidence_id") for e in rows) else None
            self.proof_note.text = ("The page shows the certificate until its end date, then takes it off by itself." if k == "certificate" else "Visitors see the title only. They ask, and someone on your team decides.") \
                if rows else "Nothing on the shelf fits yet. Add %s first." % ("the certificate, with its end date," if k == "certificate" else "the document")

    def _error(self, text):
        self.message.text, self.message.visible = text, True

    @handle("cancel_button", "click")
    def cancel_button_click(self, **event_args):
        self.raise_event("x-close-alert", value=None)

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        vals = {"kind": self.kind_box.selected_value, "status": self.status_box.selected_value, "title": self.title_box.text or "", "detail": self.detail_box.text or "",
                "evidence": self.proof_box.selected_value if self.kind_box.selected_value != "practice" else "", "list_code": self.list_box.selected_value or ""}
        r = anvil.server.call("save_trust_item", self._row.get("id", ""), vals)
        if not r["ok"]:
            self._error(r["error"])
            return
        self.raise_event("x-close-alert", value=True)
