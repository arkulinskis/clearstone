"""A sample workspace: fictional team mates, two fictional clients and realistic progress, so a new visitor sees the
plan half-way done (signed-off checklists, verified items, a client nearing go-live). Rows belong to the visitor's
own sample workspace; the fictional team mates are the demo users (DemoData).

create_example() builds the flagship example, "Medical Advisor": an AI voice and video avatar that answers patients'
questions about their condition and prescribed therapy for pharma patient-support programs, hospitals and health
charities (the profile Clearstone was first shaped by). Every company in it is invented."""
import datetime as dt
import random

import anvil.server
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
    out_of_scope = {r["code"] for r in app_tables.list_state.search(org=org, client=None, applicable=False)}
    for c in LB.GLOBAL:
        share, vshare, _ = PROGRESS.get(c["milestone"], (0, 0, False))
        if c["code"] in out_of_scope:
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
    pharma = app_tables.clients.add_row(org=org, name="Northbridge Pharma (sample)", kind="pharma",
                                        contact="Vendor security office and pharmacovigilance lead",
                                        go_live=dt.date.today() + dt.timedelta(days=45),
                                        notes="Patient support program for an injectable biologic in Crohn's disease. "
                                              "Enrolled patients only, bilingual EN/FR, Canada. Adverse events to the "
                                              "client's safety inbox within one business day. MLR approves every answer.",
                                        archived=False, created=now - dt.timedelta(days=20), is_demo=False)
    hosp = app_tables.clients.add_row(org=org, name="Lakeshore Health Network (sample)", kind="hospital",
                                      contact="Digital health and privacy office", go_live=dt.date.today() + dt.timedelta(days=120),
                                      notes="Pre-visit questions agent for the gastroenterology clinic. Ontario, PHIPA "
                                            "applies: we act as the hospital's electronic service provider.", archived=False,
                                      created=now - dt.timedelta(days=8), is_demo=False)
    for cl, share in ((pharma, 0.55), (hosp, 0.15)):
        for c in LB.CLIENT:
            for it in c["items"]:
                if rnd.random() < share * (1.3 if c["code"] in ("CQ-01", "CL-01") else 0.6):
                    doer = rnd.choice(team)
                    app_tables.item_state.add_row(org=org, client=cl, code=it["code"], list_code=c["code"],
                                                  status="done", done_by=doer, done_by_name=C.name_of(doer),
                                                  done_at=now - dt.timedelta(days=rnd.randint(1, 15)), is_demo=False)
    from . import SampleMore, SampleRoom
    SampleRoom.fill(org, owner, pharma, team)
    SampleMore.fill(org, owner, pharma, team)
    W.log(org, owner, "Loaded sample progress", org["name"],
          "Fictional team mates, two fictional clients and %d ticked items, for exploring." % n)


# ------------------------------------------------------------------ the Medical Advisor example
EXAMPLE_NAME = "Medical Advisor (example)"
EXAMPLE_PRODUCT = ("An AI voice and video avatar that answers patients' questions about their condition and prescribed "
                   "therapy, day and night, in English and French. Sold to pharma patient support programs, hospitals "
                   "and health charities.")
EXAMPLE_PROFILE = {"customers": ["pharma", "providers", "charities"], "users": ["patients"], "does": ["educate", "support"],
                   "data": ["phi", "voice"], "ai": ["genai", "avatar"],
                   "regions": ["Canada", "Quebec", "Ontario", "United States"], "gxp": "unsure", "stage": "pilot"}
EXAMPLE_LATER = {"iso27001"}  # recommended, deliberately left for after SOC 2
EXAMPLE_MET = ["PIPEDA.P1", "PIPEDA.P2", "PIPEDA.P3", "PIPEDA.P7", "LAW25.OFFICER", "LAW25.POLICY", "LAW25.CONSENT",
               "SOC2.CC1", "SOC2.CC2", "SOC2.CC6", "SOC2.CC8", "DEV.USE", "DEV.STATUS", "AI.GOVERN", "AI.MAP",
               "PV.AGREE", "PROMO.CLASS", "WCAG.PERC", "FR.UI", "LLM01", "LLM02"]
EXAMPLE_NOTES = {"DEV.STATUS": "Memo v1.2: education and adherence support from the product monograph only; no triage, "
                               "no dosing. Not a device. Re-check on every new feature.",
                 "PROMO.CLASS": "Patient support behind enrolment; disease awareness for anonymous visitors.",
                 "PV.AGREE": "PV agreement signed with Northbridge: AE forwarded within one business day."}


@anvil.server.callable(require_user=True)
def create_example():
    """A ready-made workspace for exploring: Medical Advisor, profiled, scoped and half-way to its first pharma go-live."""
    from . import Frameworks as F
    me = C.require_user()
    if C.rate_limited("create_org", 8, 3600):
        return C.fail("That's a lot of workspaces in one hour. Try again later.")
    p = F.clean_profile(EXAMPLE_PROFILE)
    p["answered"] = True
    sel = [k for k in F.default_selection(F.suggest(p)) if k not in EXAMPLE_LATER]
    org = app_tables.orgs.add_row(name=EXAMPLE_NAME, product=EXAMPLE_PRODUCT, stack="cloud", regions=p["regions"],
                                  profile=p, frameworks=sel, created=C.now(), created_by=me, is_sample=True,
                                  audit_seq=0, audit_head="", is_demo=False)
    app_tables.members.add_row(org=org, user=me, role="owner", can_approve=True, added=C.now(),
                               added_by_name=C.name_of(me), is_demo=False)
    me["current_org"] = org
    W.log(org, me, "Created the workspace", EXAMPLE_NAME, "The Medical Advisor example: profile, frameworks and sample progress.")
    F.apply_to_plan(org, me, p, sel)
    fill(org, me)
    team = [r["user"] for r in app_tables.members.search(org=org, is_demo=True) if r["can_approve"]] or [me]
    when = C.now() - dt.timedelta(days=5)
    for i, code in enumerate(EXAMPLE_MET):
        who = team[i % len(team)]
        app_tables.req_state.add_row(org=org, code=code, status="met", by=who, by_name=C.name_of(who),
                                     at=when + dt.timedelta(hours=i), note=EXAMPLE_NOTES.get(code, ""), is_demo=False)
    W.log(org, me, "Loaded example requirement status", EXAMPLE_NAME, "%d framework requirements marked met." % len(EXAMPLE_MET))
    return C.ok(ws=W.ws_dict(me))
