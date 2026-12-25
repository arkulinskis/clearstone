import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import RoomTemplate
from ... import state


def _day(iso):
    return "%s %s" % (state.short_date(iso), iso[:4]) if iso else ""


class Room(RoomTemplate):
    """#room/<token>: what a client reads, without an account: approved answers, the evidence they may see, what is still in
    progress, and a box for a follow-up question. Nothing here says who works on what."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self._token = args[0] if args else ""
        self._code, self._d = "", {}
        state.set_control_attr(self.search_box, "type", "search")
        self._open()

    def _open(self):
        r = anvil.server.call("open_room", self._token, self._code)
        self.gate.visible = bool(r.get("need_code"))
        self.closed.visible = not r["ok"] and not r.get("need_code")
        self.room.visible = r["ok"]
        if r["ok"]:
            self._show(r)
        else:
            self.gate_error.text, self.gate_error.visible = r["error"], bool(r["error"])

    def _show(self, r):
        self._d = r
        self.title.text = r["title"]
        self.company.text = r["company"] + (". " + r["product"] if r["product"] else "")
        self.intro.text, self.intro.visible = r["intro"], bool(r["intro"])
        self.example.visible = r["example"]
        bits = [state.plural(len(r["rows"]), "approved answer")]
        if r["updated"]:
            bits.append("last change " + _day(r["updated"]))
        if r["expires"]:
            bits.append("open until " + _day(r["expires"]))
        self.facts.text = " · ".join(bits)
        self.ev_box.visible = bool(r["evidence"])
        self.ev_panel.items = r["evidence"]
        self.wait_box.visible = bool(r["waiting"])
        self.wait_panel.items = r["waiting"]
        self.disclaimer.text = "These are %s's own answers. Clearstone doesn't check them, and they are not an audit, a certification or legal advice." % r["company"]
        window.document.title = r["title"]
        self._draw()

    def _draw(self):
        words = (self.search_box.text or "").strip().lower()
        rows, last = [], None
        for x in self._d["rows"]:
            if words and words not in " ".join([x["section"], x["question"], x["answer"]]).lower():
                continue
            rows.append(dict(x, head=x["section"] if x["section"] != last else ""))
            last = x["section"]
        self.rows_panel.items = rows
        self.none.visible = not rows

    @handle("search_box", "change")
    def search_box_change(self, **event_args):
        self._draw()

    def _enter(self):
        self._code = (self.code_box.text or "").strip()
        self._open()

    @handle("code_button", "click")
    def code_button_click(self, **event_args):
        self._enter()

    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self._enter()

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()

    @handle("ask_button", "click")
    def ask_button_click(self, **event_args):
        r = state.call("ask_in_room", self._token, self._code, self.ask_box.text or "")
        if r:
            self.ask_box.text = ""
            state.toast("Sent. The answer appears on this page once it is approved.", "ok")
            self._show(r)
