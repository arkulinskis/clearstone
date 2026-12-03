# Clearstone checklist library — shared spec (all researchers read this)

Clearstone is a compliance + QA + process app for software moving from MVP to production.
First customer profile: a Canadian health-AI company (AI avatar agents that talk to patients for health charities,
hospitals and pharma brands; runs on AWS Canada; SOC 2 Type 2 "in progress"). Assume worst case: patients may type or
speak personal health information; users in Canada (Québec, Ontario) and possibly the US. Pharma clients ask mainly:
"Is our data secure?" and "What happens if you crash / go down / lose data?"

Wording rules: checklist terms (Milestone -> Checklist -> Item). Plain, direct English. No em dashes or en dashes.
Items are concrete actions a small team (3-15 people) can complete, NOT vague goals. Very detailed.

## Fixed checklist codes (use EXACTLY these; cross-references must match)

M1 Foundations
- GOV-01 Ownership, roles and policy set
- ASSET-01 System inventory and data map
- IAM-01 Identity and access management
- SDLC-01 Source control and change management
- HR-01 People security and training
M2 Secure and recoverable
- SEC-01 Encryption and key management
- SEC-02 Cloud infrastructure and network hardening
- SEC-03 Application security
- LOG-01 Logging, monitoring and alerting
- BCK-01 Backups and restore testing
- DR-01 Disaster recovery and business continuity
- IR-01 Incident response and breach notification
M3 Quality system (QA and QC)
- QA-01 Test strategy and automation
- QA-02 Environments and release management
- QA-03 Performance, load and reliability testing
- QA-04 Accessibility and language (WCAG 2.2 AA, French for Québec)
- QC-01 Release verification and sign-off
- QC-02 Defects, root cause and CAPA
- QC-03 Content and clinical accuracy review
M4 Privacy and health data
- PRIV-01 Canadian privacy: PIPEDA and Québec Law 25
- PRIV-02 Provincial health information laws (PHIPA and others)
- HIPAA-01 HIPAA Security Rule safeguards
- HIPAA-02 HIPAA Privacy and Breach Notification rules
- VEND-01 Vendor and subprocessor management
M5 AI agent safety
- AI-01 AI governance and model risk
- AI-02 Safety guardrails and human escalation
- AI-03 Adverse event and product complaint capture
- AI-04 AI evaluation, red teaming and monitoring
M6 Audit and enterprise ready
- SOC2-01 SOC 2 Type I readiness
- SOC2-02 SOC 2 Type II observation period
- PEN-01 Independent penetration test
- TRUST-01 Trust center and questionnaire answer pack
Per-client templates (copied for each client)
- CQ-01 Client security questionnaire
- CL-01 Client contracts and legal
- CD-01 Client deployment and go-live plan
- CO-01 Client ongoing operations

## Output format (one JSON file per researcher, UTF-8, valid JSON)

{
  "checklists": [
    {
      "code": "BCK-01",
      "milestone": "M2",
      "title": "Backups and restore testing",
      "summary": "1-2 sentences: why this matters, in words a pharma buyer understands.",
      "frameworks": ["SOC 2", "HIPAA", "Law 25"],
      "items": [
        {
          "code": "BCK-01.01",
          "title": "Imperative, max 90 chars",
          "detail": "What to do and how, 1-3 sentences, specific (tools/settings/numbers where useful).",
          "done_when": "Acceptance criterion an approver can verify.",
          "evidence": "What to attach or link as proof.",
          "kind": "do | qa | qc | policy",
          "effort": "S | M | L",
          "refs": ["SOC 2 A1.2", "HIPAA 164.308(a)(7)(ii)(A)"]
        }
      ]
    }
  ],
  "sources": [ {"title": "...", "url": "...", "used_for": "..."} ]
}

kind: do = build/configure work; qa = testing activity; qc = independent check/verification by a second person;
policy = written policy/procedure/agreement.
refs: only cite section numbers you have verified are real (SOC 2 TSC 2017 w/ 2022 points of focus: CC1-CC9, A1, C1, PI1, P;
HIPAA 45 CFR 164.3xx/4xx; Law 25 = Act respecting the protection of personal information in the private sector as
amended, cite sections like "s. 3.3"; PIPEDA Schedule 1 principles 4.1-4.10; PHIPA sections). If unsure of the number,
cite just the framework name. Never invent citations.
8 to 14 items per checklist. Aim for items that a real auditor or pharma security reviewer would expect.
Verify facts with web research (official sources: AICPA, HHS, CAI Québec, OPC Canada, IPC Ontario, NIST, Health
Canada, FDA, ICH). Note anything time-sensitive (e.g. the HIPAA Security Rule NPRM status as of late 2026).
