from anvil import *
import anvil.media
import anvil.server

from ._anvil_designer import EvidenceTemplate
from ... import state

FILTERS = [("All", ""), ("Expired", "expired"), ("Expiring soon", "soon"), ("Kept by me", "mine"), ("Nobody keeps it", "nobody"), ("Not used yet", "unused"),
           ("Clients may see", "share"), ("Archived", "archived")]


class Evidence(EvidenceTemplate):
    """#evidence: the evidence shelf. One row per piece: how fresh it is, what it proves, where else it fits."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        state.live(self.shown)
        state.set_control_attr(self.search_box, "type", "search")
        self._d, self._pick, self._open = {}, "", set()
        self.filter_panel.add_event_handler("x-filter", self._filter)
        self.rows_panel.add_event_handler("x-changed", self._changed)
        self.rows_panel.add_event_handler("x-edit", self._edit)
        self.rows_panel.add_event_handler("x-toggle", self._toggle)
        self._load()

    def _load(self):
        d = state.call("get_evidence")
        if not d:
            return
        state.set_ws(d["ws"])
        self._d = d
        c = d["counts"]
        edit = state.can("edit")
        self.add_button.visible = self.empty_add.visible = edit
        any_yet = bool(d["evidence"])
        self.empty.visible, self.full.visible = not any_yet, any_yet
        self.list_button.visible = any_yet
        self.calendar_button.visible = any(e["expires"] for e in d["evidence"])
        line = "%s, used %s." % (state.plural(c["total"], "piece") + " of evidence", state.plural(c["uses"], "time"))
        if c["saved"]:
            line += " That is %s you didn't have to file twice." % state.plural(c["saved"], "copy", "copies")
        self.line.text = line
        bad = ["%d expired" % c["expired"]] if c["expired"] else []
        bad += ["%d will expire within 30 days" % c["soon"]] if c["soon"] else []
        bad += ["%d with nobody to renew %s" % (c["nobody"], "it" if c["nobody"] == 1 else "them")] if c["nobody"] else []
        self.warn.text, self.warn.visible = " and ".join(bad) + ".", bool(bad)
        self._draw()

    def _draw(self):
        rows, words = [], (self.search_box.text or "").strip().lower()
        for e in self._d.get("evidence") or []:
            if e["archived"] != (self._pick == "archived"):
                continue
            if self._pick in ("expired", "soon") and e["fresh"] != self._pick:
                continue
            if (self._pick == "unused" and e["n_uses"]) or (self._pick == "share" and not e["share"]):
                continue
            if (self._pick == "mine" and e["owner_id"] != self._d["me_id"]) or (self._pick == "nobody" and e["owner_id"]):
                continue
            if words and words not in " ".join([e["title"], e["kind_label"], e["note"], e["owner_name"]] + [u["code"] for u in e["uses"]]).lower():
                continue
            rows.append(dict(e, open=e["id"] in self._open, can_edit=state.can("edit"), can_manage=state.can("manage")))
        self.filter_panel.items = [{"name": n, "on": k == self._pick} for n, k in FILTERS if k not in ("mine", "nobody") or k == self._pick or self._d.get("counts", {}).get(k)]
        self.rows_panel.items = rows
        self.none.visible = not rows
        self.shown.text = "Showing " + state.plural(len(rows), "piece")

    def _filter(self, name, **event_args):
        self._pick = dict(FILTERS)[name]
        self._draw()

    def _toggle(self, key, open, **event_args):
        (self._open.add if open else self._open.discard)(key)

    def _changed(self, **event_args):
        self._load()

    @handle("search_box", "change")
    def search_box_change(self, **event_args):
        self._draw()

    def _edit(self, evidence=None, **event_args):
        from ...Dialogs.EvidenceDialog import EvidenceDialog
        key = alert(EvidenceDialog(self._d.get("kinds"), self._d.get("people"), evidence), buttons=[], role="app-dialog")
        if key:
            self._open.add(key)
            self._load()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self._edit()

    @handle("empty_add", "click")
    def empty_add_click(self, **event_args):
        self._edit()

    @handle("list_button", "click")
    def list_button_click(self, **event_args):
        r = anvil.server.call("evidence_index")
        if isinstance(r, dict):
            state.toast(r["error"], "error")
            return
        anvil.media.download(r)

    @handle("calendar_button", "click")
    def calendar_button_click(self, **event_args):
        r = anvil.server.call("evidence_calendar")
        if isinstance(r, dict):
            state.toast(r["error"], "error")
            return
        anvil.media.download(r)
        state.toast("Open the file to put the dates in your calendar. Each one reminds you two weeks ahead.", "ok")
