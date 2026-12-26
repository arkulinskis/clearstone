"""The rest of a sample workspace: a trust page, a privacy assessment, policy answers and a buyer's date. Everything in it is invented and every
document made from it says "Example"."""
import datetime as dt
import secrets as pysecrets

from anvil.tables import app_tables

from . import common as C
from . import Deals
from . import Docs as D
from . import Trust

FACTS = [("officer_name", "", "Priya Natarajan"), ("officer_title", "en", "Privacy officer"), ("officer_title", "fr", "Responsable de la vie privée"), ("officer_contact", "", "privacy@example.com"),
         ("product", "en", "a patient support app"), ("info_kinds", "en", "Name, email address, enrolment number, and the questions people ask in the app."),
         ("purposes", "en", "Answering questions about a treatment, passing on side effects, and keeping the service working."),
         ("where", "en", "In two data centres in Canada, one of them in Québec."), ("protection", "en", "Encryption in transit and at rest, sign-in with a second factor, and a log of who opened what."),
         ("signin", "en", "Single sign-on with a second factor, for everyone."), ("access_review", "en", "Every three months.")]
TRUST = [("practice", "done", "Data is encrypted", "In transit with TLS 1.2 or higher, and at rest with AES-256.", "SEC-01", True),
         ("practice", "done", "Everyone signs in with a second factor", "Single sign-on for all staff. Access is reviewed every three months.", "IAM-01", True),
         ("practice", "done", "Backups are tested", "Every hour to a second Canadian region, with a full restore each quarter.", "BCK-01", True),
         ("practice", "underway", "Preparing for a SOC 2 audit", "We are putting the controls in place. We have no report yet.", "SOC2-01", True),
         ("document", "request", "Penetration test summary", "Done by an outside firm in March. Tell us who you are and we send it.", "", True),
         ("practice", "underway", "Recovery drills", "The first full drill is planned for next quarter.", "DR-01", False)]
PIA = {"personal": "yes", "trigger": ["system", "outside"], "what": "An assistant answers questions from patients enrolled in a support program, in writing and by voice, in English and French.",
       "goal": "Patients get a clear answer at any hour and stop a treatment less often because of a doubt.", "link": "The assistant has to know the treatment and the earlier questions to answer safely.",
       "less": "We looked at a list of common questions without sign-in. It could not pass on a side effect, so patients would have had to call.",
       "gain": "Faster answers and safer follow-up. In exchange, a program sees their questions for 12 months.", "scope": "The app, its hosting and its AI vendor. The call centre has its own assessment.",
       "holder": "Medical Advisor (example)", "officer": "Priya Natarajan, Privacy officer", "asked": "At the first design meeting, then before each release",
       "advice": "Ask for consent for voice apart from text.", "team": "Product, security, a nurse and two patients.", "who": ["patients"], "kinds": ["identity", "health", "bio", "record"],
       "why_each": "Name and enrolment number to open the right file. Health questions to answer them. Voice only for people who choose to speak.", "sensitive": "yes",
       "volume": "About 900 patients, 10 conversations each a year", "collect": "Patients type or speak in the app. A short notice explains why, and voice has its own choice.",
       "use": "An AI model drafts the answer from approved texts. No decision about care is automated.", "access": "Two support nurses and one engineer on call. Every look is logged.",
       "share": "The hosting company and the AI vendor. The vendor keeps nothing.", "where": "Canada for storage. The AI vendor processes the text in the United States.",
       "keep": "12 months after the last conversation, so the program can answer a complaint.", "end": "Automatic deletion, checked every quarter.",
       "leaves": "yes", "o_where": "The text of a question goes to the AI vendor in the United States and comes back in seconds.", "o_sens": "Health questions without the name. Used only to write the answer.",
       "o_guard": "Contract with no retention and no training, encryption in transit, names removed before sending.", "o_law": "No federal privacy law covers it the way Québec's does. The contract fills the gap.",
       "o_deal": "yes", "o_enough": "yes", "balance": "Yes. The names stay in Canada and nothing is kept abroad.", "decision": "change", "left": "The program director accepts them, because a nurse reviews every flagged answer."}
