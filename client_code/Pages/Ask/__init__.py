import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import AskTemplate
from ... import router, state


class Ask(AskTemplate):
    """#ask/<token>: the private page of someone who asked for a document: waiting, granted with the link, refused or closed."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        r = anvil.server.call("open_request", args[0] if args else "")
        ok = r["ok"]
        self.back.visible = ok and bool(r["token"])
        self.open_link.visible = ok and r["state"] == "granted"
        self.keep_box.visible = ok and r["state"] in ("open", "granted")
        self.address.text = str(window.location.href)
        self.reply.visible = ok and bool(r["reply"])
        if not ok:
            self.title.text, self.line.text = "This request isn't here any more", "The company may have deleted it. Ask again on their trust page."
            return
        self.reply.text = r["reply"]
        state.set_attr(self.back, "href", router.href("trust", r["token"]) if r["token"] else "#landing")
        who, what = r["company"], r["document"] or "the document"
        self.title.text = {"open": "Your request is with " + who, "granted": "You can open " + what, "refused": who + " said no this time"}.get(r["state"], "This request is closed")
        if r["state"] == "granted":
            state.set_attr(self.open_link, "href", r["link"])
            self.line.text = "%s gave you access until %s %s." % (who, state.short_date(r["until"]), r["until"][:4])
        elif r["state"] == "open":
            self.line.text = "You asked for %s on %s %s. Come back to this page to see the answer." % (what, state.short_date(r["asked"]), r["asked"][:4])
        else:
            self.line.text = "It was about %s. You can ask again on their trust page." % what

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        try:
            window.navigator.clipboard.writeText(str(window.location.href))
            state.toast("Link copied", "ok")
        except Exception as e:   # no clipboard permission: the address is on the page to copy by hand
            print("clipboard: %r" % (e,))
            state.toast("Select the address and copy it.", "error")
