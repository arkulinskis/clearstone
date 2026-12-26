from anvil import *

from ._anvil_designer import ChecklistTemplate
from ... import router, state

FILTERS = ["All", "Open", "Ticked", "Verified", "Build", "QA", "QC", "Policy"]


class Checklist(ChecklistTemplate):
    """#list/<code>[/<client_id>]: one checklist with its items, the sign-off panel and the buyer questions it answers.
    Item ticks and the checklist sign-off are independent (the user's rule): signing off never ticks items."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self._code = args[0] if args else ""
        self._client = args[1] if len(args) > 1 else None
        self._filter = "All"
        self._open = set()
        state.heading(self.title, 1)
        self.items_panel.add_event_handler("x-changed", self._changed)
        self.items_panel.add_event_handler("x-toggle", self._toggled)
        self.filter_panel.add_event_handler("x-filter", self._pick)
        self._load()

    # ---------------------------------------------------------------- data
    def _load(self):
        d = state.call("get_list", self._code, self._client)
        if d is None:
            router.go("plan")
            return
        state.set_ws(d["ws"])
        self._d = d
        s = d["list"]
        cl = d["client"]
        self.crumb_plan.visible = not cl
        self.crumb_clients.visible = bool(cl)
        if cl:
            self.crumb_text.text = cl["name"]
            state.set_attr(self.crumb_b, "href", router.href("client", cl["id"]))
        else:
            self.crumb_text.text = "%s %s" % (d["milestone"]["key"], d["milestone"]["title"])
            state.set_attr(self.crumb_b, "href", "#plan")
        self.code.text = s["code"] + ((" · " + cl["name"]) if cl else "")
        self.title.text = s["title"]
        self.summary.text = s["summary"]
        self.frameworks.text = ("Frameworks: " + ", ".join(s["frameworks"])) if s["frameworks"] else ""
        r = d["review"]
        if r["state"] == "none":
            self.review.text = "Not yet reviewed by an outside professional. We wrote it from the public sources named on each item."
        else:
            who = "%s, %s, on %s %s" % (r["reviewer"], r["qualification"], state.short_date(r["reviewed"]), r["reviewed"][:4])
            self.review.text = "Reviewed by " + who + "." if r["state"] == "current" else "An earlier version was reviewed by %s. The words have changed since, so that review no longer counts." % who
        tool = {"PRIV-01": ("privacy", "Do a privacy assessment here"), "GOV-01": ("policies", "Start from our policy drafts"), "TRUST-01": ("trustdesk", "Make your public trust page")}.get(self._code)
        self.tool.visible = bool(tool)
        if tool:
            state.set_attr(self.tool, "href", "#" + tool[0])
            self.tool_text.text = tool[1]
        # sign-off panel
        signed = s["signed_off"]
        self.signed_box.visible = signed
        self.unsigned_box.visible = not signed and s["in_scope"]
        if signed:
            self.signed_line.text = "By %s, %s" % (s["signed_by"] or "someone", state.short_date(s["signed_at"]))
            self.sign_note.text = d["sign_note"]
            self.sign_note.visible = bool(d["sign_note"])
        approve, manage = state.can("approve"), state.can("manage")
        self.reopen_button.visible = approve
        self.sign_button.visible = approve
        self.no_right.visible = not approve
        self.na_box.visible = not s["in_scope"]
        self.na_line.text = "Not applicable: " + (s["na_reason"] or "no reason given")
        self.applicable_button.visible = manage
        self.na_list_button.visible = manage and s["in_scope"] and not signed
        self.tick_meter.value = s["tick_pct"]
        self.tick_text.text = "%d of %d" % (s["done"], s["applicable"])
        self.report_meter.value = s["pct"]
        self.report_text.text = state.pct(s["pct"]) + (" (signed off)" if signed else "")
        self.add_button.visible = state.can("edit")
        self.qs_panel.items = d["questions"]
        self.qs_box.visible = bool(d["questions"])
        window_title = "%s %s · Clearstone" % (s["code"], s["title"])
        from anvil.js import window
        window.document.title = window_title
        self._draw()

    def _draw(self):
        f = self._filter
        test = {"All": lambda i: True, "Open": lambda i: not i["done"] and not i["na"], "Ticked": lambda i: i["done"],
                "Verified": lambda i: i["verified"], "Build": lambda i: i["kind"] == "do",
                "QA": lambda i: i["kind"] == "qa", "QC": lambda i: i["kind"] == "qc",
                "Policy": lambda i: i["kind"] == "policy"}[f]
        rows = []
        for it in self._d["items"]:
            if test(it):
                row = dict(it)
                row["open"] = it["code"] in self._open
                row["client_id"] = self._client
                row["shelf"] = self._d.get("shelf") or []
                rows.append(row)
        counts = {"Open": len([i for i in self._d["items"] if not i["done"] and not i["na"]])}
        self.filter_panel.items = [{"name": n if n not in counts else "%s (%d)" % (n, counts[n]), "key": n,
                                    "on": n == f} for n in FILTERS]
        self.items_panel.items = rows
        self.empty.visible = not rows
        self.expand_button.text = "Close all" if rows and all(r["open"] for r in rows) else "Open all"

    # ---------------------------------------------------------------- events from items
    def _changed(self, key=None, **event_args):
        self._load()
        if key:
            state.refocus(self.items_panel, key)

    def _toggled(self, code, open, **event_args):
        if open:
            self._open.add(code)
        else:
            self._open.discard(code)

    def _pick(self, name, **event_args):
        self._filter = name.split(" (")[0]
        self._draw()

    @handle("expand_button", "click")
    def expand_button_click(self, **event_args):
        codes = [r["code"] for r in self.items_panel.items or []]
        if self.expand_button.text == "Open all":
            self._open.update(codes)
        else:
            self._open.difference_update(codes)
        self._draw()

    # ---------------------------------------------------------------- actions
    @handle("sign_button", "click")
    def sign_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        s = self._d["list"]
        intro = ("%d of %d items are ticked. Signing off approves the checklist as a whole: the open items stay open "
                 "here, and reports count the checklist as done. Your name and the time go on record." %
                 (s["done"], s["applicable"]))
        note = alert(ReasonDialog(title="Sign off %s?" % s["code"], caption="Sign-off note (optional)", intro=intro,
                                  placeholder="Reviewed with the evidence folder; open items tracked as follow-ups.",
                                  button="Sign off", required=False), buttons=[], role="app-dialog")
        if note is None:
            return
        if state.call("sign_off", self._code, self._client, note) is not None:
            self._load()
            self._celebrate(s)

    def _celebrate(self, s):
        """The stone goes into the arch. A client's own checklist has no stone, so it only gets the short message."""
        d = None if self._client else state.call("get_stones")
        if not d or not any(x["code"] == self._code for x in d["stones"]):
            state.toast("Signed off", "ok")
            return
        from ...Dialogs.StoneSet import StoneSet
        if alert(StoneSet(self._code, s["title"], d["stones"]), buttons=[], role="app-dialog", dismissible=True) == "home":
            router.go("home")

    @handle("reopen_button", "click")
    def reopen_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        why = alert(ReasonDialog(title="Reopen the sign-off?", caption="Why",
                                 intro="The audit log keeps who signed it off, when, and your reason.",
                                 button="Reopen"), buttons=[], role="app-dialog")
        if why and state.call("reopen_list", self._code, self._client, why) is not None:
            self._load()

    @handle("na_list_button", "click")
    def na_list_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        why = alert(ReasonDialog(title="This checklist doesn't apply", caption="Why not",
                                 intro="It leaves the plan's totals and shows as out of scope in the report, with your reason.",
                                 button="Mark not applicable"), buttons=[], role="app-dialog")
        if why and state.call("set_applicable", self._code, self._client, False, why) is not None:
            self._load()

    @handle("applicable_button", "click")
    def applicable_button_click(self, **event_args):
        if state.call("set_applicable", self._code, self._client, True, "") is not None:
            self._load()

    @handle("add_button", "click")
    def add_button_click(self, **event_args):
        from ...Dialogs.AddCheck import AddCheck
        code = alert(AddCheck(list_code=self._code, client_id=self._client), buttons=[], role="app-dialog")
        if code:
            self._open.add(code)
            state.toast("Item added", "ok")
            self._load()
