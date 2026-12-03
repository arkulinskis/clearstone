from anvil import *

from ._anvil_designer import ClientCardTemplate
from ... import router, state


def golive_text(iso, days):
    """'Go-live 12 Mar 2027, in 14 days' / 'Went live 2 Nov 2026, 30 days ago'."""
    if not iso:
        return "Go-live date not set"
    when = "%s %s" % (state.short_date(iso), iso[:4])
    if days is None:
        return "Go-live " + when
    if days == 0:
        return "Go-live today, " + when
    if days > 0:
        return "Go-live %s, in %s" % (when, state.plural(days, "day"))
    return "Went live %s, %s ago" % (when, state.plural(-days, "day"))


class ClientCard(ClientCardTemplate):
    """#clients: one client with its go-live, readiness and its four own checklists."""

    def __init__(self, **properties):
        super().__init__(**properties)
        c: dict = self.item
        state.set_attr(self.name_link, "href", router.href("client", c["id"]))
        self.archived.visible = bool(c.get("archived"))
        self.golive.text = golive_text(c.get("go_live"), c.get("days"))
        self.ready.text = state.pct(c.get("ready_pct"))
        self.ready_meter.tone = "good" if (c.get("ready_pct") or 0) >= 100 else "brand"
        roll: dict = c.get("roll") or {}
        self.split.text = "Own checklists %s, global plan %s" % (state.pct(roll.get("pct")), state.pct(c.get("global_pct")))
        lists = []
        for s in c.get("lists") or []:
            row = dict(s)
            row["client_id"] = c["id"]
            lists.append(row)
        self.lists_panel.items = lists
