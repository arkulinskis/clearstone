from anvil import *

from ._anvil_designer import ProfileTemplate
from ... import auth, lifetime, router, state


class Profile(ProfileTemplate):
    """#profile: your name, light/dark, a password reset link, Privacy & Terms, feedback, sign out."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.life_link.visible = lifetime.gate_on()
        self._show_me()
        self._show_theme()
        self._brand()

    def _brand(self):
        b = state.call_quiet("get_brand") or {}
        self.brand_name.text, self.brand_color.text, self.brand_line.text = b.get("name", ""), b.get("color", ""), b.get("line", "")
        self._brand_ok = bool(b.get("allowed"))

    @handle("brand_button", "click")
    def brand_button_click(self, **event_args):
        if not self._brand_ok and (self.brand_name.text or "").strip():
            lifetime.offer("Your own name on documents")
            return
        if state.call("save_brand", self.brand_name.text or "", self.brand_color.text or "", self.brand_line.text or ""):
            state.toast("Saved. It is on the next document you download.", "ok")
            self._brand()

    def _show_me(self):
        me = state.me()
        self.initials.text = state.initials(me.get("name"))
        self.name_title.text = me.get("name") or ""
        joined = state.month_year(me.get("joined"))
        self.email_line.text = (me.get("email") or "") + (" · member since " + joined if joined else "")
        self.name_box.text = me.get("name") or ""
        self.admin_link.visible = bool(me.get("is_admin"))

    def _show_theme(self):
        t = state.theme()
        for name, el in (("auto", self.theme_auto), ("light", self.theme_light), ("dark", self.theme_dark)):
            el.classes["on"] = name == t

    def theme_click(self, event):
        state.set_theme(event.currentTarget.getAttribute("data-theme-pick"))
        self._show_theme()

    @handle("name_box", "pressed_enter")
    def name_box_pressed_enter(self, **event_args):
        self.save_button_click()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        name = (self.name_box.text or "").strip()
        if len(name) < 2:
            state.toast("Please tell us your name.", "error")
            return
        r = state.call("update_profile", name)
        if r:
            state.set_me(r["me"])
            self._show_me()
            state.toast("Saved", "ok")

    @handle("reset_button", "click")
    def reset_button_click(self, **event_args):
        r = auth.reset(state.me()["email"])
        state.toast(r["message"], "ok")

    def life_click(self, event):
        lifetime.offer()

    def feedback_click(self, event):
        state.feedback()

    def sign_out_click(self, event):
        auth.sign_out()
        state.toast("Signed out. See you soon!")
        router.go("landing")
