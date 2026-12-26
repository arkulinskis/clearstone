import anvil.js
import anvil.media
import anvil.server
from anvil import *

from ._anvil_designer import PolicyTemplate
from ... import router, state


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;").replace("\n", "<br>")


class Policy(PolicyTemplate):
    """#policy/<key>/<en|fr>: the blanks on one side, the policy as it reads now on the other. Empty blanks stay visible."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self._key, self._lang = (args[0] if args else ""), ("fr" if len(args) > 1 and args[1] == "fr" else "en")
        self.fields_panel.add_event_handler("x-save", self._save)
        self.ver_panel.add_event_handler("x-version", self._version)
        state.set_control_attr(self.extra, "aria-label", "Anything to add to this policy")
        state.live(self.extra_said)
        self._d = {}
        self._load()

    def _load(self, fields=True):
        d = state.call("get_policy", self._key, self._lang) if fields else anvil.server.call_s("get_policy", self._key, self._lang)
        if not d or not d.get("ws"):
            router.go("policies")
            return
        state.set_ws(d["ws"])
        self._d = d
        s = d["state"]
        self.title.text = d["title"]
        chip, tone = {"approved": ("Approved, version %d" % s["version"], "cs-ok"), "changed": ("Changed since version %d" % s["version"], "cs-part")}.get(s["status"], (d["draft_mark"], "cs-part"))
        if s["late"]:
            chip, tone = "Review is due", "cs-part"
        self.chip.text, self.chip.role = chip, ["cs-chip", tone]
        self.facts.text = ("Approved by %s, %s. Next review %s %s" % (s["approved_name"], s["approved_title"], state.short_date(s["next_review"]), s["next_review"][:4]) if s["status"] == "approved"
                           else state.plural(s["blanks"], "blank") + " left. " + d["basis"] if s["blanks"] else "No blanks left. " + d["basis"])
        for lang, el in (("en", self.en_link), ("fr", self.fr_link)):
            state.set_attr(el, "href", router.href("policy", self._key, lang))
            el.classes["on"] = lang == self._lang
            state.set_attr(el, "aria-current", "true" if lang == self._lang else None)
        self.approve_button.visible = d["can_approve"] and s["status"] != "approved" and not s["blanks"]
        if fields:
            self.fields_panel.items = d["fields"]
            self.extra.text, self.extra.enabled = d["extra"], d["can_edit"]
        self.ver_panel.items, self.ver_box.visible = d["versions"], bool(d["versions"])
        out = ["<p class='po-mark'>%s</p>" % esc(d["draft_mark"])] if s["status"] != "approved" else []
        out.append("<h3 class='po-h'>%s</h3>" % esc(d["title"]))
        for sec in d["sections"]:
            out.append("<h4>%s</h4>" % esc(sec["head"]))
            for para in sec["paras"]:
                out.append("<p>%s</p>" % "".join("<mark>%s</mark>" % esc(b[1]) if b[0] == "blank" else "<span class='po-v'>%s</span>" % esc(b[1]) if b[0] == "value" else esc(b[1]) for b in para))
        node = anvil.js.get_dom_node(self.paper)
        node.innerHTML = "".join(out)
        node.setAttribute("lang", self._lang)

    def _save(self, field, value, old, **event_args):
        r = anvil.server.call_s("set_policy_fact", field.item["key"], self._lang, value, old)
        if not r["ok"]:
            field.problem(r)
            return
        field.saved(r["value"])
        self._load(fields=False)

    @handle("extra", "lost_focus")
    def extra_lost_focus(self, **event_args):
        value = (self.extra.text or "").strip()
        if value == self._d["extra"].strip() or not self._d["can_edit"]:
            return
        r = anvil.server.call_s("set_policy_extra", self._key, self._lang, value, self._d["extra"].strip())
        if r["ok"]:
            self.extra_said.text = "Saved"
            self._load(fields=False)
        else:
            self.extra_said.text = r["error"] + " You had written: " + value
            self.extra.text = self._d["extra"] = r.get("value", "")

    def _open_doc(self, version=0):
        r = anvil.server.call("policy_document", self._key, self._lang, version)
        if isinstance(r, dict):
            state.toast(r["error"], "error")
            return
        anvil.media.download(r)
        state.toast("Open the file, then print it or save it as a PDF.", "ok")

    def _version(self, version, **event_args):
        self._open_doc(version)

    @handle("doc_button", "click")
    def doc_button_click(self, **event_args):
        self._open_doc()

    @handle("approve_button", "click")
    def approve_button_click(self, **event_args):
        from ...Dialogs.SignDialog import SignDialog
        seen = self._d["print"]

        def send(name, job, day):
            return anvil.server.call("approve_policy", self._key, self._lang, name, job, day, seen)
        if alert(SignDialog("Approve this policy", "You approve the words on this page, in this language. The draft mark comes off. If the text changes later, the mark comes back until someone approves again.",
                            self._d["me"], send), buttons=[], role="app-dialog"):
            state.toast("Approved", "ok")
        self._load()
