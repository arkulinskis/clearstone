# Clearstone

Clearstone validates apps going from MVP to production: compliance (SOC 2, HIPAA, Quebec Law 25, PIPEDA, PHIPA),
security and disaster recovery, QA and QC, AI agent safety and audit readiness, as one checklist plan with
maker-checker verification, sign-offs, per-client checklists, a buyer question map, readiness reports and a
tamper-evident audit log. First audience: health-AI teams selling to pharma and hospitals, whose buyers ask
"Is our data secure?" and "What happens if you crash?". Built on [Anvil](https://anvil.works) as native
Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/clearstone (branch `master`). Anvil pulls `master`.
- **Live:** https://appclearstone.com (Anvil editor: https://anvil.works/build/apps/UXWJASVPRTHHO2V2)

## What it does

**The library** (server-only data, `server_code/library_data.py`, built from `content/part_*.json` by
`tools/build_library.py`): 6 milestones (M1 Foundations, M2 Secure and recoverable, M3 Quality system, M4 Privacy,
health and pharma rules, M5 AI agent safety, M6 Audit and enterprise ready) + 4 per-client checklists (CQ-01 security
questionnaire, CL-01 contracts and legal, CD-01 deployment and go-live, CO-01 ongoing operations): 41 checklists,
459 items (each with what to do, done when, evidence to keep, kind build/QA/QC/policy, effort, framework refs),
52 buyer questions mapped to checklists, 2 stack profiles (AWS Canada cloud; Anvil + office GPU worker) with gaps,
and the sources (official AICPA, HHS, CAI, OPC, IPC, NIST, Health Canada, FDA, ICH, OWASP pages). Researched 2026-12-03;
2026-12-07 added REG-01 medical device status (SaMD), GXP-01 computerised system validation (Part 11, Annex 11),
ISMS-01 ISO 27001, GDPR-01 EU GDPR and AI Act, PROMO-01 pharma content rules, and 5 regulatory buyer questions.

**Compliance profile (#scope):** eight questions about the business (who pays, who uses it, what it does, data, AI,
regions, GxP records, stage). `server_code/Frameworks.py` suggests every framework with a tier (required by law / your
buyers will ask / recommended / not needed now) and the reasons, citing the answers, plus headline warnings (this may be
a medical device, prescription drug advertising, automated decisions, children's data). Answers preview live; "Apply to
my plan" saves the profile and the ticked frameworks and switches plan checklists in or out of scope (a person's own
"not applicable" is never undone by the profile). A new workspace starts here.

**Frameworks (#frameworks, #framework/<key>):** 18 frameworks in `server_code/frameworks_data.py` (SOC 2, ISO 27001,
HIPAA, PIPEDA, Law 25, PHIPA, medical device rules, ISO 13485, IEC 62304, GxP Part 11/Annex 11, pharmacovigilance,
pharma content rules, AI management, OWASP LLM Top 10, GDPR, EU AI Act, WCAG 2.2, French language), 126 requirements
(SOC 2 CC1 to CC9, A1, C1, PI1, P; ISO 27001 clauses 4 to 10 and Annex A themes; HIPAA 164.308 to 164.316 ...). Each
requirement shows the plan checklists that produce its evidence; an approver marks it met or not applicable (with a
reason), independent of the checklists, like a sign-off. What it is, who asks, the proof a buyer gets, typical effort.

**Medical Advisor example:** one click on #start creates "Medical Advisor (example)": an AI voice and video avatar for
pharma patient support programs, hospitals and charities in Canada and the US, profiled, scoped to 13 frameworks, with
sample progress, two invented clients (Northbridge Pharma, Lakeshore Health Network) and 21 requirements met.

**Workspaces and roles:** sign up, create a workspace (product, stack, regions; then the compliance profile) or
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

**Overview (#home):** readiness beside the 3D readiness arch (one stone per checklist in scope: outline = not started, grey = in progress,
limestone with a seal = signed off), what needs attention (expired evidence, answers past review, client questions waiting), the five open items
that help most buyer questions, frameworks in scope and profile warnings, the two big buyer questions, milestones, clients with go-live countdowns, items assigned to me, recent activity.

**Clients (#clients, #client/<id>):** each client gets its own four checklists; readiness = half its own checklists,
half the global plan; go-live date, notes, archive.

**Buyer questions (#questions):** the 52 questions by theme with coverage (covered / partly / not yet), why buyers ask,
what a good answer looks like, linked checklists, and your team's saved answer.
An approver approves an answer with a review date; editing it afterwards makes a draft and the approved text stays in use until the change is approved.

**Evidence shelf (#evidence):** one proof (title, link, dates, owner) used by any number of items and clients. Expired proof stops counting,
shows on the overview and is hidden from clients. Expiry dates download as a calendar file, and the whole shelf as a CSV for an auditor.

**Answer rooms (#rooms, #desk/<id>, public #room/<token>):** load a client's own questionnaire (paste, .xlsx, .docx, .csv). Word matching
(`server_code/Match.py`, no AI) suggests answers you already approved; a person picks, writes and approves each one. The client opens one
private link (end date, access code, can be closed), reads approved answers only and can ask a follow-up. Export: CSV; Excel, a print page, or
the answers written into the client's own .xlsx (`Sheets.fill_xlsx` touches only empty answer cells).

Questions without an answer can be drafted from ticked items in the plan, with a link to each item and its proof; a person rewrites and approves them.

**Privacy assessments (#privacy, #pia/<id>):** a guided Law 25 assessment (privacy impact assessment, *évaluation des facteurs relatifs à la vie
privée*) in English or French. The parts follow the guide of the Commission d'accès à l'information, each with its section, link and the day we read it.
Risks are scored before and after a measure; it ends in a document with a named sign-off, a version and a review date. Not legal advice.

**Policy drafts (#policies, #policy/<key>/<en|fr>):** six policies in two languages, filled from the workspace's own answers. Blanks stay visible and every page
carries "Draft, for legal review" until a named person approves that text.

**Trust page (#trustdesk, public #trust/<token>, #ask/<token>):** published line by line: in place, under way, certificates (need proof and an end date), documents on
request (asked for and answered in the app, no emails).

**A buyer's date (#deadline), shared map (#controls), rule changes (#changes):** the plan in the order a buyer asked for it (only a view); one job and the SOC 2,
ISO 27001 and Law 25 clauses it helps with (our reading, not official); dated, sourced rule changes on the items they touch.

**Reviews and workspaces:** each checklist says whether an outside professional reviewed its current words (admin records real ones). The workspace list shows what
is late in each client's workspace; a consultant's own name can go on the documents they download.

**Readiness report (#report):** printable: milestones, frameworks in scope (requirements met, plan evidence), clients, sign-off register, out-of-scope list with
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
6. Buyer Room pack ($149 once, optional): everything is unlocked until you add the App Secret `stripe_secret_key`. After that,
   more than one open answer room, the Excel and print exports, filling in the client's own file, a second privacy assessment, your own name on
   documents and figures for more than three workspaces need the pack; everything that existed before
   stays free. An owner's purchase covers every workspace they own (`server_code/Pack.py`). Buyers: Admin → Lifetime sales. Steps: `APP_MAKER/money/lifetime/STRIPE_SETUP.md`.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Stripe Payment Links](https://stripe.com/payments/payment-links) | Outside web service | A ready-made Stripe checkout page for one product or price, shared as a link. |
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | IBM Plex Mono, Instrument Serif, Public Sans |

**Built into the browser:** localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Email, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz), Anvil Media.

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
                Evidence.py (shelf), Rooms.py (answer rooms), Match.py, Sheets.py (.xlsx/.csv), Pia.py, Policies.py, Trust.py, Deals.py, Controls.py, Changes.py, Reviews.py, Consult.py, Docs.py, Pack.py, Reports.py, Sample.py, Library.py + library_data.py (generated), common.py, Accounts.py, Admin.py, DemoData.py ...
content/        SPEC.md + part_a..d.json (the researched library), PAGE_BRIEF.md
theme/assets/   app.css, icons.css (generated), app-kit.js, cs-nd.js (the arch, on ND.stage), cs-nd.css, theme.css (spinner), icon.svg + PNG icons
tools/          check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```
