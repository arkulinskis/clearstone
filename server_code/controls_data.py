"""One piece of work, several rule books. Topics and descriptions are our own words; the standards appear only by clause number, because the texts
of ISO/IEC 27001 and of the Trust Services Criteria are copyrighted. The pairing is OUR READING: neither ISO, the AICPA nor the CAI made or
checked it. Law 25 numbers are sections of CQLR c. P-39.1. Read again on CHECKED."""
CHECKED = "2026-12-26"

# key, title, what one job it is, items, SOC 2, ISO/IEC 27001:2022, Law 25
TOPICS = [
    ("lead", "Someone is in charge", "Name who answers for security and who answers for privacy.", ["GOV-01.01", "GOV-01.04", "HR-01.07"], ["CC1.3"], ["5.3", "A.5.2"], ["3.1"]),
    ("policy", "Written policies", "Write the few rules you really follow, approve them and read them again each year.", ["GOV-01.02", "GOV-01.08", "SOC2-01.05", "ISMS-01.02"], ["CC5.3"], ["5.2", "A.5.1"], ["3.2"]),
    ("risk", "Risk assessment", "Write down what could go wrong, how bad it would be, and what you do about it.", ["GOV-01.05", "SOC2-01.06", "ISMS-01.03"], ["CC3.1", "CC3.2"], ["6.1.2", "8.2"], []),
    ("pia", "Privacy looked at before you build", "Assess the effect on people before a new system or a transfer out of Québec.", ["PRIV-01.03", "PRIV-01.04"], ["CC3.4"], ["A.5.8", "A.5.34"], ["3.3", "17"]),
    ("inventory", "Know what you have", "List your systems, your data and how sensitive each kind is.", ["ASSET-01.01", "ASSET-01.02", "ASSET-01.04"], ["CC6.1", "C1.1"], ["A.5.9", "A.5.12"], ["17"]),
    ("people", "Staff who know the rules", "Check people at hire, have them sign for confidentiality, and train them.", ["HR-01.01", "HR-01.02", "HR-01.03"], ["CC1.4", "CC2.2"], ["7.3", "A.6.1", "A.6.3", "A.6.6"], ["3.2"]),
    ("signin", "Strong sign-in", "One account for each person, with a second factor.", ["IAM-01.01", "IAM-01.02"], ["CC6.1"], ["A.5.16", "A.5.17", "A.8.5"], ["10"]),
    ("access", "Only those who need it", "Give the least access, review it, and end it when someone leaves.", ["IAM-01.05", "IAM-01.07", "IAM-01.08"], ["CC6.2", "CC6.3"], ["A.5.15", "A.5.18", "A.8.2"], ["10", "20"]),
    ("crypto", "Encryption and keys", "Encrypt data where it is stored and while it travels, and control the keys.", ["SEC-01.01", "SEC-01.02", "SEC-01.09"], ["CC6.1", "CC6.7"], ["A.8.24"], ["10"]),
    ("network", "A closed network", "Keep databases off the internet and settings hardened.", ["SEC-02.04", "SEC-02.06", "SEC-02.07"], ["CC6.6"], ["A.8.9", "A.8.20", "A.8.22"], ["10"]),
    ("change", "Reviewed changes", "A second person looks at every change, and tests run before it goes live.", ["SDLC-01.01", "SDLC-01.02", "QA-02.03"], ["CC8.1"], ["A.8.4", "A.8.31", "A.8.32"], []),
    ("testing", "Security tests", "Look for weak spots all year and pay an outsider to look once a year.", ["SDLC-01.05", "PEN-01.02", "PEN-01.07"], ["CC4.1", "CC7.1"], ["A.8.8", "A.8.29"], ["10"]),
    ("logs", "Logs and alerts", "Record who did what, and have someone hear the alarm.", ["LOG-01.02", "LOG-01.05", "LOG-01.09"], ["CC7.2"], ["A.8.15", "A.8.16"], ["10"]),
    ("incident", "Incident plan and register", "Know who to call, keep a register, and tell the right people in time.", ["IR-01.01", "IR-01.03", "IR-01.04", "IR-01.05"], ["CC7.3", "CC7.4"], ["A.5.24", "A.5.26", "A.6.8"], ["3.5", "3.7", "3.8"]),
    ("backup", "Backups you have tested", "Copy the data, restore it, and keep the proof.", ["BCK-01.01", "BCK-01.03", "BCK-01.08"], ["A1.2", "A1.3"], ["A.8.13"], ["10"]),
    ("recovery", "Carrying on after a disaster", "Set how fast you have to be back, and practise.", ["DR-01.02", "DR-01.06", "DR-01.08"], ["CC9.1", "A1.3"], ["A.5.29", "A.5.30"], []),
    ("vendor", "Vendors under contract", "List them, rate them, and write the protections into the contract.", ["VEND-01.01", "VEND-01.02", "PRIV-01.12"], ["CC9.2"], ["A.5.19", "A.5.20", "A.5.22"], ["18.3"]),
    ("rights", "People's requests", "Answer requests to see, correct or move information within the time limit.", ["PRIV-01.09"], ["P5.1", "P5.2"], ["A.5.34"], ["27", "28", "32"]),
    ("consent", "Notice and consent", "Say what you collect and why, and ask clearly.", ["PRIV-01.05", "PRIV-01.06"], ["P1.1", "P2.1"], ["A.5.34"], ["8", "12", "14"]),
    ("retention", "Nothing kept forever", "Give each kind of data a last day, and prove it is gone.", ["ASSET-01.05", "ASSET-01.08", "PRIV-01.11"], ["C1.2"], ["A.8.10"], ["23"]),
    ("check", "Checking yourself", "Audit your own work, look at the result together, and fix what you find.", ["SOC2-01.10", "ISMS-01.06", "ISMS-01.07", "ISMS-01.08"], ["CC4.1", "CC4.2"], ["9.2", "9.3", "10.2"], []),
]
