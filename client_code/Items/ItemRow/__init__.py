import datetime

from anvil import *

from ._anvil_designer import ItemRowTemplate
from ... import state


class ItemRow(ItemRowTemplate):
    """One checklist item. item = Plan._item_dict + {"open": bool, "client_id": str|None}.
    Ticking is the maker's step; Verify is the checker's (someone else with the approve right).
    Every change goes to the server, then raises x-changed so the page reloads the counts."""

    def __init__(self, **properties):
        super().__init__(**properties)
        it = self.item
        self._open = bool(it.get("open"))
        self.effort.text = {"S": "small", "M": "medium", "L": "large"}.get(it["effort"], "")
        self.refs.text = " · ".join(it["refs"])
        self.refs_box.visible = bool(it["refs"])
        self.also_box.visible = bool(it.get("also"))
        self.news_panel.items = it.get("news") or []
        self.news_panel.visible = bool(it.get("news"))
        self.box.classes.update({"done": it["done"], "verified": it["verified"], "na": it["na"]})
        self._status()
        # tick button: a real toggle for screen readers, keeps its place after redraws
        state.set_control_attr(self.tick, "aria-pressed", "true" if it["done"] else "false")
        state.set_control_attr(self.tick, "aria-label", ("Untick " if it["done"] else "Tick ") + it["code"] + ": " + it["title"])
        state.set_control_attr(self.tick, "data-key", "t-" + it["code"])
        self.tick.role = ["cs-tick"] + (["cs-tick-on"] if it["done"] else []) + (["cs-tick-ver"] if it["verified"] else []) \
            + (["cs-tick-na"] if it["na"] else [])
        self.tick.enabled = it["can_edit"]
        state.set_control_attr(self.more, "aria-expanded", "true" if self._open else "false")
        state.set_control_attr(self.more, "data-key", "m-" + it["code"])
        # details form
        self.evidence_box.text = it["evidence"]
        people = [("Nobody yet", "")] + [(p["name"], p["id"]) for p in it["people"]]
        self.owner_box.items = people
        self.owner_box.selected_value = it["owner_id"] if any(p[1] == it["owner_id"] for p in people) else ""
        state.set_control_attr(self.owner_box, "aria-label", "Owner of " + it["code"])
        if it["due"]:
            self.due_box.date = datetime.date.fromisoformat(it["due"][:10])
        edit = it["can_edit"]
        used = it.get("shelf_used") or []
        self.shelf_panel.items = [dict(u, can_edit=edit) for u in used]
        self.shelf_panel.add_event_handler("x-off", self._shelf_off)
        have = {u["evidence_id"] for u in used}
        free = [e for e in it.get("shelf") or [] if e["id"] not in have and e["fresh"] != "expired"]
        self.shelf_pick.items = [(e["title"], e["id"]) for e in free]
        self.shelf_pick.include_placeholder, self.shelf_pick.placeholder = True, "Use evidence from the shelf"
        state.set_control_attr(self.shelf_pick, "aria-label", "Use evidence from the shelf on " + it["code"])
        self.shelf_add.visible = edit and bool(free)
        self.shelf_none.visible = edit and not it.get("shelf")
        self.shelf_box.visible = edit or bool(used)
        self.form_box.visible = edit
        self.save_button.visible = edit
        self.na_button.visible = edit and not it["na"]
        self.verify_button.visible = it["can_verify"]
        self.unverify_button.visible = it["verified"] and state.can("approve")
        self.delete_button.visible = it["custom"] and state.can("manage")
        if it["self_done"] and state.can("approve"):
            self.rule.text = "You ticked this, so someone else with the approve right verifies it (maker-checker)."
        elif it["done"] and not it["verified"]:
            self.rule.text = "Ticked, waiting for an independent check by someone with the approve right."
        else:
            self.rule.text = ""
        self.rule.visible = bool(self.rule.text)
        self._show()

    def _status(self):
        it = self.item
        bits = []
        if it["na"]:
            bits.append("Doesn't apply: " + (it["note"] or "no reason given"))
        else:
            if it["done"]:
                bits.append("Ticked by %s, %s" % (it["done_by"] or "someone", state.short_date(it["done_at"])))
            if it["verified"]:
                bits.append("verified by %s, %s" % (it["verified_by"] or "someone", state.short_date(it["verified_at"])))
            if not it["done"] and it["owner_name"]:
                bits.append("Owner: " + it["owner_name"])
            if not it["done"] and it["due"]:
                bits.append("due " + state.short_date(it["due"]))
            used = it.get("shelf_used") or []
            if it["evidence"] or used:
                bits.append("evidence attached")
            if any(u["fresh"] == "expired" for u in used):
                bits.append("some of it has expired")
            soon = [u["days"] for u in used if u["fresh"] == "soon"]
            if soon:
                bits.append("a proof expires in %s" % state.plural(min(soon), "day"))
        self.status.text = " · ".join(bits)
        self.status.visible = bool(bits)

    @handle("shelf_pick", "change")
    def shelf_pick_change(self, **event_args):
        if self.shelf_pick.selected_value and state.call("use_evidence", self.shelf_pick.selected_value, self.item["code"], self.item.get("client_id")):
            state.toast("Evidence added. Tick the item yourself when it is done.", "ok")
            self.parent.raise_event("x-changed", key="m-" + self.item["code"])

    def _shelf_off(self, use_id, **event_args):
        if state.call("unuse_evidence", use_id):
            self.parent.raise_event("x-changed", key="m-" + self.item["code"])

    def _show(self):
        self.body.visible = self._open
        self.more.text = "Hide" if self._open else "Details"
        self.box.classes["open"] = self._open

    @handle("more", "click")
    def more_click(self, **event_args):
        self._open = not self._open
        self._show()
        state.set_control_attr(self.more, "aria-expanded", "true" if self._open else "false")
        self.parent.raise_event("x-toggle", code=self.item["code"], open=self._open)

    def _change(self, action, value=None, key=None):
        r = state.call("set_item", self.item["code"], self.item.get("client_id"), action, value)
        if r is not None:
            self.parent.raise_event("x-changed", key=key)
        return r

    @handle("tick", "click")
    def tick_click(self, **event_args):
        self._change("undo" if (self.item["done"] or self.item["na"]) else "done", key="t-" + self.item["code"])

    @handle("verify_button", "click")
    def verify_button_click(self, **event_args):
        if self._change("verify", key="m-" + self.item["code"]) is not None:
            state.toast("Verified", "ok")

    @handle("unverify_button", "click")
    def unverify_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        why = alert(ReasonDialog(title="Remove the verification?", caption="Why",
                                 intro="The item goes back to ticked. The audit log keeps who verified it and when.",
                                 button="Remove verification"), buttons=[], role="app-dialog")
        if why:
            self._change("unverify", why, key="m-" + self.item["code"])

    @handle("na_button", "click")
    def na_button_click(self, **event_args):
        from ...Dialogs.ReasonDialog import ReasonDialog
        why = alert(ReasonDialog(title="This item doesn't apply", caption="Why not",
                                 intro="Not-applicable items leave the count. Auditors ask why, so say it plainly.",
                                 placeholder="We store no audio, so audio retention doesn't apply.",
                                 button="Mark not applicable"), buttons=[], role="app-dialog")
        if why:
            self._change("na", why, key="m-" + self.item["code"])

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        it = self.item
        changed = False
        ev = (self.evidence_box.text or "").strip()
        if ev != (it["evidence"] or ""):
            changed = state.call("set_item", it["code"], it.get("client_id"), "evidence", ev) is not None or changed
        owner = self.owner_box.selected_value or ""
        if owner != (it["owner_id"] or ""):
            changed = state.call("set_item", it["code"], it.get("client_id"), "owner", owner) is not None or changed
        due = self.due_box.date.isoformat() if self.due_box.date else ""
        if due != ((it["due"] or "")[:10]):
            changed = state.call("set_item", it["code"], it.get("client_id"), "due", due) is not None or changed
        if changed:
            state.toast("Saved", "ok")
            self.parent.raise_event("x-changed", key="m-" + it["code"])
        else:
            state.toast("Nothing changed")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("The audit log keeps a record that it existed.", title="Delete this item?",
                   buttons=[("Cancel", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_custom_item", self.item["code"], self.item.get("client_id")) is not None:
                self.parent.raise_event("x-changed", key=None)
