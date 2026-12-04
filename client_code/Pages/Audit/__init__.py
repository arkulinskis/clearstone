import anvil.media
from anvil import *

from ._anvil_designer import AuditTemplate
from ... import state

LIMIT = 300


class Audit(AuditTemplate):
    """#audit: the append-only audit log with search, Verify the chain (SHA-256) and Export CSV (owners, admins)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        state.live(self.count)
        state.set_control_attr(self.search_box, "type", "search")
        self._load()

    def _load(self):
        query = (self.search_box.text or "").strip()
        d = state.call("get_audit", LIMIT, query)
        if not d:
            return
        state.set_ws(d["ws"])
        self.export_button.visible = state.can("manage")
        rows = d["rows"]
        self.rows_panel.items = rows
        self.empty.visible = not rows
        self.empty_text.text = ("Nothing matches. Try another word, or clear the search to see the whole log." if query
                                else "No entries yet. The first change in this workspace starts the log.")
        if query:
            self.count.text = "%s matching \"%s\" (the log holds %d)" % (
                state.plural(len(rows), "entry", "entries"), query, d["total"])
        elif len(rows) < d["total"]:
            self.count.text = "Showing the newest %d of %s" % (len(rows), state.plural(d["total"], "entry", "entries"))
        else:
            self.count.text = state.plural(d["total"], "entry", "entries")

    @handle("search_box", "pressed_enter")
    def search_box_pressed_enter(self, **event_args):
        self._load()

    @handle("search_button", "click")
    def search_button_click(self, **event_args):
        self._load()

    @handle("verify_button", "click")
    def verify_button_click(self, **event_args):
        self.verify_button.enabled = False
        try:
            r = state.call("verify_audit")
        finally:
            self.verify_button.enabled = True
        if not r:
            return
        if r.get("intact"):
            self.verify_result.text = "The chain is intact: all %s check out, so nothing was changed or removed. %s Head fingerprint: %s" % (
                state.plural(r.get("checked") or 0, "entry", "entries"),
                "Entries are signed with the audit key." if r.get("keyed") else
                "No audit key is set, so entries use plain SHA-256.", r.get("head") or "none")
            self.verify_result.role = ["msg-note"]
        else:
            self.verify_result.text = "The chain is broken after checking %s. %s" % (
                state.plural(r.get("checked") or 0, "entry", "entries"),
                r.get("problem") or "The newest entry doesn't match the workspace's stored fingerprint.")
            self.verify_result.role = ["msg-error"]
        self.verify_result.visible = True

    @handle("export_button", "click")
    def export_button_click(self, **event_args):
        m = state.call("export_audit_csv")
        if m:
            anvil.media.download(m)
