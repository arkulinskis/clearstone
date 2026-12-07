"""The framework catalogue: SOC 2, ISO 27001, HIPAA, Law 25 ... each with the requirements a workspace ticks.

Hand-written data (Frameworks.py has the logic). Each requirement lists the plan checklists that produce its
evidence (`lists`), so a requirement shows how far the plan behind it has come. A requirement's own tick
("met") is independent of those checklists, like a checklist sign-off is independent of its item ticks.
Requirement codes are stored in req_state rows: never renumber one; add new codes instead.

Fields: key, name, short (chip text), kind, body (who issues it), what (plain summary), asks (who asks for it),
proof (what a buyer gets), time (typical effort, hedged), reqs [{code, title, ask, lists}].
Tiers and reasons come from Frameworks.suggest(profile). Wording rule: no em or en dashes.
"""

FRAMEWORKS: list = [
    {
        "key": "soc2", "name": "SOC 2", "short": "SOC 2", "kind": "Attestation report",
        "body": "AICPA Trust Services Criteria, audited by an independent CPA firm",
        "what": "A CPA firm tests your security controls against the Trust Services Criteria and writes a report your "
                "clients can read under NDA. Type I checks the design on one date; Type II checks that the controls "
                "worked over a period, usually 3 to 12 months. Security is required; Availability, Confidentiality, "
                "Processing Integrity and Privacy are optional categories you choose.",
        "asks": "Vendor security teams at pharma companies, hospitals and insurers in North America",
        "proof": "A SOC 2 Type II report (under NDA) and a bridge letter between reports",
        "time": "Typically 3 to 6 months to Type I readiness, then a 3 to 12 month Type II window",
        "reqs": [
            {"code": "SOC2.CC1", "title": "CC1 Control environment", "ask": "Leadership oversight, a code of conduct, clear roles, hiring checks and accountability for security.", "lists": ["GOV-01", "HR-01"]},
            {"code": "SOC2.CC2", "title": "CC2 Communication and information", "ask": "Policies are written and shared; clients and staff know how to report problems; system descriptions are current.", "lists": ["GOV-01", "TRUST-01", "ASSET-01"]},
            {"code": "SOC2.CC3", "title": "CC3 Risk assessment", "ask": "A yearly risk assessment that covers fraud, change and vendors, with owners for each risk.", "lists": ["GOV-01", "VEND-01"]},
            {"code": "SOC2.CC4", "title": "CC4 Monitoring activities", "ask": "You check that controls keep working (reviews, internal audits) and fix gaps you find.", "lists": ["LOG-01", "QC-02"]},
            {"code": "SOC2.CC5", "title": "CC5 Control activities", "ask": "Controls are chosen for the risks, built into policies and procedures, and technology controls are in place.", "lists": ["GOV-01", "SDLC-01"]},
            {"code": "SOC2.CC6", "title": "CC6 Logical and physical access", "ask": "Least privilege, MFA, access reviews, offboarding, encryption and protection against outside threats.", "lists": ["IAM-01", "SEC-01", "SEC-02"]},
            {"code": "SOC2.CC7", "title": "CC7 System operations", "ask": "Detect vulnerabilities and security events, respond to incidents and recover.", "lists": ["LOG-01", "IR-01", "SEC-03", "PEN-01"]},
            {"code": "SOC2.CC8", "title": "CC8 Change management", "ask": "Every change to infrastructure, code and configuration is authorised, tested, approved and recorded.", "lists": ["SDLC-01", "QA-02", "QC-01"]},
            {"code": "SOC2.CC9", "title": "CC9 Risk mitigation and vendors", "ask": "Business disruption risks are planned for and vendors are assessed and monitored.", "lists": ["VEND-01", "DR-01"]},
            {"code": "SOC2.A1", "title": "A1 Availability", "ask": "Capacity is planned, backups and recovery are tested, and recovery objectives are met.", "lists": ["BCK-01", "DR-01", "QA-03"]},
            {"code": "SOC2.C1", "title": "C1 Confidentiality", "ask": "Confidential client information is identified, protected and disposed of on schedule.", "lists": ["ASSET-01", "SEC-01", "PRIV-01"]},
            {"code": "SOC2.PI1", "title": "PI1 Processing integrity", "ask": "Processing is complete, accurate and timely (for an AI agent: answers come from approved sources).", "lists": ["QA-01", "AI-04", "QC-03"]},
            {"code": "SOC2.P", "title": "P1 to P8 Privacy", "ask": "Notice, choice and consent, collection, use and retention, access, disclosure, quality and monitoring of personal information.", "lists": ["PRIV-01", "PRIV-02"]},
            {"code": "SOC2.TYPE1", "title": "Type I report issued", "ask": "An auditor confirms the controls are designed well on a given date.", "lists": ["SOC2-01"]},
            {"code": "SOC2.TYPE2", "title": "Type II observation period complete", "ask": "An auditor confirms the controls operated over the period, with no unresolved exceptions.", "lists": ["SOC2-02"]},
        ],
    },
    {
        "key": "iso27001", "name": "ISO/IEC 27001:2022", "short": "ISO 27001", "kind": "Certification",
        "body": "ISO and IEC; certified by an accredited certification body",
        "what": "An information security management system (ISMS) certified against the international standard: "
                "a scope, a risk assessment, a Statement of Applicability for the 93 Annex A controls, internal "
                "audit and management review. The certificate lasts three years with yearly surveillance audits.",
        "asks": "Global pharma companies, especially European headquarters and affiliates",
        "proof": "An ISO/IEC 27001 certificate from an accredited body, plus the Statement of Applicability on request",
        "time": "Typically 4 to 9 months for a small team; most SOC 2 evidence can be reused",
        "reqs": [
            {"code": "ISO27.C4", "title": "Clause 4 Context and scope", "ask": "Know the issues and interested parties, and define the ISMS scope.", "lists": ["ISMS-01", "ASSET-01"]},
            {"code": "ISO27.C5", "title": "Clause 5 Leadership", "ask": "Top management commits, signs the policy and assigns roles.", "lists": ["ISMS-01", "GOV-01"]},
            {"code": "ISO27.C6", "title": "Clause 6 Planning: risk assessment, treatment and SoA", "ask": "A repeatable risk method, a treatment plan and a Statement of Applicability.", "lists": ["ISMS-01"]},
            {"code": "ISO27.C7", "title": "Clause 7 Support", "ask": "Resources, competence, awareness, communication and document control.", "lists": ["ISMS-01", "HR-01"]},
            {"code": "ISO27.C8", "title": "Clause 8 Operation", "ask": "Run the planned controls and repeat risk assessments when things change.", "lists": ["ISMS-01", "SDLC-01"]},
            {"code": "ISO27.C9", "title": "Clause 9 Performance evaluation", "ask": "Monitor and measure, run internal audits and hold management reviews.", "lists": ["ISMS-01", "LOG-01"]},
            {"code": "ISO27.C10", "title": "Clause 10 Improvement", "ask": "Fix nonconformities with corrective action and keep improving.", "lists": ["ISMS-01", "QC-02"]},
            {"code": "ISO27.A5", "title": "Annex A.5 Organizational controls (37)", "ask": "Policies, roles, asset inventory, access rules, supplier security, incident management, continuity, legal requirements.", "lists": ["GOV-01", "ASSET-01", "VEND-01", "IR-01", "DR-01"]},
            {"code": "ISO27.A6", "title": "Annex A.6 People controls (8)", "ask": "Screening, terms of employment, awareness training, disciplinary process, remote working, event reporting.", "lists": ["HR-01"]},
            {"code": "ISO27.A7", "title": "Annex A.7 Physical controls (14)", "ask": "Secure areas, equipment and media. Mostly inherited from your cloud provider; laptops and offices remain yours.", "lists": ["SEC-02", "HR-01"]},
            {"code": "ISO27.A8", "title": "Annex A.8 Technological controls (34)", "ask": "Endpoint, access, cryptography, logging, monitoring, secure development, testing, backup, network security.", "lists": ["IAM-01", "SEC-01", "SEC-02", "SEC-03", "LOG-01", "BCK-01", "SDLC-01"]},
            {"code": "ISO27.CERT", "title": "Certificate issued (Stage 1 and Stage 2 passed)", "ask": "An accredited body has audited the ISMS and issued the certificate.", "lists": ["ISMS-01"]},
        ],
    },
    {
        "key": "hipaa", "name": "HIPAA (Security, Privacy and Breach Notification Rules)", "short": "HIPAA", "kind": "US federal law",
        "body": "US Department of Health and Human Services, Office for Civil Rights",
        "what": "Applies to US covered entities (providers, health plans, clearinghouses) and to their business "
                "associates: vendors who create, receive, keep or send protected health information for them. "
                "A business associate signs a BAA and must meet the Security Rule and breach duties directly.",
        "asks": "US hospitals, clinics and health plans; pharma hub services that receive data from US pharmacies and providers",
        "proof": "A signed BAA, a current HIPAA risk analysis and, often, a SOC 2 report that maps to HIPAA",
        "time": "Typically 2 to 4 months on top of SOC 2 work",
        "reqs": [
            {"code": "HIPAA.ADMIN", "title": "164.308 Administrative safeguards", "ask": "Risk analysis and risk management, a security official, workforce training, access management, incident procedures, contingency plan, evaluation.", "lists": ["HIPAA-01", "GOV-01", "HR-01", "DR-01"]},
            {"code": "HIPAA.PHYS", "title": "164.310 Physical safeguards", "ask": "Facility access, workstation use and security, device and media controls.", "lists": ["HIPAA-01", "SEC-02"]},
            {"code": "HIPAA.TECH", "title": "164.312 Technical safeguards", "ask": "Unique user IDs, emergency access, automatic logoff, encryption, audit controls, integrity, authentication, transmission security.", "lists": ["HIPAA-01", "IAM-01", "SEC-01", "LOG-01"]},
            {"code": "HIPAA.BAA", "title": "164.314 and 164.504(e) Business associate agreements", "ask": "A BAA with each covered entity client and with each subcontractor that touches PHI (cloud, AI and voice vendors).", "lists": ["HIPAA-02", "VEND-01", "CL-01"]},
            {"code": "HIPAA.DOCS", "title": "164.316 Policies and documentation", "ask": "Written policies and records of required actions, kept for six years and reviewed.", "lists": ["HIPAA-01", "GOV-01"]},
            {"code": "HIPAA.MIN", "title": "Privacy Rule: minimum necessary and permitted uses", "ask": "Use and disclose only the PHI the contract allows, and only the minimum needed.", "lists": ["HIPAA-02", "PRIV-01"]},
            {"code": "HIPAA.BREACH", "title": "164.400 to 164.414 Breach notification", "ask": "Tell the covered entity of a breach without unreasonable delay and no later than 60 days after discovery.", "lists": ["HIPAA-02", "IR-01"]},
        ],
    },
    {
        "key": "pipeda", "name": "PIPEDA", "short": "PIPEDA", "kind": "Canadian federal law",
        "body": "Office of the Privacy Commissioner of Canada",
        "what": "Canada's federal private sector privacy law, built on ten fair information principles. It covers "
                "commercial activity in provinces without a substantially similar law and data crossing provincial "
                "or national borders. Breaches with a real risk of significant harm must be reported.",
        "asks": "Every Canadian client; it is the baseline Canadian privacy answer",
        "proof": "Privacy policy, privacy officer, breach records and a privacy impact assessment",
        "time": "Typically 1 to 2 months for a small product",
        "reqs": [
            {"code": "PIPEDA.P1", "title": "Principle 1 Accountability", "ask": "Name a person responsible and have written privacy policies and practices.", "lists": ["PRIV-01", "GOV-01"]},
            {"code": "PIPEDA.P2", "title": "Principle 2 Identifying purposes", "ask": "Say why you collect personal information before or when you collect it.", "lists": ["PRIV-01"]},
            {"code": "PIPEDA.P3", "title": "Principle 3 Consent", "ask": "Meaningful consent, express for sensitive information such as health data.", "lists": ["PRIV-01"]},
            {"code": "PIPEDA.P4", "title": "Principles 4 and 5 Limit collection, use, disclosure and retention", "ask": "Collect only what you need, use it only for the stated purpose, delete it on schedule.", "lists": ["PRIV-01", "ASSET-01"]},
            {"code": "PIPEDA.P6", "title": "Principle 6 Accuracy", "ask": "Keep personal information accurate for its purpose.", "lists": ["PRIV-01"]},
            {"code": "PIPEDA.P7", "title": "Principle 7 Safeguards", "ask": "Security proportionate to sensitivity: health data needs the strongest.", "lists": ["SEC-01", "IAM-01", "LOG-01"]},
            {"code": "PIPEDA.P8", "title": "Principles 8 to 10 Openness, access and challenging compliance", "ask": "Publish your practices, give people access to their data and handle complaints.", "lists": ["PRIV-01", "TRUST-01"]},
            {"code": "PIPEDA.BREACH", "title": "Breach of security safeguards (s. 10.1)", "ask": "Report breaches with a real risk of significant harm to the Commissioner and people affected, and keep a record of every breach for 24 months.", "lists": ["IR-01", "PRIV-01"]},
        ],
    },
    {
        "key": "law25", "name": "Québec Law 25 (private sector privacy act)", "short": "Law 25", "kind": "Québec law",
        "body": "Commission d'accès à l'information du Québec",
        "what": "Québec's modernised privacy law, the strictest in Canada, fully in force since September 2024. It "
                "requires a published privacy officer and governance policy, privacy impact assessments, an incident "
                "register, privacy by default, and a PIA before personal information leaves Québec. Fines reach "
                "CAD 25 million or 4% of worldwide turnover.",
        "asks": "Every client with users in Québec, and Québec health charities and hospitals in particular",
        "proof": "Published privacy officer and policy, PIA for each system and for transfers outside Québec, incident register",
        "time": "Typically 1 to 3 months alongside PIPEDA work",
        "reqs": [
            {"code": "LAW25.OFFICER", "title": "Person in charge of personal information (s. 3.1)", "ask": "Delegate the role in writing and publish the title and contact on your website.", "lists": ["PRIV-01", "GOV-01"]},
            {"code": "LAW25.POLICY", "title": "Governance policies published (s. 3.2)", "ask": "Rules for handling personal information, roles, retention and complaints, published in plain language.", "lists": ["PRIV-01"]},
            {"code": "LAW25.PIA", "title": "Privacy impact assessments (s. 3.3)", "ask": "A PIA for any project to acquire, develop or overhaul a system that handles personal information.", "lists": ["PRIV-01"]},
            {"code": "LAW25.TRANSFER", "title": "Transfers outside Québec (s. 17)", "ask": "A PIA and a written agreement before data goes to cloud, AI or voice vendors outside Québec.", "lists": ["PRIV-01", "VEND-01"]},
            {"code": "LAW25.INCIDENT", "title": "Confidentiality incidents (ss. 3.5 to 3.8)", "ask": "Keep an incident register; tell the Commission and the people affected when there is a risk of serious injury.", "lists": ["IR-01", "PRIV-01"]},
            {"code": "LAW25.DEFAULT", "title": "Privacy by default and profiling notice (ss. 8.1, 9.1)", "ask": "The most private settings by default; tell people about technology that identifies, locates or profiles them.", "lists": ["PRIV-01", "AI-01"]},
            {"code": "LAW25.CONSENT", "title": "Express consent for sensitive information", "ask": "Health information needs express consent, asked separately and in clear terms.", "lists": ["PRIV-01"]},
            {"code": "LAW25.AUTO", "title": "Decisions made by automated processing (s. 12.1)", "ask": "Tell people when a decision about them is made only by automated processing and let them ask for a human review.", "lists": ["AI-01", "AI-02"]},
            {"code": "LAW25.RETAIN", "title": "Destruction, anonymization and portability (ss. 23, 27)", "ask": "Destroy or anonymize data when its purpose is done; give people their data in a structured, common format.", "lists": ["PRIV-01", "BCK-01"]},
        ],
    },
    {
        "key": "phipa", "name": "Ontario PHIPA", "short": "PHIPA", "kind": "Ontario law",
        "body": "Information and Privacy Commissioner of Ontario",
        "what": "Ontario's health privacy law. Hospitals, clinics and other health information custodians stay "
                "responsible for patient data; a vendor acts as their agent or electronic service provider and must "
                "follow the custodian's instructions, keep audit logs and report breaches to the custodian.",
        "asks": "Ontario hospitals, family health teams and other health information custodians",
        "proof": "An agent or service provider agreement, a threat and risk assessment and audit log samples",
        "time": "Typically 1 to 2 months once PIPEDA work is in place",
        "reqs": [
            {"code": "PHIPA.ROLE", "title": "Know your role for each custodian", "ask": "Agent, electronic service provider or health information network provider: each comes with different duties.", "lists": ["PRIV-02"]},
            {"code": "PHIPA.AGREE", "title": "Written agreement with each custodian", "ask": "What you may do with the data, safeguards, breach duties and return or deletion at the end.", "lists": ["PRIV-02", "CL-01"]},
            {"code": "PHIPA.LOGS", "title": "Electronic audit logs", "ask": "Keep logs of who viewed, changed or disclosed personal health information and give them to the custodian.", "lists": ["LOG-01", "PRIV-02"]},
            {"code": "PHIPA.TRA", "title": "Threat and risk assessment", "ask": "Assess threats and risks to the data and share a summary with custodians.", "lists": ["PRIV-02", "PEN-01"]},
            {"code": "PHIPA.BREACH", "title": "Notify the custodian of breaches", "ask": "Tell the custodian at the first reasonable opportunity if data is stolen, lost or used without authority.", "lists": ["IR-01", "PRIV-02"]},
        ],
    },
    {
        "key": "device", "name": "Medical device rules (Health Canada SaMD, FDA, EU MDR)", "short": "Medical device", "kind": "Regulation",
        "body": "Health Canada Medical Devices Directorate (and FDA or EU notified bodies when you sell there)",
        "what": "Software that diagnoses, triages, monitors or recommends treatment for a specific person can be a "
                "medical device. Class II and higher devices need a Medical Device Licence and an ISO 13485 quality "
                "system certified under MDSAP before sale. Education, adherence support and answers taken from an "
                "approved monograph are usually not a device, but you need the reasoning in writing.",
        "asks": "Pharma regulatory affairs and hospital procurement, before anything else",
        "proof": "An intended use statement and device status memo; if it is a device, the licence and MDSAP certificate",
        "time": "A status memo takes days; a Class II licence typically takes 6 to 12 months including the QMS",
        "reqs": [
            {"code": "DEV.USE", "title": "Intended use statement", "ask": "Who uses it, for what condition, what it does and what it never does.", "lists": ["REG-01"]},
            {"code": "DEV.STATUS", "title": "Device status decided in writing", "ask": "Feature by feature reasoning against the SaMD guidance and the clinical decision support criteria.", "lists": ["REG-01"]},
            {"code": "DEV.CLASS", "title": "Classification and licence route", "ask": "Class I to IV under Schedule 1, and the licence route with timeline.", "lists": ["REG-01"]},
            {"code": "DEV.QMS", "title": "Quality management system (if Class II+)", "ask": "ISO 13485 certified under MDSAP before the licence application.", "lists": ["REG-01", "QC-02", "QA-01"]},
            {"code": "DEV.ML", "title": "Machine learning change control", "ask": "A predetermined change control plan for model and prompt updates.", "lists": ["REG-01", "AI-01", "AI-04"]},
            {"code": "DEV.POST", "title": "Post-market: incidents and recalls", "ask": "Report serious incidents and run recalls within the regulatory deadlines.", "lists": ["REG-01", "IR-01"]},
            {"code": "DEV.CHANGE", "title": "Device question on every change", "ask": "New features are checked for a change in intended use before they are built.", "lists": ["REG-01", "SDLC-01"]},
        ],
    },
    {
        "key": "iso13485", "name": "ISO 13485:2016 medical device quality system", "short": "ISO 13485", "kind": "Certification",
        "body": "ISO; certified under MDSAP for Health Canada",
        "what": "The quality management system standard for medical devices. Health Canada requires it, audited "
                "under MDSAP, for Class II to IV device licences. Even when you are not a device, pharma quality "
                "teams recognise its design controls, complaint handling and CAPA.",
        "asks": "Health Canada (for device licences) and pharma quality teams",
        "proof": "An ISO 13485 certificate issued under MDSAP",
        "time": "Typically 6 to 12 months to certification",
        "reqs": [
            {"code": "ISO13.C4", "title": "Clause 4 Quality system and document control", "ask": "Quality manual, procedures, controlled documents and records.", "lists": ["REG-01", "GOV-01"]},
            {"code": "ISO13.C5", "title": "Clause 5 Management responsibility", "ask": "Quality policy, objectives, a management representative and management review.", "lists": ["GOV-01", "QC-01"]},
            {"code": "ISO13.C6", "title": "Clause 6 Resources and competence", "ask": "Trained, competent people and a suitable infrastructure.", "lists": ["HR-01", "SEC-02"]},
            {"code": "ISO13.C73", "title": "Clause 7.3 Design and development controls", "ask": "Design planning, inputs, outputs, reviews, verification, validation, transfer and changes.", "lists": ["SDLC-01", "QA-01", "QA-02"]},
            {"code": "ISO13.C74", "title": "Clause 7.4 Purchasing and supplier control", "ask": "Suppliers (cloud, AI models) are evaluated, approved and monitored.", "lists": ["VEND-01"]},
            {"code": "ISO13.C82", "title": "Clause 8.2 Feedback, complaints and internal audit", "ask": "Collect feedback, handle complaints, report to regulators, audit yourself.", "lists": ["QC-02", "AI-03"]},
            {"code": "ISO13.C83", "title": "Clause 8.3 and 8.5 Nonconforming product and CAPA", "ask": "Control releases that fail, find root causes and prevent recurrence.", "lists": ["QC-01", "QC-02"]},
        ],
    },
    {
        "key": "iec62304", "name": "IEC 62304 medical device software lifecycle", "short": "IEC 62304", "kind": "Standard",
        "body": "IEC; recognised by Health Canada and the FDA",
        "what": "The lifecycle standard for medical device software: classify software safety (A, B or C), then plan, "
                "specify, design, test, release and maintain it with configuration management and problem "
                "resolution. Required in practice when the software is a device.",
        "asks": "Regulators reviewing a device submission, and notified bodies",
        "proof": "Software development plan, safety classification, traceable tests and release records",
        "time": "Builds on your QA and release checklists; typically 2 to 4 months to document",
        "reqs": [
            {"code": "IEC62.CLASS", "title": "4.3 Software safety classification", "ask": "Class A, B or C based on the harm a software failure could cause.", "lists": ["REG-01", "AI-01"]},
            {"code": "IEC62.DEV", "title": "5 Development process", "ask": "Plan, requirements, architecture, detailed design, unit, integration and system testing, release.", "lists": ["SDLC-01", "QA-01", "QA-02", "QC-01"]},
            {"code": "IEC62.MAINT", "title": "6 Maintenance process", "ask": "Handle feedback and changes after release with the same rigour.", "lists": ["QC-02", "SDLC-01"]},
            {"code": "IEC62.RISK", "title": "7 Software risk management", "ask": "Software hazards analysed and controlled with ISO 14971.", "lists": ["AI-01", "AI-02"]},
            {"code": "IEC62.CONFIG", "title": "8 Configuration management (including SOUP)", "ask": "Know every version and third-party component (models, libraries) in each release.", "lists": ["SDLC-01", "ASSET-01"]},
            {"code": "IEC62.PROB", "title": "9 Problem resolution", "ask": "Investigate, fix and verify every problem report, and check it for safety impact.", "lists": ["QC-02"]},
        ],
    },
    {
        "key": "gxp", "name": "GxP computerised systems (21 CFR Part 11, EU Annex 11, GAMP 5)", "short": "Part 11 / GxP", "kind": "Regulation",
        "body": "FDA (Part 11), European Commission (Annex 11), ISPE (GAMP 5 guidance)",
        "what": "When a pharma client relies on your records in regulated work (pharmacovigilance, clinical trials, "
                "quality), those records are GxP. The client's QA then audits you as a supplier and expects a "
                "validated system, secure audit trails, controlled access and compliant electronic signatures.",
        "asks": "Pharma quality assurance and pharmacovigilance teams",
        "proof": "A validation summary report, traceability matrix, audit trail samples and a supplier audit",
        "time": "Typically 2 to 4 months for the GxP functions only",
        "reqs": [
            {"code": "GXP.SCOPE", "title": "GxP records identified per client", "ask": "Which records feed pharmacovigilance, trials or quality, agreed with each client.", "lists": ["GXP-01"]},
            {"code": "GXP.VAL", "title": "Risk-based validation (11.10(a))", "ask": "Requirements, risk assessment, testing and a signed validation summary.", "lists": ["GXP-01", "QA-01"]},
            {"code": "GXP.AUDIT", "title": "Secure, time-stamped audit trail (11.10(e))", "ask": "Who, when, what and why for every change, and no one can switch it off.", "lists": ["GXP-01", "LOG-01"]},
            {"code": "GXP.ACCESS", "title": "Access and authority checks (11.10(d), (g))", "ask": "Only authorised people act on GxP records; roles are checked by the system.", "lists": ["GXP-01", "IAM-01"]},
            {"code": "GXP.ESIG", "title": "Electronic signatures (11.50 to 11.300)", "ask": "Name, time and meaning shown; signatures linked to records and unique to one person.", "lists": ["GXP-01"]},
            {"code": "GXP.RETAIN", "title": "Retention and readable copies (11.10(b), (c))", "ask": "Records and audit trails kept and exportable for the agreed retention period.", "lists": ["GXP-01", "BCK-01"]},
            {"code": "GXP.SUPPLIER", "title": "Supplier audit ready", "ask": "A supplier pack and a host for client QA audits.", "lists": ["GXP-01", "TRUST-01"]},
        ],
    },
    {
        "key": "pv", "name": "Pharmacovigilance: adverse event capture", "short": "Pharmacovigilance", "kind": "Contract duty (law for your client)",
        "body": "Health Canada Food and Drug Regulations C.01.016 to C.01.020, ICH E2D(R1), FDA 21 CFR 314.80",
        "what": "Drug companies must collect and report adverse reactions to their products. Any channel they fund "
                "that talks to patients, including your AI agent, must catch adverse events, product complaints and "
                "special situations and pass them to the company fast. The duty reaches you through the contract.",
        "asks": "Pharma pharmacovigilance teams; it is in every patient support program contract",
        "proof": "A pharmacovigilance agreement, AE training records, reconciliation reports and test results",
        "time": "Typically 1 to 2 months; detection testing is the long part",
        "reqs": [
            {"code": "PV.DETECT", "title": "Detect adverse events in conversations", "ask": "Catch any mention of a suspected side effect, even with only the four minimum elements: a patient, a reporter, a product and an event.", "lists": ["AI-03", "AI-04"]},
            {"code": "PV.FORWARD", "title": "Forward within the agreed time", "ask": "Send each case to the client's safety team within the contract deadline (often one business day).", "lists": ["AI-03", "CO-01"]},
            {"code": "PV.SPECIAL", "title": "Special situations and product complaints", "ask": "Pregnancy exposure, overdose, misuse, lack of effect, medication errors and quality complaints are captured too.", "lists": ["AI-03"]},
            {"code": "PV.RECON", "title": "Reconciliation", "ask": "Regularly match the cases you sent against what the client received.", "lists": ["AI-03", "CO-01"]},
            {"code": "PV.TRAIN", "title": "Yearly AE training", "ask": "Everyone who reads transcripts is trained to recognise and report adverse events.", "lists": ["AI-03", "HR-01"]},
            {"code": "PV.AGREE", "title": "Pharmacovigilance agreement in the contract", "ask": "Roles, timelines, formats and audit rights agreed with each pharma client.", "lists": ["CL-01", "AI-03"]},
        ],
    },
    {
        "key": "promo", "name": "Pharma content rules (Food and Drugs Act, PAAB, IMC Code)", "short": "Pharma content", "kind": "Law and industry code",
        "body": "Health Canada, Pharmaceutical Advertising Advisory Board, Innovative Medicines Canada (FDA OPDP in the US)",
        "what": "Canada bans direct-to-consumer advertising of prescription drugs beyond name, price and quantity. "
                "An AI agent that speaks for a brand must stay patient support (for prescribed patients) or medical "
                "information, match the product monograph, and pass the client's medical, legal and regulatory "
                "review for every answer.",
        "asks": "Pharma medical, legal and regulatory (MLR) reviewers and brand teams",
        "proof": "A content classification, MLR approval codes on every answer and red-team results",
        "time": "Typically weeks per client, then ongoing review on every content change",
        "reqs": [
            {"code": "PROMO.CLASS", "title": "Content classified (support, medical information, awareness, advertising)", "ask": "Every content stream labelled and agreed with the client.", "lists": ["PROMO-01"]},
            {"code": "PROMO.DTC", "title": "No consumer advertising of prescription drugs (C.01.044)", "ask": "Only name, price and quantity in public content; red-team tests before every release.", "lists": ["PROMO-01", "AI-02"]},
            {"code": "PROMO.GATE", "title": "Brand support only for enrolled patients", "ask": "Brand-specific answers are behind program enrolment.", "lists": ["PROMO-01"]},
            {"code": "PROMO.PM", "title": "Answers inside the product monograph", "ask": "The monograph is the only product source; off-label questions are refused and routed.", "lists": ["PROMO-01", "QC-03"]},
            {"code": "PROMO.MLR", "title": "MLR approval for every answer and prompt", "ask": "Approval codes and dates on all live content; unapproved content cannot go live.", "lists": ["PROMO-01", "QC-03"]},
            {"code": "PROMO.MI", "title": "Medical information requests routed to the client", "ask": "Questions outside approved content go to the client's medical information team.", "lists": ["PROMO-01", "AI-02"]},
        ],
    },
    {
        "key": "aimgmt", "name": "AI management (NIST AI RMF, ISO/IEC 42001)", "short": "AI management", "kind": "Framework and certification",
        "body": "US NIST (AI RMF 1.0 and the Generative AI Profile, AI 600-1); ISO/IEC 42001 is certifiable",
        "what": "How you govern, map, measure and manage the risks of an AI system: an accountable owner, known "
                "limits, evaluation before release, monitoring in production and control of every model or prompt "
                "change. ISO/IEC 42001 turns this into a certifiable management system.",
        "asks": "Pharma digital and AI governance boards, hospital AI committees",
        "proof": "AI governance charter, model cards, evaluation reports and red-team results",
        "time": "Typically 1 to 3 months; ISO 42001 certification takes longer",
        "reqs": [
            {"code": "AI.GOVERN", "title": "GOVERN: accountable owner and policies", "ask": "An AI owner, a review group, AI policies and risk tolerance.", "lists": ["AI-01"]},
            {"code": "AI.MAP", "title": "MAP: context, limits and intended use", "ask": "What the AI may and may not do, for whom, and what could go wrong.", "lists": ["AI-01", "AI-02"]},
            {"code": "AI.MEASURE", "title": "MEASURE: evaluation and red teaming", "ask": "Accuracy, safety, bias and robustness measured before each release.", "lists": ["AI-04"]},
            {"code": "AI.MANAGE", "title": "MANAGE: monitoring, escalation and change control", "ask": "Production monitoring, human escalation and approval for model or prompt changes.", "lists": ["AI-02", "AI-04", "AI-01"]},
            {"code": "AI.VENDOR", "title": "Third-party model risk", "ask": "No-training and retention terms with model, voice and avatar vendors.", "lists": ["VEND-01", "AI-01"]},
        ],
    },
    {
        "key": "owaspllm", "name": "OWASP Top 10 for LLM Applications (2025)", "short": "OWASP LLM", "kind": "Security standard",
        "body": "OWASP Foundation",
        "what": "The ten most critical security risks for applications built on large language models. Pen testers "
                "and pharma security teams test AI agents against this list.",
        "asks": "Penetration testers and vendor security reviewers",
        "proof": "A pen test report that covers the LLM Top 10, and red-team results",
        "time": "Typically weeks, alongside the pen test",
        "reqs": [
            {"code": "LLM01", "title": "LLM01 Prompt injection", "ask": "Users or documents cannot override the agent's instructions.", "lists": ["SEC-03", "AI-04", "PEN-01"]},
            {"code": "LLM02", "title": "LLM02 Sensitive information disclosure", "ask": "The agent never reveals other patients' data, secrets or internal data.", "lists": ["SEC-03", "AI-02"]},
            {"code": "LLM03", "title": "LLM03 Supply chain", "ask": "Models, plugins and libraries come from vetted sources with known versions.", "lists": ["VEND-01", "SDLC-01"]},
            {"code": "LLM04", "title": "LLM04 Data and model poisoning", "ask": "Knowledge base and training data changes are controlled and reviewed.", "lists": ["AI-01", "QC-03"]},
            {"code": "LLM05", "title": "LLM05 Improper output handling", "ask": "Model output is treated as untrusted before it reaches other systems or screens.", "lists": ["SEC-03"]},
            {"code": "LLM06", "title": "LLM06 Excessive agency", "ask": "The agent can only take the actions it needs, with human approval for risky ones.", "lists": ["AI-02", "SEC-03"]},
            {"code": "LLM07", "title": "LLM07 System prompt leakage", "ask": "No secrets in prompts; leaking the prompt does no harm.", "lists": ["SEC-03", "AI-04"]},
            {"code": "LLM08", "title": "LLM08 Vector and embedding weaknesses", "ask": "Retrieval respects tenant boundaries and access rights.", "lists": ["SEC-03", "SEC-02"]},
            {"code": "LLM09", "title": "LLM09 Misinformation", "ask": "Answers are grounded in approved sources and checked for accuracy.", "lists": ["AI-04", "QC-03"]},
            {"code": "LLM10", "title": "LLM10 Unbounded consumption", "ask": "Rate limits and cost caps stop abuse and runaway bills.", "lists": ["SEC-03", "QA-03"]},
        ],
    },
    {
        "key": "gdpr", "name": "EU GDPR", "short": "GDPR", "kind": "EU regulation",
        "body": "European data protection authorities",
        "what": "The EU's data protection law. Health data is special category data: you need an Art. 9 condition, a "
                "DPIA, processor terms with clients, lawful transfers and 72 hour breach notification. It applies to "
                "you when you offer services to people in the EU, even without an EU office.",
        "asks": "European pharma affiliates and global privacy offices",
        "proof": "DPIA, Art. 28 agreements, records of processing, transfer register and EU representative",
        "time": "Typically 2 to 3 months on top of Canadian privacy work",
        "reqs": [
            {"code": "GDPR.BASIS", "title": "Lawful basis and Art. 9 condition", "ask": "A basis for every purpose, and explicit consent or another Art. 9 condition for health data.", "lists": ["GDPR-01"]},
            {"code": "GDPR.REP", "title": "EU representative (Art. 27)", "ask": "Named in an EU country when you have no EU office.", "lists": ["GDPR-01"]},
            {"code": "GDPR.DPIA", "title": "DPIA and records of processing (Art. 30, 35)", "ask": "Assess the risks before processing and keep records.", "lists": ["GDPR-01", "PRIV-01"]},
            {"code": "GDPR.PROC", "title": "Processor terms (Art. 28)", "ask": "Signed with every client and subprocessor.", "lists": ["GDPR-01", "VEND-01", "CL-01"]},
            {"code": "GDPR.TRANSFER", "title": "Lawful transfers (Chapter V)", "ask": "Adequacy, Data Privacy Framework or Standard Contractual Clauses for every transfer.", "lists": ["GDPR-01", "VEND-01"]},
            {"code": "GDPR.RIGHTS", "title": "Rights and 72 hour breach notice (Art. 12 to 22, 33)", "ask": "Answer requests within a month; report breaches within 72 hours.", "lists": ["GDPR-01", "IR-01"]},
        ],
    },
    {
        "key": "euaiact", "name": "EU AI Act", "short": "EU AI Act", "kind": "EU regulation",
        "body": "European Commission AI Office and national authorities",
        "what": "The EU's AI law. Chat agents must tell people they are talking to an AI and synthetic voice or video "
                "must be marked (from 2 August 2026). AI that is part of a regulated medical device is high risk, "
                "with a quality system, documentation and human oversight duties.",
        "asks": "European affiliates and global AI governance boards",
        "proof": "Risk classification memo, AI disclosure screenshots and, if high risk, technical documentation",
        "time": "Weeks for transparency duties; much longer if high risk",
        "reqs": [
            {"code": "AIACT.CLASS", "title": "Risk classification", "ask": "Prohibited, high risk, limited risk or minimal, with reasons (a medical device AI is high risk).", "lists": ["AI-01", "REG-01"]},
            {"code": "AIACT.ART50", "title": "Art. 50 transparency", "ask": "Tell users they talk to an AI and mark synthetic audio and video.", "lists": ["GDPR-01", "AI-02"]},
            {"code": "AIACT.LIT", "title": "Art. 4 AI literacy", "ask": "Staff who build and run the AI are trained for it.", "lists": ["HR-01", "AI-01"]},
        ],
    },
    {
        "key": "wcag", "name": "Accessibility (WCAG 2.2 AA)", "short": "WCAG 2.2", "kind": "Standard (required by many buyers)",
        "body": "W3C; required by laws such as AODA and the Accessible Canada Act for some organisations",
        "what": "The accessibility standard hospitals, governments and large companies require from software they buy. "
                "Patient-facing tools must work with screen readers, keyboards, captions and sufficient contrast.",
        "asks": "Hospitals, public health bodies and pharma procurement",
        "proof": "An accessibility conformance report (VPAT) and audit results",
        "time": "Typically weeks for a small product",
        "reqs": [
            {"code": "WCAG.PERC", "title": "Perceivable", "ask": "Text alternatives, captions and transcripts for avatar audio and video, contrast.", "lists": ["QA-04"]},
            {"code": "WCAG.OPER", "title": "Operable", "ask": "Everything works by keyboard, focus is visible, no time traps, targets large enough.", "lists": ["QA-04"]},
            {"code": "WCAG.UND", "title": "Understandable", "ask": "Plain language, predictable behaviour, clear errors.", "lists": ["QA-04", "QC-03"]},
            {"code": "WCAG.ROB", "title": "Robust and documented", "ask": "Works with assistive technology; an accessibility conformance report is available.", "lists": ["QA-04", "TRUST-01"]},
        ],
    },
    {
        "key": "french", "name": "Charter of the French language (Québec, Bill 96)", "short": "French", "kind": "Québec law",
        "body": "Office québécois de la langue française",
        "what": "Products, websites, user interfaces, documentation and contracts offered in Québec must be available "
                "in French, at least as favourably as in any other language.",
        "asks": "Québec clients and their legal teams",
        "proof": "French interface, French documentation and French contract templates",
        "time": "Typically weeks, mostly translation and review",
        "reqs": [
            {"code": "FR.UI", "title": "French interface and agent", "ask": "The app and the agent's answers are available in French.", "lists": ["QA-04"]},
            {"code": "FR.DOCS", "title": "French documentation and notices", "ask": "Privacy notice, terms and help in French.", "lists": ["QA-04", "PRIV-01"]},
            {"code": "FR.CONTRACT", "title": "French contracts", "ask": "Contracts of adhesion offered in French first.", "lists": ["CL-01"]},
        ],
    },
]
