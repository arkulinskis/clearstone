from anvil import *
import anvil.js

from ._anvil_designer import LandingTemplate
from anvil.js import window

from ... import state

# The app's pitch video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), first frame in the Watch section.
YT_VIDEO = "HS6BSYwsdCc"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "Fc_n-YZmIMA"


class Landing(LandingTemplate):
    """#landing, the front page for visitors (mode Persuade). Static copy lives in the template; here only the
    signed-in variations and the live library counts (public server call library_stats; the HTML holds fallbacks)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        me = state.me()
        self.guest_cta.visible = not me
        self.member_cta.visible = bool(me)
        if me:
            state.set_attr(self.band_link, "href", "#home")
            anvil.js.get_dom_node(self.band_link).textContent = "Open your plan"
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)
        self._load_counts()

    def _play(self, event):
        """Swap the video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_VIDEO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Clearstone video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def _play_howto(self, event):
        """Swap the how-to video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame_howto"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_HOWTO + '?autoplay=1&rel=0&playsinline=1" '
            'title="Clearstone how-to video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def _load_counts(self):
        d = state.call_quiet("library_stats")
        if not isinstance(d, dict):
            return  # offline or the call failed: the counts written in the HTML stay
        self.cl_count.text = str(d.get("checklists") or self.cl_count.text)
        self.it_count.text = str(d.get("items") or self.it_count.text)
        self.src_count.text = str(d.get("sources") or self.src_count.text)
        self.q_count.text = str(d.get("questions") or self.q_count.text)
        labels: dict = {"M1": self.n_M1, "M2": self.n_M2, "M3": self.n_M3, "M4": self.n_M4, "M5": self.n_M5,
                        "M6": self.n_M6, "PC": self.n_PC}
        for ms in d.get("milestones") or []:
            box = labels.get(ms.get("key"))
            if box is not None:
                box.text = str(ms.get("n") or 0)

    def jump_click(self, event):
        """#inside is a section on this page, not a router page: scroll to it instead of changing the address."""
        event.preventDefault()
        target = window.document.getElementById(str(event.currentTarget.getAttribute("href"))[1:])
        if target:
            mq = window.matchMedia("(prefers-reduced-motion: reduce)")
            calm = bool(getattr(mq, "matches"))
            target.scrollIntoView({"behavior": "auto" if calm else "smooth", "block": "start"})
