from anvil import *

from ._anvil_designer import DeadlineTemplate
from ... import router, state


class Deadline(DeadlineTemplate):
    """#deadline[/id]: the plan seen from one buyer's date: what they asked for first comes first. Only a view."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.filter_panel.add_event_handler("x-filter", self._pick)
        self._d = {}
        self._load(args[0] if args else "")

    def _load(self, deal_id=""):
        d = state.call("get_deals", deal_id)
        if not d:
            return
        state.set_ws(d["ws"])
        self._d = d
        cur = d["deal"]
        self.body.visible, self.empty.visible = bool(cur), not cur
        self.first_button.visible, self.new_button.visible = d["can_edit"], d["can_edit"] and bool(cur)
        self.edit_button.visible = self.done_button.visible = d["can_edit"] and bool(cur)
        self.pick_box.visible = len(d["deals"]) > 1
        self.filter_panel.items = [{"name": self._name(x), "on": bool(cur) and x["id"] == cur["id"]} for x in d["deals"]]
        if not cur:
            self.title.text, self.sub.text = "A buyer's date", ""
            return
        n = cur["days"]
        self.title.text = cur["buyer"]
        when = "%s %s" % (state.short_date(cur["due"]), cur["due"][:4])
        self.sub.text = "Closed. It was due on %s." % when if cur["done"] else "%s, on %s. %d of the %d things they asked for are ready, and %s left." % (
            "Due today" if n == 0 else "%s late" % state.plural(-n, "day") if n < 0 else "%s to go" % state.plural(n, "day"), when, cur["ready"], len(cur["steps"]), state.plural(cur["left"], "open item") + (" is" if cur["left"] == 1 else " are"))
        self.done_button.text = "Open it again" if cur["done"] else "They have it"
        self.steps_panel.items = cur["steps"]

    def _name(self, x):
        return "%s, %s%s" % (x["buyer"], state.short_date(x["due"]), " (closed)" if x["done"] else "")

    def _pick(self, name, **event_args):
        hit = next(x for x in self._d["deals"] if self._name(x) == name)
        router.replace("deadline", hit["id"])
        self._load(hit["id"])

    def _dialog(self, deal=None):
        from ...Dialogs.DealDialog import DealDialog
        got = alert(DealDialog(self._d["clients"], deal), buttons=[], role="app-dialog")
        if got:
            self._load("" if got == "gone" else got)

    @handle("edit_button", "click")
    def edit_button_click(self, **event_args):
        self._dialog(self._d["deal"])

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        self._dialog()

    @handle("first_button", "click")
    def first_button_click(self, **event_args):
        self._dialog()

    @handle("done_button", "click")
    def done_button_click(self, **event_args):
        cur = self._d["deal"]
        if state.call("deal_done", cur["id"], not cur["done"]):
            self._load(cur["id"])
