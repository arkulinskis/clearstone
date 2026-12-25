from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import ArchTemplate


class Arch(ArchTemplate):
    """The readiness arch: one stone per checklist in scope (drawing: theme/assets/cs-nd.js).
    show_stones(stones, open_links) may be called before or after the component is on the page.
    stones = [{code, title, milestone, pct, signed, by, href}] in milestone order."""

    def __init__(self, **properties):
        self._stones, self._links, self._shown, self._view = None, False, False, None
        super().__init__(**properties)

    def show_stones(self, stones, open_links=True):
        self._stones, self._links = stones, open_links
        self._count()
        if self._shown:
            self._mount()

    def sign_next(self, n=1):
        """Set the next n stones (the landing page's example). Returns the last one's dict, or None when none is left."""
        hit = self._view.sign(n) if self._view else None
        left = n
        for s in self._stones or []:
            if left and not s["signed"]:
                s["signed"], s["pct"], left = True, 100, left - 1
        self._count()
        return hit

    def sign_code(self, code):
        """Lay the stone of one checklist, right after it was really signed off."""
        for s in self._stones or []:
            if s["code"] == code:
                s["signed"], s["pct"] = True, 100
        if self._view:
            self._view.signCode(code)
        self._count()

    def restart(self, stones):
        self._stones = stones
        self._count()
        if self._view:
            self._view.reset(stones)

    def _count(self):
        s = self._stones or []
        signed = len([x for x in s if x["signed"]])
        part = len([x for x in s if not x["signed"] and x["pct"] > 0])
        self.n_signed.text, self.n_part.text, self.n_open.text = str(signed), str(part), str(len(s) - signed - part)

    def _mount(self):
        if not self._stones or not window.get("CSArch"):
            return
        self._view = window.CSArch.mount(self.dom_nodes["host"], self._stones, {
            "label": self.dom_nodes["say"], "enter": True, "onpick": anvil.js.report_exceptions(self._pick),
            "idle": "Point at a stone to see its checklist." if self._links else "Point at a stone to see what it stands for."})

    def _pick(self, stone):
        if self._links and stone["href"]:
            window.location.hash = stone["href"]

    @handle("", "show")
    def form_show(self, **event_args):
        if not self._shown:
            self._shown = True
            self._mount()
