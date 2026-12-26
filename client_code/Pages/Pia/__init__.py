import anvil.js
import anvil.media
import anvil.server
from anvil import *

from ._anvil_designer import PiaTemplate
from ... import router, state

PermissionDenied = getattr(anvil.server, "PermissionDenied")
REDRAW = ("personal", "trigger", "leaves")   # answers that change which questions follow
LAST = "approve"


class Pia(PiaTemplate):
    """#pia/<id>[/<part>]: one privacy impact assessment, a part at a time. Answers save themselves; the last step approves and prints."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        for el in (self.part_title, self.end_title):
            state.heading(el, 2)
        self._id = args[0] if args else ""
        self._part = args[1] if len(args) > 1 else ""
        self._d = {}
        self.steps_panel.add_event_handler("x-step", self._go)
        self.todo_panel.add_event_handler("x-step", self._go)
        self.fields_panel.add_event_handler("x-save", self._save)
        self.risks_panel.add_event_handler("x-edit", self._edit_risk)
        self.risks_panel.add_event_handler("x-off", self._drop_risk)
        self.actions_panel.add_event_handler("x-edit", self._edit_action)
        self.actions_panel.add_event_handler("x-off", self._drop_action)
        self.starter_panel.add_event_handler("x-add", self._starter)
        self.ver_panel.add_event_handler("x-version", self._version)
        self._load()

    # ---------------------------------------------------------------- data
    def _load(self):
        try:
            d = anvil.server.call("get_assessment", self._id)
        except PermissionDenied:
            state.toast("That assessment isn't in this workspace.", "error")
            router.go("privacy")
            return
        state.set_ws(d["ws"])
        self._d = d
        keys = [p["key"] for p in d["parts"]] + [LAST]
        if self._part not in keys:
            self._part = next((p["key"] for p in d["parts"] if p["missing"]), LAST)
        self._draw()

    def _draw(self):
        d, a = self._d, self._d["a"]
        self.title.text = a["title"]
        self._head()
        self.settings_button.visible = state.can("edit")
        state.set_attr(self.guide, "href", d["guide"]["url"])
        on_part = self._part != LAST
        self.part_box.visible, self.end_box.visible = on_part, not on_part
        self.doc_button.visible = on_part
        self._steps()
        if on_part:
            p = next(x for x in d["parts"] if x["key"] == self._part)
            self.part_title.text, self.part_why.text = p["title"], p["why"]
            self.source.text = p["source"] + "."
            self.fields_panel.items = p["fields"]
            self.risk_box.visible, self.act_box.visible = p["key"] == "risks", p["key"] == "end"
            if p["key"] == "risks":
                rows = [dict(x, pos=n) for n, x in enumerate(d["risks"], 1)]
                self.risks_panel.items = rows
                self.map.visible = bool(rows)
                self.map.draw(rows)
                self.starter_panel.items = d["starters"]
                self.start_box.visible = bool(d["starters"])
                self.add_risk.visible = d["can_edit"]
            if p["key"] == "end":
                self.actions_panel.items = d["actions"]
                self.add_action.visible = d["can_edit"]
            self.back_button.visible = d["parts"][0]["key"] != self._part
        else:
            self._draw_end()

    def _head(self):
        a = self._d["a"]
        chip, tone = ("Archived", "cs-na") if a["archived"] else ("Approved, version %d" % a["version"], "cs-ok") if a["status"] == "approved" else ("Draft", "cs-part")
        self.chip.text, self.chip.role = chip, ["cs-chip", tone]
        bits = ([a["client"]] if a["client"] else []) + ["%d %s left" % (a["left"], "answer" if a["left"] == 1 else "answers") if a["left"] else "every answer is in"]
        self.facts.text = " · ".join(bits)

    def _steps(self):
        a = self._d["a"]
        rows = [{"key": p["key"], "n": n, "title": p["title"], "missing": a["missing"].get(p["key"], 0), "on": p["key"] == self._part} for n, p in enumerate(self._d["parts"], 1)]
        rows.append({"key": LAST, "n": len(rows) + 1, "title": "Approve and print", "missing": 0 if a["status"] == "approved" else None, "on": self._part == LAST})
        self.steps_panel.items = rows
        self._into_view()

    @handle("", "show")
    def _into_view(self, **event_args):
        """On a phone the parts are one long line: bring the current one into view (it has no size before the page is on screen)."""
        nav = anvil.js.get_dom_node(self.steps_nav)
        on = nav.querySelector(".pi-step.on")
        if on:
            nav.scrollLeft = getattr(on, "offsetLeft") - getattr(nav, "offsetLeft") - 12

    def _draw_end(self):
        d, a = self._d, self._d["a"]
        todo = [{"key": p["key"], "title": p["title"], "missing": a["missing"].get(p["key"], 0)} for p in d["parts"] if a["missing"].get(p["key"], 0)]
        done = a["status"] == "approved"
        self.todo_panel.items, self.todo_box.visible = todo, bool(todo)
        if done:
            self.end_line.text = "Version %d is approved by %s, %s. Next review: %s %s. The date is in your calendar file and shows on the overview when it is due." % (
                a["version"], a["approved_name"], a["approved_title"], state.short_date(a["next_review"]), a["next_review"][:4])
        elif todo:
            self.end_line.text = "These parts still need an answer before someone can approve it. You can open the document any time: it says draft, and empty answers show."
        else:
            self.end_line.text = "Every answer is in. Read the document, then have the person who answers for this project approve it by name."
        self.approve_button.visible = d["can_approve"] and not done and not todo
        self.no_right.visible = not d["can_approve"] and not done and not todo
        self.shelf_button.visible = done and d["can_edit"]
        self.ver_panel.items, self.ver_box.visible = d["versions"], bool(d["versions"])

    # ---------------------------------------------------------------- moving
    def _go(self, key, **event_args):
        self._part = key
        router.replace("pia", self._id, key)
        self._load()
        el = self.part_title if key != LAST else self.end_title
        anvil.js.get_dom_node(el).scrollIntoView({"block": "center"})
        state.refocus(self.steps_panel, "s-" + key)

    def _step(self, by):
        keys = [p["key"] for p in self._d["parts"]] + [LAST]
        self._go(keys[max(0, min(len(keys) - 1, keys.index(self._part) + by))])

    @handle("next_button", "click")
    def next_button_click(self, **event_args):
        self._step(1)

    @handle("back_button", "click")
    def back_button_click(self, **event_args):
        self._step(-1)

    # ---------------------------------------------------------------- answers
    def _save(self, field, value, old, **event_args):
        key = field.item["key"]
        r = anvil.server.call_s("pia_set", self._id, key, value, old)
        if not r["ok"]:
            field.problem(r)
            return
        was = self._d["a"]["status"]
        for p in self._d["parts"]:
            for f in p["fields"]:
                if f["key"] == key:
                    f["value"] = r["value"]
        self._d["a"].update(missing=r["missing"], left=r["left"], status="draft")
        if key in REDRAW:
            keep = state.focus_key()
            self._load()
            state.refocus(self.fields_panel, keep)
            return
        if self._part == LAST:   # moved on while the answer was still being saved
            self._load()
            return
        field.saved(r["value"])
        keep = state.focus_key() or ""
        self._head()
        self._steps()
        if keep.startswith("s-"):
            state.refocus(self.steps_panel, keep)
        if was == "approved":
            state.toast("The approved version stays as it is. You are writing the next one.")

    def _edit_risk(self, row=None, **event_args):
        from ...Dialogs.RiskDialog import RiskDialog
        if alert(RiskDialog(self._id, self._d, row), buttons=[], role="app-dialog"):
            self._load()
            if row:
                state.refocus(self.risks_panel, "r-" + row["id"])

    def _edit_action(self, row=None, **event_args):
        from ...Dialogs.ActionDialog import ActionDialog
        if alert(ActionDialog(self._id, row), buttons=[], role="app-dialog"):
            self._load()

    def _drop(self, which, row):
        if confirm(row["what"], title="Remove this line?", buttons=[("Cancel", False), ("Remove", True)], role="app-dialog"):
            if state.call("pia_row", self._id, which, row["id"], None):
                self._load()

    def _drop_risk(self, row, **event_args):
        self._drop("risks", row)

    def _drop_action(self, row, **event_args):
        self._drop("actions", row)

    def _starter(self, key, **event_args):
        if state.call("pia_starter", self._id, key):
            state.toast("Added. Rewrite it for your project and give it a score.", "ok")
            self._load()

    @handle("add_risk", "click")
    def add_risk_click(self, **event_args):
        self._edit_risk()

    @handle("add_action", "click")
    def add_action_click(self, **event_args):
        self._edit_action()

    # ---------------------------------------------------------------- the end
    def _open_doc(self, version=0):
        r = anvil.server.call("pia_document", self._id, version)
        if isinstance(r, dict):
            state.toast(r["error"], "error")
            return
        anvil.media.download(r)
        state.toast("Open the file, then print it or save it as a PDF.", "ok")

    def _version(self, version, **event_args):
        self._open_doc(version)

    @handle("doc_button", "click")
    def doc_button_click(self, **event_args):
        self._open_doc()

    @handle("doc2_button", "click")
    def doc2_button_click(self, **event_args):
        self._open_doc()

    @handle("approve_button", "click")
    def approve_button_click(self, **event_args):
        from ...Dialogs.SignDialog import SignDialog
        rev = self._d["a"]["rev"]   # the version of the answers this page was drawn from

        def send(name, job, day):
            return anvil.server.call("pia_approve", self._id, name, job, day, rev)
        if alert(SignDialog("Approve this assessment", "Your name, title and today's date go on the document. This version is then frozen: a later change starts the next one.", self._d["me"], send),
                 buttons=[], role="app-dialog"):
            state.toast("Approved", "ok")
        self._load()

    @handle("shelf_button", "click")
    def shelf_button_click(self, **event_args):
        if state.call("pia_to_shelf", self._id):
            state.toast("On the shelf, good until the next review. You can now use it on a checklist item.", "ok")

    @handle("settings_button", "click")
    def settings_button_click(self, **event_args):
        from ...Dialogs.PiaSettings import PiaSettings
        clients = (state.call("get_assessments") or {}).get("clients") or []
        done = alert(PiaSettings(self._d["a"], clients), buttons=[], role="app-dialog")
        if done == "gone":
            router.go("privacy")
        elif done:
            self._load()
