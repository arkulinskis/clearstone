from anvil import *

from ._anvil_designer import QuestionsTemplate
import anvil.media
import anvil.server

from ... import state

STATUSES = [("Any status", ""), ("Covered", "covered"), ("Partly covered", "partly"), ("Not yet", "open"),
            ("Not applicable", "na")]
BIG = ("Q-01", "Q-02")


class Questions(QuestionsTemplate):
    """#questions: the buyer question map. Counts, theme / status / search filters, one row per question.
    Q-01 (Is our data secure?) and Q-02 (What happens if you crash...) come first and start open."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        state.heading(self.title, 1)
        state.live(self.shown)
        self.theme = ""
        self.status_box.items = STATUSES
        self.status_box.selected_value = ""
        state.set_control_attr(self.search_box, "type", "search")
        self.theme_panel.add_event_handler("x-filter", self._theme_pick)
        d = state.call("get_questions")
        self.themes = []
        self.questions = []
        if not d:
            return
        state.set_ws(d["ws"])
        self.themes = d.get("themes") or []
        qs = d["questions"]
        for q in qs:
            q["open"] = q["code"] in BIG
        self.questions = [q for q in qs if q["code"] in BIG] + [q for q in qs if q["code"] not in BIG]
        c: dict = d["counts"]
        self.c_covered.text = str(c.get("covered", 0))
        self.c_partly.text = str(c.get("partly", 0))
        self.c_open.text = str(c.get("open", 0))
        self.c_total.text = str(c.get("total", 0))
        self.c_total_label.text = "questions in total, %d not applicable" % c.get("na", 0)
        n: dict = d.get("answers") or {}
        good, wait = n.get("approved", 0), n.get("draft", 0) + n.get("changed", 0)
        self.answers_line.text = "%s for clients%s%s." % (
            state.plural(good, "approved answer"), ", %d waiting for approval" % wait if wait else "",
            ", %d past the review date" % n["late"] if n.get("late") else "")
        self._draw()

    def _draw(self):
        key = state.focus_key()
        self.theme_panel.items = [{"key": "", "label": "All themes", "on": self.theme == ""}] + [
            {"key": th, "label": th, "on": self.theme == th} for th in self.themes]
        state.refocus(self.theme_panel, key)
        status = self.status_box.selected_value or ""
        words = (self.search_box.text or "").strip().lower()
        rows = []
        for q in self.questions:
            if self.theme and q.get("theme") != self.theme:
                continue
            if status and q.get("status") != status:
                continue
            if words:
                hay = " ".join([q.get("code") or "", q.get("question") or "", q.get("who_asks") or "",
                                q.get("why") or "", q.get("good_answer") or "", q.get("answer") or ""]).lower()
                if words not in hay:
                    continue
            rows.append(q)
        self.questions_panel.items = rows
        self.empty.visible = not rows
        self.shown.text = "Showing %d of %s" % (len(rows), state.plural(len(self.questions), "question"))

    def _theme_pick(self, key=None, **event_args):
        self.theme = key or ""
        self._draw()

    @handle("status_box", "change")
    def status_box_change(self, **event_args):
        self._draw()

    @handle("search_box", "change")
    def search_box_change(self, **event_args):
        self._draw()

    @handle("clear_button", "click")
    def clear_button_click(self, **event_args):
        self.theme = ""
        self.status_box.selected_value = ""
        self.search_box.text = ""
        self._draw()

    @handle("pack_button", "click")
    def pack_button_click(self, **event_args):
        """A printable page with every question, the team's answers and the evidence behind them."""
        anvil.media.download(anvil.server.call("export_answer_pack", "html"))
        state.toast("Answer pack downloaded. Open it and print to PDF to send it.", "ok")

    @handle("csv_button", "click")
    def csv_button_click(self, **event_args):
        """The same answers as a spreadsheet, to paste into a buyer's questionnaire."""
        anvil.media.download(anvil.server.call("export_answer_pack", "csv"))
