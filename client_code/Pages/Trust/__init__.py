import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import TrustTemplate
from ... import router, state


class Trust(TrustTemplate):
    """#trust/<token>: what anyone with the address reads. Only lines somebody published; no names of the team."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self._token = args[0] if args else ""
        r = anvil.server.call("open_trust", self._token)
        self.body.visible, self.closed.visible = r["ok"], not r["ok"]
        if not r["ok"]:
            return
        self.title.text = "How %s looks after your data" % r["company"]
        window.document.title = self.title.text
        self.product.text, self.product.visible = r["product"], bool(r["product"])
        self.intro.text, self.intro.visible = r["intro"], bool(r["intro"])
        self.example.visible = r["example"]
        self.facts.text = "Last change %s %s" % (state.short_date(r["updated"]), r["updated"][:4]) if r["updated"] else ""
        groups = {"done": [x for x in r["rows"] if x["kind"] == "practice" and x["status"] == "done"], "way": [x for x in r["rows"] if x["kind"] == "practice" and x["status"] != "done"],
                  "cert": [x for x in r["rows"] if x["kind"] == "certificate"], "doc": [x for x in r["rows"] if x["kind"] == "document"]}
        for key, box, panel in (("done", self.done_box, self.done_panel), ("way", self.way_box, self.way_panel), ("cert", self.cert_box, self.cert_panel), ("doc", self.doc_box, self.doc_panel)):
            panel.items, box.visible = groups[key], bool(groups[key])
        self.doc_panel.add_event_handler("x-ask", self._ask)
        self.note.text = "%s writes this page and answers for it. Clearstone doesn't check it. It is not an audit or a certification." % r["company"]

    def _ask(self, row, **event_args):
        from ...Dialogs.AskDialog import AskDialog
        token = alert(AskDialog(self._token, row), buttons=[], role="app-dialog")
        if token:
            router.go("ask", token)
