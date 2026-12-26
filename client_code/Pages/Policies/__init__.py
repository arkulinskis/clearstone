from anvil import *

from ._anvil_designer import PoliciesTemplate
from ... import state


class Policies(PoliciesTemplate):
    """#policies: the policy drafts and where each language stands."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        d = state.call("get_policies")
        if d:
            state.set_ws(d["ws"])
            self.rows_panel.items = d["policies"]
