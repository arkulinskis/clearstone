from anvil import *

from ._anvil_designer import IntakeQuestionTemplate


class IntakeQuestion(IntakeQuestionTemplate):
    """One intake question with its answers. item = {key, kind, title, hint, options[{key, label, on}]}.
    Keeps the current answer and raises x-changed(key=<question>, value=<list or option key>) on its RepeatingPanel."""

    def __init__(self, **properties):
        super().__init__(**properties)
        q = self.item
        self._multi = q["kind"] == "multi"
        on = [o["key"] for o in q["options"] if o.get("on")]
        self._value = on if self._multi else (on[0] if on else q["options"][0]["key"])
        self.opts.items = [dict(o, kind=q["kind"], group="sc-" + q["key"]) for o in q["options"]]
        self.opts.role = ["sc-opts"] + ([] if self._multi else ["sc-opts-one"])
        self.opts.add_event_handler("x-changed", self._changed)

    def _changed(self, key, on, **event_args):
        if self._multi:
            vals = [k for k in self._value if k != key] + ([key] if on else [])
            order = [o["key"] for o in self.item["options"]]
            self._value = [k for k in order if k in vals]
        else:
            self._value = key
        self.parent.raise_event("x-changed", key=self.item["key"], value=self._value)
