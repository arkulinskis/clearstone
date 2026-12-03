"""A sample workspace: fictional team mates, two fictional clients and realistic progress, so a new visitor sees the
plan half-way done (signed-off checklists, verified items, a client nearing go-live). Rows belong to the visitor's
own sample workspace; the fictional team mates are the demo users (DemoData)."""
import datetime as dt
import random

from anvil.tables import app_tables

from . import common as C
from . import DemoData
from . import Library as LB
from . import Workspace as W

# per checklist code prefix: share of items ticked, share of ticked items verified, signed off?
PROGRESS = {"M1": (0.9, 0.7, True), "M2": (0.6, 0.45, False), "M3": (0.45, 0.35, False), "M4": (0.35, 0.2, False),
            "M5": (0.2, 0.1, False), "M6": (0.08, 0.0, False)}
SIGNED = {"GOV-01", "ASSET-01", "IAM-01", "BCK-01"}
EVIDENCE = ["Link: drive/policies/{c}.pdf", "Screenshot in evidence folder, {c}", "Ticket SEC-{n} closed",
            "Runbook page: wiki/runbooks/{c}", "Report attached to ticket QA-{n}"]


def fill(org, owner):
    DemoData.ensure_users()
    team = [u for u in app_tables.users.search(is_demo=True)][:3]
    roles = [("admin", True), ("contributor", True), ("contributor", False)]
    for u, (role, appr) in zip(team, roles):
        if W.member_row(org, u) is None:
            app_tables.members.add_row(org=org, user=u, role=role, can_approve=appr, added=C.now() - dt.timedelta(days=40),
                                       added_by_name=C.name_of(owner), is_demo=True)
    people = team + [owner]
    rnd = random.Random(org.get_id())
    now = C.now()
    n = 0
    for c in LB.GLOBAL:
        share, vshare, _ = PROGRESS.get(c["milestone"], (0, 0, False))
        if c["code"] in ("HIPAA-01", "HIPAA-02"):
            continue
        for i, it in enumerate(c["items"]):
            if rnd.random() >= share:
                if rnd.random() < 0.25:
                    app_tables.item_state.add_row(org=org, client=None, code=it["code"], list_code=c["code"],
                                                  status="open", owner=rnd.choice(people),
                                                  due=dt.date.today() + dt.timedelta(days=rnd.randint(3, 40)),
                                                  is_demo=False)
                continue
            doer = rnd.choice(team)
            when = now - dt.timedelta(days=rnd.randint(2, 35), hours=rnd.randint(0, 9))
            ver = rnd.random() < vshare
            checker = rnd.choice([p for p in people if p != doer])
            n += 1
            app_tables.item_state.add_row(
                org=org, client=None, code=it["code"], list_code=c["code"], status="verified" if ver else "done",
                done_by=doer, done_by_name=C.name_of(doer), done_at=when,
                verified_by=checker if ver else None, verified_by_name=C.name_of(checker) if ver else "",
                verified_at=when + dt.timedelta(days=1) if ver else None,
                evidence=rnd.choice(EVIDENCE).format(c=c["code"].lower(), n=100 + n), is_demo=False)
        if c["code"] in SIGNED:
            signer = team[0]
            app_tables.list_state.add_row(org=org, client=None, code=c["code"], signed_off=True, signed_by=signer,
                                          signed_by_name=C.name_of(signer), signed_at=now - dt.timedelta(days=6),
                                          sign_note="Reviewed with the evidence folder. Remaining items are tracked as follow-ups.",
                                          applicable=True, is_demo=False)
    pharma = app_tables.clients.add_row(org=org, name="Halcyon Therapeutics (sample)", kind="pharma",
                                        contact="Vendor security office", go_live=dt.date.today() + dt.timedelta(days=45),
                                        notes="Patient-support avatar for a migraine therapy. Bilingual EN/FR, Canada only.",
                                        archived=False, created=now - dt.timedelta(days=20), is_demo=False)
    hosp = app_tables.clients.add_row(org=org, name="Riverside Children's Hospital (sample)", kind="hospital",
                                      contact="Digital health team", go_live=dt.date.today() + dt.timedelta(days=120),
                                      notes="Visit-prep agent for families. Ontario, PHIPA applies.", archived=False,
                                      created=now - dt.timedelta(days=8), is_demo=False)
    for cl, share in ((pharma, 0.55), (hosp, 0.15)):
        for c in LB.CLIENT:
            for it in c["items"]:
                if rnd.random() < share * (1.3 if c["code"] in ("CQ-01", "CL-01") else 0.6):
                    doer = rnd.choice(team)
                    app_tables.item_state.add_row(org=org, client=cl, code=it["code"], list_code=c["code"],
                                                  status="done", done_by=doer, done_by_name=C.name_of(doer),
                                                  done_at=now - dt.timedelta(days=rnd.randint(1, 15)), is_demo=False)
    W.log(org, owner, "Loaded sample progress", org["name"],
          "Fictional team mates, two fictional clients and %d ticked items, for exploring." % n)
