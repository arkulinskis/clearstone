from anvil import *
import anvil.server

from ._anvil_designer import StartTemplate
from ... import router, state

STACKS = [("Cloud platform (AWS, Azure, GCP)", "cloud"), ("Anvil app + self-hosted worker", "anvil"),
          ("Something else / not sure", "other")]


class Start(StartTemplate):
    """#start (Operate): your workspaces with a Switch button, create a workspace, join one with an invite code.
    A signed-in person without a workspace lands here; the menu's Workspaces link opens it too."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        self.stack_box.items = STACKS
        self.stack_box.selected_value = "cloud"
        state.set_control_attr(self.stack_box, "aria-label", "Where it runs")
        self.r_canada.checked = True
        self.ws_panel.add_event_handler("x-switch", self._switch)
        self._load()

    def _load(self):
        d = anvil.server.call("get_workspaces")
        state.set_ws(d["ws"])
        self._show(d["ws"], d)

    def _show(self, ws, d):
        rows = [dict(o, current=o["here"]) for o in d["rows"]]   # the most urgent first
        self.lock_line.visible = bool(d["locked"])
        self.lock_line.text = "You can switch to every workspace. The overview shows figures for %d of them; the Buyer Room pack shows all." % d["free"]
        self.ws_panel.items = rows
        self.ws_empty.visible = not rows
        self.list_box.visible = bool(rows)
        self.sample_box.checked = not rows  # sample progress by default for the first workspace only
        if rows:
            self.sub.text = "You're in %s. Switch to another one, create a new one or join your team's." % ws.get("name")
        else:
            self.sub.text = ("Set up your first workspace, or join your team's with an invite code. "
                             "A workspace holds one product's plan, team and clients.")

    def _done(self, r, message, page="home"):
        state.set_ws(r["ws"])
        state.toast(message, "ok")
        router.go(page)

    @handle("example_button", "click")
    def example_button_click(self, **event_args):
        self.example_button.enabled = False
        try:
            r = state.call("create_example")
        finally:
            self.example_button.enabled = True
        if r:
            self._done(r, "Opened the Medical Advisor example")

    def _switch(self, org_id, **event_args):
        r = state.call("switch_org", org_id)
        if r:
            self._done(r, "Switched to %s" % r["ws"]["name"])

    # ------------------------------------------------------------ create
    def _regions(self):
        boxes = [(self.r_canada, "Canada"), (self.r_quebec, "Quebec"), (self.r_ontario, "Ontario"),
                 (self.r_us, "United States"), (self.r_europe, "Europe")]
        return [name for box, name in boxes if box.checked]

    def _create_problem(self, name, regions):
        if len(name) < 2:
            return "Give the workspace a name (at least 2 characters)."
        if len(name) > 80:
            return "Keep the name under 80 characters."
        if not regions:
            return "Tick at least one region, so the plan knows which laws apply."
        return ""

    @handle("name_box", "pressed_enter")
    def name_box_pressed_enter(self, **event_args):
        self.create_button_click()

    @handle("create_button", "click")
    def create_button_click(self, **event_args):
        name = (self.name_box.text or "").strip()
        regions = self._regions()
        problem = self._create_problem(name, regions)
        self.create_error.text = problem
        self.create_error.visible = bool(problem)
        if problem:
            state.focus(self.name_box if len(name) < 2 or len(name) > 80 else self.r_canada)
            return
        self.create_button.enabled = False
        try:
            r = state.call("create_org", name, (self.product_box.text or "").strip(),
                           self.stack_box.selected_value or "other", regions, bool(self.sample_box.checked))
        finally:
            self.create_button.enabled = True
        if r and self.sample_box.checked:
            self._done(r, "Workspace created with sample progress")
        elif r:
            self._done(r, "Workspace created. Next: a few questions about your business.", "scope")

    # ------------------------------------------------------------ join
    def _clean_code(self):
        code = (self.code_box.text or "").strip().upper().replace(" ", "")
        if code and not code.startswith("CS-") and len(code) == 8:
            code = "CS-" + code  # pasted without the prefix
        return code

    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self.join_button_click()

    @handle("join_button", "click")
    def join_button_click(self, **event_args):
        code = self._clean_code()
        ok = len(code) == 11 and code.startswith("CS-") and code[3:].isalnum()
        problem = "" if ok else "Invite codes look like CS-XXXXXXXX: CS- and 8 letters or digits."
        if not code:
            problem = "Paste the invite code you were sent."
        self.join_error.text = problem
        self.join_error.visible = bool(problem)
        if problem:
            state.focus(self.code_box)
            return
        self.join_button.enabled = False
        try:
            r = state.call("join_org", code)
        finally:
            self.join_button.enabled = True
        if r:
            self._done(r, "You joined %s" % r["ws"]["name"])
