"""The Buyer Room pack: Lifetime's one payment, applied to workspaces. An owner's purchase covers every workspace they own, for everybody
in it. While payments are off (no Stripe key) everything is unlocked. What was free before the pack stays free."""
from anvil.tables import app_tables

from . import Lifetime

FREE_ROOMS = 1   # answer rooms open at the same time without the pack


def unlocked(org, user):
    s = Lifetime.settings()
    if not Lifetime.gate_on(s) or bool(org["is_sample"]):
        return True   # example workspaces show everything
    if Lifetime.unlocked(user, s) and (Lifetime.C.is_admin(user) or app_tables.members.get(org=org, user=user, role="owner") is not None):
        return True
    return any(Lifetime.unlocked(m["user"], s) for m in app_tables.members.search(org=org, role="owner") if m["user"] is not None)


def user_unlocked(user):
    """The pack as this person's own (their purchase, or payments are off): the overview of many workspaces and their own name on documents."""
    s = Lifetime.settings()
    return user is not None and (not Lifetime.gate_on(s) or Lifetime.unlocked(user, s))


def info(org, user):
    gate = Lifetime.gate_on()
    return {"gate": gate, "unlocked": unlocked(org, user), "free_rooms": FREE_ROOMS,
            "owner": app_tables.members.get(org=org, user=user, role="owner") is not None}
