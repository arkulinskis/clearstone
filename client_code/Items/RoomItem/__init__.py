from anvil import *

from ._anvil_designer import RoomItemTemplate
from ... import router, state


class RoomItem(RoomItemTemplate):
    """An answer room in a list. item = Rooms.room_dict."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item
        c = r["counts"]
        state.set_attr(self.link, "href", router.href("desk", r["id"]))
        text, role = ("Open to the client", "cs-ok") if r["open"] else ("Ended", "cs-na") if r["live"] else ("Not open yet", "cs-open")
        self.chip.text, self.chip.role = text, ["cs-chip", role]
        bits = ["%d of %d answered" % (c["approved"], c["total"]) if c["total"] else "no questions loaded yet"]
        if c["asked"]:
            bits.append(state.plural(c["asked"], "new question") + " from the client")
        if r["opens"]:
            bits.append("read %s, last %s" % (state.plural(r["opens"], "time"), state.ago(r["last_open"])))
        self.meta.text = " · ".join(bits)
        self.meter.value = c["pct"]
        self.meter.tone = "good" if c["total"] and c["approved"] == c["total"] else "brand"
