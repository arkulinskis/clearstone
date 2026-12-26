from anvil import *

from ._anvil_designer import EvidenceRowTemplate
from ... import state


def fresh_text(e):
    """(words, tone) for an expiry date."""
    d = e.get("days")
    if e["fresh"] == "expired":
        return "Expired %s ago" % state.plural(-d, "day"), "bad"
    if e["fresh"] == "soon":
        return "Expires today" if d == 0 else "Expires in %s" % state.plural(d, "day"), "warn"
    if e["fresh"] == "ok":
        return "Good until %s %s" % (state.short_date(e["expires"]), e["expires"][:4]), "ok"
    return "No expiry date", "none"


class EvidenceRow(EvidenceRowTemplate):
    """#evidence: one piece. item = Evidence.ev_dict + open, can_edit, can_manage. Opening it asks the server where else it fits."""

    def __init__(self, **properties):
        super().__init__(**properties)
        e = self.item
        text, tone = fresh_text(e)
        self.fresh.text = text
        self.box.classes["ev-" + tone] = True
        bits = [e["kind_label"]] + ["kept by " + e["owner_name"] if e["owner_name"] else "nobody keeps it up to date yet"] + (["clients may see it"] if e["share"] else [])
        self.meta.text = " · ".join(bits)
        n = "Not used yet"
        if e["n_uses"]:
            n = "Proves " + state.plural(e["n_uses"], "item") + (", " + state.plural(e["n_clients"], "client") if e["n_clients"] else "")
        self.count.text = n
        self.link.visible = bool(e["link"])
        self.link.url = e["link"] or ""
        self.note.visible = bool(e["note"])
        self.uses_panel.items = [dict(u, can_edit=e["can_edit"]) for u in e["uses"]]
        self.uses_panel.add_event_handler("x-off", self._off)
        self.fits_panel.add_event_handler("x-use", self._use)
        self.uses_box.visible = bool(e["uses"])
        self.edit_button.visible = self.archive_button.visible = e["can_edit"]
        self.archive_button.text = "Bring back" if e["archived"] else "Archive"
        self.delete_button.visible = e["can_manage"] and not e["n_uses"]
        self._asked = False
        self._show(e["open"])

    def _show(self, is_open):
        self.item["open"] = is_open
        self.body.visible = is_open
        self.box.classes["open"] = is_open
        state.set_attr(self.toggle, "aria-expanded", "true" if is_open else "false")
        self.fits_box.visible = False
        if is_open and not self._asked and self.item["can_edit"] and not self.item["archived"]:
            self._asked = True
            r = state.call_quiet("evidence_fits", self.item["id"]) or {}
            self.fits_panel.items = r.get("fits") or []
        self.fits_box.visible = is_open and bool(self.fits_panel.items)

    def toggle_click(self, event):
        self._show(not self.item["open"])
        self.parent.raise_event("x-toggle", key=self.item["id"], open=self.item["open"])

    def _use(self, code, **event_args):
        if state.call("use_evidence", self.item["id"], code, None) is not None:
            state.toast("Added to %s. The item itself still needs its tick." % code, "ok")
            self.parent.raise_event("x-changed")

    def _off(self, use_id, **event_args):
        if state.call("unuse_evidence", use_id) is not None:
            self.parent.raise_event("x-changed")

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self.parent.raise_event("x-edit", evidence=self.item)

    @handle("archive_button", "click")
    def archive_button_click(self, **event_args):
        if state.call("archive_evidence", self.item["id"], not self.item["archived"]) is not None:
            self.parent.raise_event("x-changed")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Nothing uses it. The audit log keeps a record that it existed.", title="Delete this evidence?",
                   buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_evidence", self.item["id"]) is not None:
                self.parent.raise_event("x-changed")
