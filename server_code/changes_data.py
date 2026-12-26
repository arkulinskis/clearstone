"""Rule changes the app starts with. Only entries whose source was opened and read on CHECKED. (key, day it counts from, title, what changed for
you in our words, source, address, items touched). Admins add more under Admin, Rule changes."""
CHECKED = "2026-12-26"
CHANGES = [
    ("cai-incidents-2026", "2026-01-31", "Québec: the CAI published a guide on preventing confidentiality incidents",
     "The privacy commission explains in seven steps how a business can lower the chance of an incident, with a checklist. It is guidance, not a new duty. Compare it with your incident plan and your security measures.",
     "Commission d'accès à l'information, guide for businesses, January 2026 (in French)", "https://www.cai.gouv.qc.ca/uploads/pdfs/CAI_GU_ENTR_Prevention_incidents.pdf",
     ["IR-01.04", "IR-01.05", "PRIV-01.08", "SEC-01.01", "GOV-01.05"]),
    ("ai-act-dates", "2026-07-27", "EU: the AI Act's high-risk rules were moved back",
     "The high-risk rules now apply from 2 December 2027 for the sensitive uses the Act lists, and from 2 August 2028 for AI built into regulated products. The European Commission says the transparency rules start in August 2026. Check which date fits your product.",
     "European Commission, AI Act page", "https://digital-strategy.ec.europa.eu/en/policies/regulatory-framework-ai", ["GDPR-01.10"]),
    ("fda-qmsr", "2026-02-02", "US: the FDA's device quality rule now follows ISO 13485",
     "The Quality Management System Regulation took effect on 2 February 2026. It brings in ISO 13485:2016 by reference. If your software is a medical device sold in the US, update the references in your quality system.",
     "FDA, Quality Management System Regulation", "https://www.fda.gov/medical-devices/postmarket-requirements-devices/quality-management-system-regulation-qmsr", ["REG-01.06", "REG-01.10"]),
    ("ich-e6r3", "2025-07-23", "EU: the new good clinical practice guideline is in use",
     "ICH E6(R3), its principles and Annex 1, applies in the EU since 23 July 2025. Annex 2 follows on 15 January 2027. If you serve clinical trials, check your validation plan against the new text.",
     "European Medicines Agency, ICH E6", "https://www.ema.europa.eu/en/ich-e6-good-clinical-practice-scientific-guideline", ["GXP-01.01"]),
    ("nist-61r3", "2025-04-03", "US: NIST replaced its incident response guide",
     "NIST SP 800-61 Revision 3 replaced Revision 2 in April 2025. It follows the six functions of the Cybersecurity Framework 2.0. If your plan still points to Revision 2, update it.",
     "NIST, SP 800-61 Rev. 3", "https://csrc.nist.gov/pubs/sp/800/61/r3/final", ["IR-01.01", "IR-01.02", "IR-01.09", "IR-01.10"]),
    ("hipaa-nprm", "2025-01-06", "US: a stricter HIPAA Security Rule is proposed, not final",
     "In January 2025 the US health department proposed changes to the Security Rule. A proposal binds nobody. The Federal Register still listed this document as a proposed rule when we looked. Keep to the rule in force and watch for a final one.",
     "Federal Register, proposed rule of 6 January 2025", "https://www.federalregister.gov/documents/2025/01/06/2024-30983/hipaa-security-rule-to-strengthen-the-cybersecurity-of-electronic-protected-health-information", ["HIPAA-01.13"]),
    ("qc-anonymization", "2025-01-01", "Québec: anonymizing personal information needs a register",
     "The Québec regulation on anonymization has applied since 30 May 2024, and the duty to keep a register of it since 1 January 2025. If you keep data for statistics after its purpose is met, follow the regulation's steps and write them down.",
     "Commission d'accès à l'information, news (in French)", "https://www.cai.gouv.qc.ca/actualites/entr%C3%A9e-en-vigueur-du-r%C3%A8glement-sur-lanonymisation-des-renseignements-personnels", ["ASSET-01.05", "PRIV-01.11", "SDLC-01.07"]),
]
