from anvil import *

from ._anvil_designer import HomeClientTemplate
from ... import router, state


class HomeClient(HomeClientTemplate):
    """A client on the overview: go-live countdown and readiness. item = Clients.client_dict."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        state.set_attr(self.link, "href", router.href("client", it["id"]))
        d = it["days"]
        when = "no go-live date"
        if d is not None:
            when = "go-live today" if d == 0 else ("go-live in %s" % state.plural(d, "day") if d > 0
                                                    else "live for %s" % state.plural(-d, "day"))
        self.meta.text = "%s · %s" % (it["kind_label"], when)
        self.meter.value = it["ready_pct"]
        self.meter.tone = "warn" if d is not None and 0 <= d <= 30 and it["ready_pct"] < 80 else "brand"
        self.pct.text = state.pct(it["ready_pct"])
