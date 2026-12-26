from anvil import *

from ._anvil_designer import PrivacyTemplate
from ... import lifetime, router, state


class Privacy(PrivacyTemplate):
    """#privacy: the workspace's privacy impact assessments (Law 25) and starting a new one."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        d = state.call("get_assessments")
        if not d:
            return
        state.set_ws(d["ws"])
        rows = []
        for a in d["rows"]:
            chip, tone = ("Archived", "na") if a["archived"] else ("Approved, version %d" % a["version"], "ok") if a["status"] == "approved" else ("Draft, %d%% filled in" % a["pct"], "part")
            if a["late"] and not a["archived"]:
                chip, tone = "Review is due", "part"
            bits = [a["client"]] if a["client"] else []
            bits.append("in French" if a["lang"] == "fr" else "in English")
            bits.append("approved by %s, next review %s %s" % (a["approved_name"], state.short_date(a["next_review"]), a["next_review"][:4]) if a["status"] == "approved"
                        else "last change %s" % state.ago(a["updated"]))
            rows.append({"href": router.href("pia", a["id"]), "title": a["title"], "detail": " · ".join(bits), "chip": chip, "tone": tone})
        self.rows_panel.items = rows
        self.list_box.visible = bool(rows)
        self.new_box.visible = state.can("edit")
        self.lang_box.items = [("English", "en"), ("Français", "fr")]
        self.client_box.items = [(c[0], c[1]) for c in d["clients"]]
        self.client_box.include_placeholder, self.client_box.placeholder = True, "No client, it is for all of them"
        self.client_part.visible = bool(d["clients"])
        self.lock_line.visible = d["locked"]
        state.set_attr(self.guide, "href", d["guide"]["url"])
        self.checked.text = "(in French, version 3.1, read on %s %s)." % (state.short_date(d["guide"]["checked"]), d["guide"]["checked"][:4])

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        import anvil.server
        r = anvil.server.call("create_assessment", self.name_box.text or "", self.lang_box.selected_value, self.client_box.selected_value)
        if r["ok"]:
            router.go("pia", r["id"])
        elif r.get("locked"):
            lifetime.offer("More than one privacy assessment")
        else:
            state.toast(r["error"], "error")

    @handle("name_box", "pressed_enter")
    def name_box_pressed_enter(self, **event_args):
        self.start_button_click()

    @handle("pack_link", "click")
    def pack_link_click(self, **event_args):
        lifetime.offer("More than one privacy assessment")
