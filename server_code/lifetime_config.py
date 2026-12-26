"""What lifetime access means in THIS app (Lifetime.py is the same in every app; this file is the app's own).

    APP_NAME   shown on the offer and on the Stripe receipt
    FREE       what everyone gets (shown on the offer, so people see what they keep)
    PAID       what the one payment unlocks (shown on the offer); keep each line short
    CAPS       fair-use limits for lifetime buyers per month, e.g. {"scans": 20} (check with Lifetime.within_cap)
    FREE_CAPS  the same limits for free users, e.g. {"scans": 3}
Written by tools/lifetime_rollout.py from APP_MAKER/money/lifetime/plan.json; edit freely afterwards.
"""
APP_NAME = "Clearstone Buyer Room pack"
PRICE = 149
FREE = ["The whole plan, frameworks, sign-offs, reports and the audit log",
        "The evidence shelf, approved answers, the answer pack and every CSV file",
        "One answer room open at a time, with as many questions as your client sends",
        "One full privacy impact assessment for Law 25, in English or French, with its document",
        "The public trust page, policy drafts, a buyer's date, the shared-control map and rule changes",
        "An overview of 3 workspaces, and switching between as many as you like"]
PAID = ["As many answer rooms open at once as you have clients",
        "Your approved answers written into the client's own Excel file, next to their questions",
        "A tidy Excel file or a page to print, in the client's order",
        "As many privacy impact assessments as you have projects",
        "For consultants: every client workspace in one overview, and your own name on the documents you download",
        "Covers every workspace you own, for everyone in it"]
CAPS = {}
FREE_CAPS = {}
