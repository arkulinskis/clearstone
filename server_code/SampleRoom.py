"""The evidence shelf, approved answers and one answer room for a sample workspace. Everything in it is invented."""
import datetime as dt
import secrets as pysecrets

from anvil.tables import app_tables

from . import common as C
from . import Library as LB

# title, kind, made n days ago, expires in n days (None = never), clients may see it, global items it proves, items on the pharma client
EVIDENCE = [
    ("Penetration test report, March", "report", 240, 125, True, ["PEN-01.01", "PEN-01.02"], ["CQ-01.03"]),
    ("Access review, last quarter", "record", 75, 16, False, ["IAM-01.01", "SOC2-02.03"], ["CO-01.03"]),
    ("Backup restore test, signed", "record", 110, -6, True, ["BCK-01.01", "DR-01.02"], ["CQ-01.03"]),
    ("Information security policy v2.1", "policy", 150, 215, True, ["GOV-01.02", "ISMS-01.02"], ["CQ-01.03"]),
    ("Subprocessor register", "record", 30, 150, True, ["VEND-01.01", "ASSET-01.01"], ["CL-01.02"]),
    ("Encryption settings screenshot", "screenshot", 60, 120, False, ["SEC-01.01", "SEC-01.02"], []),
    ("Privacy impact assessment, Québec", "report", 90, None, False, ["PRIV-01.03"], ["CL-01.02"]),
    ("Staff security training record", "record", 40, 325, False, ["HR-01.03"], []),
]
# buyer question, answer, approved?
ANSWERS = [
    ("Q-02", "We run in two Canadian zones and keep backups in a second region. Our targets are 4 hours to be back (RTO) and at most 1 hour of lost data (RPO). We test a full restore every quarter.", True),
    ("Q-03", "All data is encrypted in transit with TLS 1.2 or higher and at rest with AES-256. Keys are kept in our cloud provider's key service, rotate every year, and only two named engineers can manage them.", True),
    ("Q-05", "An independent firm tested the product in March. There were no critical findings. Both high findings were fixed and retested within three weeks. We can share the summary under NDA.", True),
    ("Q-07", "Yes. We support SSO through SAML and OpenID Connect, and MFA is required for every administrator and for all of our own staff.", True),
    ("Q-15", "Backups run every hour and are copied to a second Canadian region. We restore one in full every quarter and keep the signed record.", True),
    ("Q-19", "Patient conversations are stored and processed in Canada. Our subprocessor register lists every company involved, what it does and where.", True),
    ("Q-27", "No. Our contracts with AI vendors rule out training on your data and require zero retention.", True),
    ("Q-43", "We keep a register of every subprocessor, rate each one by risk, and tell clients 30 days before we add one.", False),
]
# section, question in the client's words, library answer used (or ""), own answer, approved?, evidence titles
ROOM = [
    ("Hosting and data", "In which country is patient data stored and processed?", "Q-19", "", True, ["Subprocessor register"]),
    ("Hosting and data", "Is data encrypted at rest and in transit?", "Q-03", "", True, ["Information security policy v2.1"]),
    ("Hosting and data", "Is our data used to train AI models?", "Q-27", "", True, []),
    ("Access", "Do you enforce multi-factor authentication for all staff?", "Q-07", "", True, ["Information security policy v2.1"]),
    ("Continuity", "Describe your backup schedule and your last restore test.", "Q-15", "", True, ["Backup restore test, signed"]),
    ("Continuity", "What are your RTO and RPO?", "Q-02", "", True, []),
    ("Assurance", "When was your last independent penetration test?", "Q-05", "", True, ["Penetration test report, March"]),
    ("Assurance", "Do you hold cyber insurance, and for what amount?", "", "Yes, CAD 5 million, renewed every January. We can send the certificate.", False, []),
    ("Assurance", "How do you assess your subprocessors?", "", "", False, []),
]
ASKED = "Who do we call on a weekend if the service stops working?"


def fill(org, owner, client, team):
    now, today = C.now(), dt.date.today()
    writer, approver = (team + [owner])[-2], (team + [owner])[0]
    ids = {}
    for title, kind, made, left, share, codes, client_codes in EVIDENCE:
        e = app_tables.evidence.add_row(
            org=org, title=title, kind=kind, link="", note="Example entry. A real one holds a link to the file in your own drive.",
            owner=approver, issued=today - dt.timedelta(days=made), expires=today + dt.timedelta(days=left) if left is not None else None,
            share=share, archived=False, created=now - dt.timedelta(days=min(made, 30)), created_by_name=C.name_of(writer), updated=now, is_demo=False)
        ids[title] = e.get_id()
        for cl, some in ((None, codes), (client, client_codes)):
            for code in some:
                if code in LB.ITEMS:
                    app_tables.evidence_use.add_row(org=org, evidence=e, client=cl, code=code, list_code=LB.ITEMS[code][0]["code"],
                                                    added=now, added_by_name=C.name_of(writer), is_demo=False)
    when, texts = now - dt.timedelta(days=9), {}
    for i, (code, text, approved) in enumerate(ANSWERS):
        texts[code] = text
        app_tables.answers.add_row(
            org=org, code=code, text=text, updated=when - dt.timedelta(days=1), updated_by_name=C.name_of(writer),
            approved_text=text if approved else "", approved_by=approver if approved else None,
            approved_by_name=C.name_of(approver) if approved else "", approved_at=when if approved else None,
            review_by=today + dt.timedelta(days=-4 if i == 0 else 170 + 9 * i) if approved else None, is_demo=False)
    room = app_tables.rooms.add_row(
        org=org, client=client, token=pysecrets.token_urlsafe(18), title="Security answers for Northbridge Pharma (sample)",
        intro="These are our answers to your vendor questionnaire. Each one was read and approved by a named person on our team. Ask a follow-up at the end of the page.",
        live=True, expires=today + dt.timedelta(days=60), code_hash="", code_fails=0, created=now - dt.timedelta(days=7),
        created_by_name=C.name_of(owner), opens=3, last_open=now - dt.timedelta(days=1), is_demo=False)
    rows = ROOM + [("Asked in this room", ASKED, "", "", False, [])]
    for n, (section, question, source, own, approved, proof) in enumerate(rows, 1):
        text = texts.get(source, "") or own
        app_tables.room_rows.add_row(
            org=org, room=room, seq=n, section=section, question=question, source=source, answer=text,
            status="approved" if approved else "draft" if text else "open", approved_text=text if approved else "",
            approved_by=approver if approved else None, approved_by_name=C.name_of(approver) if approved else "",
            approved_at=now - dt.timedelta(days=6) if approved else None, evidence=[ids[t] for t in proof],
            from_buyer=question == ASKED, updated=now - dt.timedelta(days=6), updated_by_name=C.name_of(writer), is_demo=False)
