from anvil import *
from anvil.js import window

from ._anvil_designer import TrustDeskTemplate
from ... import router, state


class TrustDesk(TrustDeskTemplate):
    """#trustdesk: the team's side of the public trust page: lines, requests, the link."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        state.set_control_attr(self.intro, "aria-label", "Welcome text")
        self._d = {}
        self.rows_panel.add_event_handler("x-changed", self._load)
        self.rows_panel.add_event_handler("x-edit", self._edit)
        self.idea_panel.add_event_handler("x-idea", self._idea)
        self.ask_panel.add_event_handler("x-decide", self._decide)
        self.ask_panel.add_event_handler("x-changed", self._load)
        self._load()

    def _load(self, **event_args):
        d = state.call("get_trust_desk")
        if not d:
            return
        state.set_ws(d["ws"])
        self._d = d
        pg, n = d["page"], len(d["rows"])
        live = bool(pg and pg["live"])
        self.link_box.visible = live
        if live:
            self.address.text = self._url()
            state.set_attr(self.preview, "href", router.href("trust", pg["token"]))
        self.live_button.visible = d["can_manage"] and (live or any(r["public"] for r in d["rows"]))
        self.live_button.text = "Close the page" if live else "Open the page"
        self.live_button.role = ["btn"] if live else ["btn", "btn-primary"]
        self.add_button.visible = d["can_edit"]
        self.rows_panel.items = [dict(r, can_edit=d["can_edit"], can_approve=d["can_approve"], first=i == 0, last=i == n - 1) for i, r in enumerate(d["rows"])]
        self.none.visible = not n
        self.idea_panel.items, self.idea_box.visible = d["ideas"], bool(d["ideas"]) and d["can_edit"]
        self.ask_panel.items = [dict(r, can_approve=d["can_approve"], can_manage=d["can_manage"]) for r in d["requests"]]
        self.ask_box.visible = bool(d["requests"])
        self.intro_box.visible = d["can_manage"] and pg is not None
        self.intro.text = pg["intro"] if pg else ""

    def _url(self):
        return str(window.location.origin) + str(window.location.pathname) + router.href("trust", self._d["page"]["token"])

    def _edit(self, row=None, **event_args):
        from ...Dialogs.TrustDialog import TrustDialog
        if alert(TrustDialog(self._d, row), buttons=[], role="app-dialog"):
            self._load()

    def _idea(self, idea, **event_args):
        self._edit({"kind": "practice", "status": idea["status"], "title": idea["title"], "detail": "", "list_code": idea["code"]})

    def _decide(self, ask, **event_args):
        from ...Dialogs.DecideDialog import DecideDialog
        if alert(DecideDialog(ask), buttons=[], role="app-dialog"):
            self._load()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        self._edit()

    @handle("live_button", "click")
    def live_button_click(self, **event_args):
        live = not self._d["page"]["live"]
        if state.call("set_trust_page", live, None):
            state.toast("The page is open. Copy the link and put it on your website." if live else "The page is closed. The link stopped working.", "ok")
            self._load()

    @handle("intro_button", "click")
    def intro_button_click(self, **event_args):
        if state.call("set_trust_page", None, self.intro.text or ""):
            state.toast("Saved", "ok")
            self._load()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        try:
            window.navigator.clipboard.writeText(self._url())
            state.toast("Link copied", "ok")
        except Exception as e:   # no clipboard permission: the address is on the page to copy by hand
            print("clipboard: %r" % (e,))
            state.toast("Select the address and copy it.", "error")
