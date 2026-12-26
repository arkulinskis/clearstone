"""Rule changes: a short list the app's admin keeps, each with its source and the day the source was read, shown on the tasks it touches.

No robot watches the law, and the page says so. A workspace marks a change as looked at; that ticks nothing and is written in its audit log."""
import datetime as dt

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Workspace as W
from .changes_data import CHANGES, CHECKED


@tables.in_transaction
def _load():
    """Put the starting entries in once. Keyed, so an entry an admin hid or changed is never brought back."""
    have = {r["key"] for r in app_tables.rule_changes.search() if r["key"]}
    for key, day, title, what, source, url, codes in CHANGES:
        if key not in have:
            app_tables.rule_changes.add_row(key=key, title=title, what=what, source_name=source, source_url=url, changed=dt.date.fromisoformat(day),
                                            checked=dt.date.fromisoformat(CHECKED), codes=codes, live=True, created=C.now(), created_by_name="Clearstone", is_demo=False)
    row = app_tables.app_settings.get(key="changes_loaded")
    if row is None:
        app_tables.app_settings.add_row(key="changes_loaded", value=len(CHANGES))
    else:
        row["value"] = len(CHANGES)


def rows(live=True):
    if C.get_setting("changes_loaded", 0) != len(CHANGES):
        _load()
    q = {"live": True} if live else {}
    return list(app_tables.rule_changes.search(tables.order_by("changed", ascending=False), **q))


def _dict(r, look=None):
    codes = [c for c in (r["codes"] or []) if c in LB.ITEMS]
    return {"id": r.get_id(), "title": r["title"], "what": r["what"] or "", "source": r["source_name"] or "", "url": r["source_url"] or "", "changed": C.iso(r["changed"]),
            "checked": C.iso(r["checked"]), "live": bool(r["live"]), "codes": codes,
            "items": [{"code": c, "title": LB.ITEMS[c][1]["title"], "list_code": LB.ITEMS[c][0]["code"]} for c in codes],
            "looked": bool(look), "looked_by": look["by_name"] if look else "", "looked_at": C.iso(look["at"]) if look else None, "looked_note": (look["note"] or "") if look else ""}


def _looks(org):
    return {r["change"].get_id(): r for r in app_tables.rule_looks.search(org=org) if r["change"] is not None}


def _scope(org):
    """Codes of the global checklists this workspace marked as not applicable."""
    return {r["code"] for r in app_tables.list_state.search(org=org, client=None, applicable=False)}


def open_for(org):
    """Changes that touch a checklist in scope and that nobody here has looked at yet."""
    looks, out_of_scope = _looks(org), _scope(org)
    return [r for r in rows() if r.get_id() not in looks and any(LB.ITEMS[c][0]["code"] not in out_of_scope for c in (r["codes"] or []) if c in LB.ITEMS)]


def for_list(org, code):
    looks = _looks(org)
    return [_dict(r, looks.get(r.get_id())) for r in rows() if any(c.startswith(code + ".") for c in (r["codes"] or []))]


@anvil.server.callable(require_user=True)
def get_changes():
    me, org, m, p = W.ctx()
    looks, out_of_scope = _looks(org), _scope(org)
    out = []
    for r in rows():
        d = _dict(r, looks.get(r.get_id()))
        d["touches"] = any(i["list_code"] not in out_of_scope for i in d["items"])
        d["can_edit"] = p["can_edit"]
        out.append(d)
    return {"ws": W.ws_dict(me), "rows": out}


@anvil.server.callable(require_user=True)
def look_at_change(change_id, note=""):
    me, org, m, p = W.ctx("edit")
    r = C.row_by_id(app_tables.rule_changes, change_id)
    if r is None or not r["live"]:
        return C.fail("That entry isn't on the list any more.")
    if _add_look(org, r, me, C.text(note, 400, multiline=True)):
        W.log(org, me, "Looked at a rule change", r["title"][:120], C.text(note, 200))
    return C.ok()


@tables.in_transaction
def _add_look(org, r, me, note):
    if app_tables.rule_looks.get(org=org, change=r) is not None:
        return False
    app_tables.rule_looks.add_row(org=org, change=r, by_name=C.name_of(me), at=C.now(), note=note, is_demo=False)
    return True


@anvil.server.callable(require_user=True)
def undo_look(change_id):
    me, org, m, p = W.ctx("edit")
    r = C.row_by_id(app_tables.rule_changes, change_id)
    look = app_tables.rule_looks.get(org=org, change=r) if r is not None else None
    if look is not None:
        look.delete()
        W.log(org, me, "Put a rule change back on the list", r["title"][:120])
    return C.ok()


# ------------------------------------------------------------------ admin
@anvil.server.callable(require_user=True)
def admin_changes():
    C.require_admin()
    return {"rows": [_dict(r) for r in rows(live=False)]}


@anvil.server.callable(require_user=True)
def admin_save_change(change_id, vals):
    me = C.require_admin()
    v = vals if isinstance(vals, dict) else {}
    title, what, source, url = C.text(v.get("title"), 160), C.text(v.get("what"), 900, multiline=True), C.text(v.get("source"), 160), C.text(v.get("url"), 600)
    if len(title) < 8 or len(what) < 20:
        return C.fail("Write a title and what it means for a small team.")
    if not url.lower().startswith("https://") or len(source) < 3:
        return C.fail("Every entry needs its source: a name, and a link that starts with https://.")
    codes = [c for c in C.text(v.get("codes"), 600).upper().replace(",", " ").split()]
    wrong = [c for c in codes if c not in LB.ITEMS]
    if wrong or not codes:
        return C.fail("These item codes don't exist: %s." % ", ".join(wrong[:5]) if wrong else "Name at least one item it touches, such as PRIV-01.03.")
    try:
        changed, checked = dt.date.fromisoformat(str(v.get("changed"))[:10]), dt.date.fromisoformat(str(v.get("checked"))[:10])
    except ValueError:
        return C.fail("Pick both dates: when it counts from, and when you read the source.")
    if checked > dt.date.today():
        return C.fail("You can't have read the source in the future.")
    new = {"title": title, "what": what, "source_name": source, "source_url": url, "changed": changed, "checked": checked, "codes": codes, "live": bool(v.get("live", True))}
    r = C.row_by_id(app_tables.rule_changes, change_id) if change_id else None
    if change_id and r is None:
        return C.fail("That entry is gone.")
    if r is not None:
        r.update(**new)
    else:
        r = app_tables.rule_changes.add_row(key="", created=C.now(), created_by_name=C.name_of(me), is_demo=False, **new)
    return C.ok(id=r.get_id())