DUTIES = {"d_need": "met", "d_tell": "met", "d_track": "na", "d_default": "met", "d_consent": "met", "d_auto": "na", "d_safe": "met", "d_access": "met", "d_vendor": "met", "d_rights": "partly", "d_end": "met",
          "d_incident": "met"}
RISKS = [("share", "The AI vendor keeps the questions or trains on them", "Patients lose control over what they told us in confidence", 4, 2, "No-retention contract, names removed first, yearly check", 4, 1),
         ("use", "An answer about a treatment is wrong", "Someone stops or changes a treatment", 4, 2, "Only approved texts, a nurse reads flagged answers", 3, 1),
         ("keep", "Someone outside gets into the database", "Health facts become known", 4, 2, "Encryption, second factor, alerts, a tested response plan", 4, 1)]


def fill(org, owner, client, team):
    now, today = C.now(), dt.date.today()
    boss = team[0] if team else owner
    pg = app_tables.trust_pages.add_row(org=org, token=pysecrets.token_urlsafe(12), live=True, intro="We make a patient support app. This page says what is in place today and what is still under way.", updated=now, is_demo=False)
    for n, (kind, status, title, detail, code, public) in enumerate(TRUST, 1):
        e = next(iter(app_tables.evidence.search(org=org, title="Penetration test report, March")), None) if kind == "document" else None
        r = app_tables.trust_items.add_row(org=org, seq=n, kind=kind, status=status, title=title, detail=detail, evidence=e, list_code=code, shown=None, published_by_name="", updated=now,
                                           updated_by_name=C.name_of(owner), is_demo=False)
        if public:
            r.update(shown=Trust._copy(r), published_at=now - dt.timedelta(days=9), published_by_name=C.name_of(boss))
        if kind == "document":
            app_tables.trust_requests.add_row(org=org, item=r, name="Alex Example", company="Lakeshore Health Network (sample)", why="Our security office reads the last test before a pilot.",
                                              token=pysecrets.token_urlsafe(20), status="open", reply="", link="", until=None, created=now - dt.timedelta(days=1), decided_by_name="", is_demo=False)
    for key, lang, value in FACTS:
        app_tables.policy_facts.add_row(org=org, key=key, lang=lang, value=value, updated=now, updated_by_name=C.name_of(boss), is_demo=False)
    answers = dict(PIA, holder=org["name"], **{k: {"v": v, "note": "Copies of the data are made by hand for now." if v == "partly" else ""} for k, v in DUTIES.items()})
    risks = [{"id": "s%d" % i, "n": 1, "phase": p, "what": w, "effect": x, "sev": s, "lik": q, "measure": m, "sev2": s2, "lik2": q2, "keeper": "Security lead"}
             for i, (p, w, x, s, q, m, s2, q2) in enumerate(RISKS)]
    actions = [{"id": "a1", "n": 1, "what": "Let patients download their conversations themselves", "who": "Product lead", "by": (today + dt.timedelta(days=60)).isoformat(), "done": False}]
    when = now - dt.timedelta(days=20)
    a = app_tables.assessments.add_row(org=org, client=client, title="Patient assistant", lang="en", answers=answers, risks=risks, actions=actions, status="approved", version=1, rev=1,
                                       approved_name="Priya Natarajan", approved_title="Privacy officer", approved_at=when, approved_by=boss, next_review=today + dt.timedelta(days=345), archived=False,
                                       created=when - dt.timedelta(days=12), created_by_name=C.name_of(boss), updated=when, updated_by_name=C.name_of(boss), is_demo=False)
    D.keep_version(org, "pia", a.get_id(), 1, a["title"], "en", {"answers": answers, "risks": risks, "actions": actions, "org": org["name"], "client": client["name"],
                                                                "next": a["next_review"].isoformat()}, "Priya Natarajan", "Privacy officer", "", boss)
    asked = ["Proof that you test your backups", "Your last penetration test", "Who your subprocessors are", "Your incident response plan"]
    qx, lx = Deals._index()
    app_tables.deals.add_row(org=org, client=client, buyer=client["name"], due=today + dt.timedelta(days=21), asked=[Deals._match(x, qx, lx) for x in asked], done=False,
                             created=now - dt.timedelta(days=3), created_by_name=C.name_of(owner), updated=now, is_demo=False)
    return pg
