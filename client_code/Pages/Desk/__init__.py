import anvil.media
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import DeskTemplate
from ... import lifetime, router, state

PermissionDenied = getattr(anvil.server, "PermissionDenied")
FILTERS = ["All", "Needs an answer", "Needs approval", "Approved", "Out of date"]


class Desk(DeskTemplate):
    """#desk/<room id>: where the team answers one client's questions. The client's view is #room/<token>."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        state.live(self.progress)
        self._id = args[0] if args else ""
        self._filter = "All"
        self._d = {}
        self.filter_panel.add_event_handler("x-filter", self._pick)
        self.rows_panel.add_event_handler("x-changed", self._changed)
        self.rows_panel.add_event_handler("x-evidence", self._evidence)
        self._load()

    def _load(self):
        try:
            d = anvil.server.call("get_room", self._id)
        except PermissionDenied:
            state.toast("That answer room isn't in this workspace.", "error")
            router.go("rooms")
            return
        state.set_ws(d["ws"])
        self._d = d
        r = d["room"]
        c = r["counts"]
        self.title.text = r["title"]
        self.crumb.text = r["client"] or "Answer room"
        state.set_attr(self.crumb_link, "href", router.href("client", r["client_id"]) if r["client_id"] else "#rooms")
        edit, manage = state.can("edit"), state.can("manage")
        text, role = ("Open to the client", "cs-ok") if r["open"] else ("The end date has passed", "cs-part") if r["live"] else ("Not open yet", "cs-open")
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        self.address.text = self._url()
        self.link_box.visible = r["open"]
        state.set_attr(self.preview, "href", router.href("room", r["token"]))
        self.live_button.visible = manage
        self.live_button.text = "Close the room" if r["live"] else "Open to the client"
        self.live_button.role = ["btn"] if r["live"] else ["btn", "btn-primary"]
        self.settings_button.visible = manage
        bits = []
        if r["expires"]:
            bits.append("ends %s %s" % (state.short_date(r["expires"]), r["expires"][:4]))
        if r["has_code"]:
            bits.append("needs an access code")
        if r["opens"]:
            bits.append("read %s, last %s" % (state.plural(r["opens"], "time"), state.ago(r["last_open"])))
        self.facts.text = " · ".join(bits)
        self.facts.visible = bool(bits)
        self.meter.value = c["pct"]
        self.meter.tone = "good" if c["total"] and c["approved"] == c["total"] else "brand"
        self.progress.text = "%d of %d answered" % (c["approved"], c["total"]) + (
            ", %d waiting for approval" % c["draft"] if c["draft"] else "")
        has = bool(d["rows"])
        self.work.visible, self.empty.visible = has, not has
        self.add_button.visible = self.library_button.visible = self.first_add.visible = self.first_library.visible = edit
        close = len([x for x in d["rows"] if x["status"] == "open" and x["suggest"] and x["suggest"][0]["ready"] and x["suggest"][0]["score"] >= 0.52])
        self.close_button.visible = edit and close > 1
        self.close_button.text = "Draft %d close matches" % close
        self.plan_button.visible = edit and any(x["status"] == "open" and not (x["suggest"] and x["suggest"][0]["ready"] and x["suggest"][0]["score"] >= 0.52) for x in d["rows"])
        self.first_library.enabled = bool(d["ready"])
        self.pack_note.visible = d["pack"]["gate"] and not d["pack"]["unlocked"]
        self._draw()

    def _url(self):
        return str(window.location.origin) + str(window.location.pathname) + router.href("room", self._d["room"]["token"])

    def _draw(self):
        test = {"All": lambda r: True, "Needs an answer": lambda r: r["status"] == "open", "Needs approval": lambda r: r["status"] == "draft",
                "Approved": lambda r: r["status"] == "approved", "Out of date": lambda r: r["newer"] or any(e["fresh"] == "expired" for e in r["evidence"]) or any(b["reopened"] for b in r["basis"])}
        n = {k: len([r for r in self._d["rows"] if f(r)]) for k, f in test.items()}
        self.filter_panel.items = [{"name": "%s (%d)" % (k, n[k]), "on": k == self._filter} for k in FILTERS if n[k] or k in ("All", self._filter)]
        rows, last = [], None
        for i, r in enumerate(self._d["rows"], 1):
            if test[self._filter](r):
                rows.append(dict(r, n=i, head=r["section"] if r["section"] != last else ""))
                last = r["section"]
        self.rows_panel.items = rows
        self.none.visible = not rows

    def _pick(self, name, **event_args):
        self._filter = name.rsplit(" (", 1)[0]
        self._draw()

    def _changed(self, key=None, **event_args):
        self._load()
        state.refocus(self.rows_panel, key)

    def _evidence(self, row, **event_args):
        from ...Dialogs.EvidencePick import EvidencePick
        got = alert(EvidencePick(self._d["shelf"], [e["id"] for e in row["evidence"]]), buttons=[], role="app-dialog")
        if got is not None and state.call("set_room_row", row["id"], "evidence", got):
            self._load()

    # ---------------------------------------------------------------- questions in
    def _add(self):
        from ...Dialogs.AddQuestions import AddQuestions
        if alert(AddQuestions(self._id), buttons=[], role="app-dialog"):
            self._load()

    def _library(self):
        r = state.call("add_room_library", self._id)
        if r:
            state.toast("Added %s." % state.plural(r["added"], "question") if r["added"] else "They were all in the room already.", "ok")
            self._load()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self._add()

    @handle("first_add", "click")
    def first_add_click(self, **event_args):
        self._add()

    @handle("library_button", "click")
    def library_button_click(self, **event_args):
        self._library()

    @handle("first_library", "click")
    def first_library_click(self, **event_args):
        self._library()

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        r = state.call("use_close_matches", self._id)
        if r:
            state.toast("%s ready to read. Nothing is approved until someone approves it." % state.plural(r["drafted"], "draft"), "ok")
            self._filter = "Needs approval" if r["drafted"] else self._filter
            self._load()

    @handle("plan_button", "click")
    def plan_button_click(self, **event_args):
        r = state.call("draft_from_plan", self._id)
        if not r:
            return
        if r["drafted"]:
            state.toast("%s from ticked items, with links to the proof. Rewrite each one before someone approves it.%s" % (
                state.plural(r["drafted"], "draft"), " %d found nothing done yet." % r["left"] if r["left"] else ""), "ok")
            self._filter = "Needs approval"
            self._load()
        else:
            state.toast("Nothing ticked in the plan fits the open questions yet, so nothing was written.")

    # ---------------------------------------------------------------- the room itself
    @handle("live_button", "click")
    def live_button_click(self, **event_args):
        live = not self._d["room"]["live"]
        r = anvil.server.call("set_room_live", self._id, live)
        if not r["ok"]:
            if r.get("locked"):
                lifetime.offer("Having more than one answer room open")
            else:
                state.toast(r["error"], "error")
            return
        state.toast("The room is open. Copy the link and send it." if live else "The room is closed. The link stopped working.", "ok")
        self._load()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        try:
            window.navigator.clipboard.writeText(self._url())
            state.toast("Link copied", "ok")
        except Exception as e:   # no clipboard permission: the address is on the page to copy by hand
            print("clipboard: %r" % (e,))
            state.toast("Select the address and copy it.", "error")

    @handle("settings_button", "click")
    def settings_button_click(self, **event_args):
        from ...Dialogs.RoomDialog import RoomDialog
        done = alert(RoomDialog(self._d["room"]), buttons=[], role="app-dialog")
        if done == "deleted":
            router.go("rooms")
        elif done:
            self._load()

    # ---------------------------------------------------------------- files
    def _download(self, fmt):
        r = anvil.server.call("export_room", self._id, fmt)
        if isinstance(r, dict):
            if r.get("locked"):
                lifetime.offer("The Excel file and the print page for clients")
            else:
                state.toast(r["error"], "error")
            return
        anvil.media.download(r)

    @handle("fill_file", "change")
    def fill_file_change(self, file, **event_args):
        if file is None:
            return
        r = anvil.server.call("fill_room_file", self._id, file)
        self.fill_file.clear()
        if r.get("locked"):
            lifetime.offer("Filling in the client's own Excel file")
        elif not r["ok"]:
            state.toast(r["error"], "error")
        else:
            anvil.media.download(r["media"])
            state.toast("Wrote %d of %d answers into their file.%s" % (
                r["filled"], r["found"], " Check the %d left open." % r["left"] if r["left"] else ""), "ok")

    @handle("xlsx_button", "click")
    def xlsx_button_click(self, **event_args):
        self._download("xlsx")

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        self._download("html")

    @handle("csv_button", "click")
    def csv_button_click(self, **event_args):
        self._download("csv")
