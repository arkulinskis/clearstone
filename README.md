# Clearstone

Clearstone validates apps going from MVP to production: compliance (SOC 2, HIPAA, Quebec Law 25, PIPEDA, PHIPA),
security and disaster recovery, QA and QC, AI agent safety and audit readiness, as one checklist plan with
maker-checker verification, sign-offs, per-client checklists, a buyer question map, readiness reports and a
tamper-evident audit log. First audience: health-AI teams selling to pharma and hospitals, whose buyers ask
"Is our data secure?" and "What happens if you crash?". Built on [Anvil](https://anvil.works) as native
Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/clearstone (branch `master`). Anvil pulls `master`.
- **Live:** not published yet (planned https://clearstone.anvil.app)

## What it does

**The library** (server-only data, `server_code/library_data.py`, built from `content/part_*.json` by
`tools/build_library.py`): 6 milestones (M1 Foundations, M2 Secure and recoverable, M3 Quality system, M4 Privacy and
health data, M5 AI agent safety, M6 Audit and enterprise ready) + 4 per-client checklists (CQ-01 security
questionnaire, CL-01 contracts and legal, CD-01 deployment and go-live, CO-01 ongoing operations): 36 checklists,
406 items (each with what to do, done when, evidence to keep, kind build/QA/QC/policy, effort, framework refs),
47 buyer questions mapped to checklists, 2 stack profiles (AWS Canada cloud; Anvil + office GPU worker) with gaps,
and the sources (official AICPA, HHS, CAI, OPC, IPC, NIST, Health Canada, FDA, ICH, OWASP pages). Researched 2026-12-03.

**Workspaces and roles:** sign up, create a workspace (product, stack, regions; no US = HIPAA starts out of scope) or
join with an invite code; optional sample progress (fictional team mates + two fictional clients). Roles: owner,
admin, contributor, viewer; the approve right is a separate grant (owners always). Removing someone's approve right
keeps everything they already approved. Several workspaces per person, switch on the Workspaces page.

**The plan (#plan):** milestones with their goals and the buyer questions they answer, checklist rows with progress,
framework filters (SOC 2, HIPAA, Law 25, PIPEDA, PHIPA, QA, QC, AI), hide complete.

**A checklist (#list/<code>[/<client>]):** items with a tick (maker), Verify (checker: someone else with the approve
right), not applicable with a reason, owner, due date, evidence link/note, your own custom items, kind filters,
open/close all. Sign-off panel: an approver signs off the checklist as a whole with a note; a sign-off never ticks
items, and reports count it as fully done while its items stay open (the user's rule). Reopen with a reason; mark a
whole checklist not applicable (managers). The buyer questions it helps answer.

**Overview (#home):** readiness, the two big buyer questions with the checklists behind them, milestones, next
unfinished checklists, clients with go-live countdowns, items assigned to me, recent activity.

**Clients (#clients, #client/<id>):** each client gets its own four checklists; readiness = half its own checklists,
half the global plan; go-live date, notes, archive.

**Buyer questions (#questions):** the 47 questions by theme with coverage (covered / partly / not yet), why buyers ask,
what a good answer looks like, linked checklists, and your team's saved answer.

**Readiness report (#report):** printable: milestones, frameworks, clients, sign-off register, out-of-scope list with
reasons, question coverage, stack gaps.

**Team and access (#team), audit log (#audit):** members, roles, approve rights, invites (single-use codes), workspace
settings; every change is logged with a SHA-256 chain (prev hash + seq + time + who + what); Verify the chain; CSV export.

## Setting it up in Anvil (once)

1. Anvil editor: **Create app → Clone from GitHub**, paste `https://github.com/arkulinskis/clearstone`.
2. Check the **Users** service (email + password, Continue with Google, sign-up on).
3. Accept the **Schema Mismatch** alert with **"The schema of the source code is correct"**.
4. **App Secrets**: create `admin_emails` = your email (never written in the code). Run it, sign in with **Continue with
   Google** using that email (it becomes the admin), then **Publish**.
4b. Recommended: App Secret `audit_key` = a long random text (keep a copy offline). New audit entries are then
   HMAC-signed, so a database edit can't be hidden by recomputing the chain. Don't change or delete it later:
   entries signed with it can only be verified with it.
5. Admin status report (users, rows, errors): `/_/api/admin/status` while signed in as an admin.
6. Lifetime access ($34, optional): everything stays free until you add the App Secret `stripe_secret_key`.
   Gate a paid feature with `lifetime.gate("Name")` (client) and `Lifetime.unlocked(user)` (server); review buyers
   in Admin → Lifetime sales. Steps: `APP_MAKER/money/lifetime/STRIPE_SETUP.md`.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Stripe Payment Links](https://stripe.com/payments/payment-links) | Outside web service | A ready-made Stripe checkout page for one product or price, shared as a link. |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | IBM Plex Mono, Instrument Serif, Public Sans |

**Built into the browser:** localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Google service, Anvil HTTP, Anvil Media.

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

See `.claude/skills/clearstone/SKILL.md`. In short:

```
python tools/check.py                    # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/ui_test.py               # the real app in the Anvil App Server (Docker) driven by headless Chrome
python -I tools/ui_test.py --shots DIR   # + screenshots of every page (desktop/phone, light/dark, guest/member)
git push origin master                   # deploy
```

## Project layout

```
client_code/    startup.py, router.py, state.py, auth.py, legal.py; Layouts/Shell, Pages/*, Components/*, Items/*, Dialogs/*
server_code/    Workspace.py (orgs, roles, invites, audit chain), Plan.py (state, ticks, sign-offs), Clients.py, Questions.py,
                Reports.py, Sample.py, Library.py + library_data.py (generated), common.py, Accounts.py, Admin.py, DemoData.py ...
content/        SPEC.md + part_a..d.json (the researched library), PAGE_BRIEF.md
theme/assets/   app.css, icons.css (generated), app-kit.js, theme.css (spinner), icon.svg + PNG icons
tools/          check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```
