from anvil import *

from ._anvil_designer import TrustLineTemplate
from ... import state


class TrustLine(TrustLineTemplate):
    """One line of the trust page, as the team sees it. item = Trust._dict + can_edit, can_approve, first, last. Raises x-edit(row) and x-changed."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i = self.item
        text, tone = ("Changed, not published", "cs-part") if i["changed"] else ("Public", "cs-ok") if i["public"] else ("Only your team sees it", "cs-open")
        self.chip.text, self.chip.role = text, ["cs-chip", tone]
        bits = [{"done": "in place", "underway": "under way", "request": "on request"}[i["status"]] if i["kind"] != "certificate" else "certificate"]
        if i["evidence"]:
            bits.append("proof: " + i["evidence"] + (", until %s %s" % (state.short_date(i["expires"]), i["expires"][:4]) if i["expires"] else ""))
        if i["public"]:
            bits.append("published by %s, %s" % (i["published_by"], state.short_date(i["published_at"])))
        self.meta.text = " · ".join(bits)
        self.detail.visible, self.warn.visible = bool(i["detail"]), bool(i["warn"])
        ok, edit = i["can_approve"], i["can_edit"]
        self.on_button.visible = ok and (not i["public"] or i["changed"])
        self.on_button.text = "Publish the change" if i["changed"] else "Publish"
        self.off_button.visible, self.edit.visible = ok and i["public"], edit
        self.up.visible, self.down.visible = edit and not i["first"], edit and not i["last"]
        self.drop.visible = edit and not i["public"]
        for b in (self.on_button, self.edit, self.off_button, self.up, self.down, self.drop):
            state.set_control_attr(b, "aria-label", "%s: %s" % (b.text, i["title"]))

    def _do(self, fn, *args):
        if state.call(fn, self.item["id"], *args) is not None:
            self.parent.raise_event("x-changed")

    @handle("on_button", "click")
    def on_button_click(self, **event_args):
        self._do("publish_trust_item", True)

    @handle("off_button", "click")
    def off_button_click(self, **event_args):
        self._do("publish_trust_item", False)

    @handle("edit", "click")
    def edit_click(self, **event_args):
        self.parent.raise_event("x-edit", row=self.item)

    @handle("up", "click")
    def up_click(self, **event_args):
        self._do("move_trust_item", True)

    @handle("down", "click")
    def down_click(self, **event_args):
        self._do("move_trust_item", False)

    @handle("drop", "click")
    def drop_click(self, **event_args):
        if confirm(self.item["title"], title="Remove this line?", buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            self._do("delete_trust_item")
