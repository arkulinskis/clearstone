from anvil import *

from ._anvil_designer import PolicyRowTemplate
from ... import router, state


def say(s):
    if s["late"]:
        return "review is due"
    if s["status"] == "approved":
        return "approved, version %d" % s["version"]
    if s["status"] == "changed":
        return "changed since version %d" % s["version"]
    return state.plural(s["blanks"], "blank") + " left" if s["blanks"] else "draft, ready to read"


class PolicyRow(PolicyRowTemplate):
    """One policy with its two languages. item = {key, title, for, en, fr}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        for lang, link, label in (("en", self.en_link, self.en_state), ("fr", self.fr_link, self.fr_state)):
            state.set_attr(link, "href", router.href("policy", i["key"], lang))
            state.set_attr(link, "aria-label", "%s in %s: %s" % (i["title"], "English" if lang == "en" else "French", say(i[lang])))
            label.text = say(i[lang])
            link.classes["ok"] = i[lang]["status"] == "approved" and not i[lang]["late"]
