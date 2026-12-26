from anvil import *

from ._anvil_designer import VersionRowTemplate
from ... import state


class VersionRow(VersionRowTemplate):
    """An approved, frozen version of a document. item = {version, name, job, at}. Raises x-version(version)."""

    def __init__(self, **properties):
        super().__init__(**properties)
        v = self.item
        self.text.text = "Version %d, approved by %s, %s, %s %s" % (v["version"], v["name"], v["job"], state.short_date(v["at"]), v["at"][:4])
        state.set_control_attr(self.get, "aria-label", "Open version %d" % v["version"])

    @handle("get", "click")
    def get_click(self, **event_args):
        self.parent.raise_event("x-version", version=self.item["version"])
