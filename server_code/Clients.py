"""Clients of the workspace (a pharma brand, a hospital, a charity). Each client gets its own copy of the four
per-client checklists (CQ-01 questionnaire, CL-01 contracts, CD-01 go-live, CO-01 ongoing ops), and leans on the
global plan for everything else."""
import datetime as dt

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Library as LB
from . import Plan
from . import Workspace as W

KINDS = {"pharma": "Pharma brand", "hospital": "Hospital or clinic", "charity": "Health charity",
         "insurer": "Insurer or payer", "other": "Other"}


def client_dict(cl, scopes, global_roll):
    items, lists = scopes.get(cl.get_id(), ({}, {}))
    sums = [Plan.summarize(c, items, lists) for c in LB.CLIENT]
    r = Plan.roll(sums)
    days = None
    if cl["go_live"]:
        days = (cl["go_live"] - dt.date.today()).days
    return {"id": cl.get_id(), "name": cl["name"], "kind": cl["kind"] or "other",
            "kind_label": KINDS.get(cl["kind"] or "other", "Other"), "contact": cl["contact"] or "",
            "go_live": C.iso(cl["go_live"]), "days": days, "notes": cl["notes"] or "", "archived": bool(cl["archived"]),
            "lists": sums, "roll": r, "global_pct": global_roll["pct"],
            "ready_pct": int(round(0.5 * r["pct"] + 0.5 * global_roll["pct"]))}


def _global_roll(scopes):
    items, lists = scopes.get("", ({}, {}))
    return Plan.roll([Plan.summarize(c, items, lists) for c in LB.GLOBAL])


@anvil.server.callable(require_user=True)
def get_clients(show_archived=False):
    me, org, m, p = W.ctx()
    scopes = Plan.all_states(org)
    g = _global_roll(scopes)
    rows = app_tables.clients.search(tables.order_by("created", ascending=False), org=org)
    out = [client_dict(cl, scopes, g) for cl in rows if show_archived or not cl["archived"]]
    return {"ws": W.ws_dict(me), "clients": out, "kinds": [[v, k] for k, v in KINDS.items()], "global": g}


@anvil.server.callable(require_user=True)
def get_client_page(client_id):
    me, org, m, p = W.ctx()
    cl = Plan.get_client(org, client_id)
    scopes = Plan.all_states(org)
    g = _global_roll(scopes)
    d = client_dict(cl, scopes, g)
    # global checklists the client's questions rely on most
    items, lists = scopes.get("", ({}, {}))
    key = ["SEC-01", "BCK-01", "DR-01", "IR-01", "PRIV-01", "VEND-01", "AI-02", "AI-03", "QC-01", "SOC2-01", "PEN-01"]
    d["foundation"] = [Plan.summarize(LB.BY_CODE[k], items, lists) for k in key if k in LB.BY_CODE]
    return {"ws": W.ws_dict(me), "client": d, "kinds": [[v, k] for k, v in KINDS.items()]}


def _clean(name, kind, contact, go_live, notes):
    name = C.text(name, 80)
    if len(name) < 2:
        return None, "Give the client a name (at least 2 characters)."
    d = None
    if go_live:
        try:
            d = dt.date.fromisoformat(str(go_live)[:10])
        except ValueError:
            return None, "That go-live date doesn't look right."
    return {"name": name, "kind": kind if kind in KINDS else "other", "contact": C.text(contact, 120),
            "go_live": d, "notes": C.text(notes, 1000, multiline=True)}, None


@anvil.server.callable(require_user=True)
def add_client(name, kind="pharma", contact="", go_live=None, notes=""):
    me, org, m, p = W.ctx("manage")
    vals, err = _clean(name, kind, contact, go_live, notes)
    if err:
        return C.fail(err)
    if len(app_tables.clients.search(org=org)) >= 200:
        return C.fail("This workspace has 200 clients already.")
    cl = app_tables.clients.add_row(org=org, created=C.now(), archived=False, is_demo=False, **vals)
    W.log(org, me, "Added a client", vals["name"], "%s. Go-live: %s." % (KINDS[vals["kind"]], vals["go_live"] or "not set"))
    return C.ok(id=cl.get_id())


@anvil.server.callable(require_user=True)
def update_client(client_id, name, kind, contact, go_live, notes, archived=False):
    me, org, m, p = W.ctx("manage")
    cl = Plan.get_client(org, client_id)
    vals, err = _clean(name, kind, contact, go_live, notes)
    if err:
        return C.fail(err)
    was = bool(cl["archived"])
    cl.update(archived=bool(archived), **vals)
    W.log(org, me, "Archived a client" if archived and not was else "Updated a client", vals["name"],
          "Go-live: %s." % (vals["go_live"] or "not set"))
    return C.ok()
