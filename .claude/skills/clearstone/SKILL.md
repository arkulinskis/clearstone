---
name: clearstone
description: Context, workflow and recipes for Clearstone (folder clearstone), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). Clearstone is a compliance, QA and process checklist workspace (SOC 2, HIPAA, Law 25, QA/QC, DR, AI safety) for apps going from MVP to production, with sign-offs, RBAC and an audit chain. Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# Clearstone: working on the app

**What it is:** the user's startup idea (2026-12-03), first shaped by pharma compliance questions (never
name a real client in the app, code, texts or commits). Software teams sign up, create a workspace, work a library plan (6 milestones, 32 global
checklists + 4 per-client ones, 406 items, 47 buyer questions), verify each other's ticks, sign off checklists,
add clients and print readiness reports. Areas: Overview, Plan, Checklist, Clients/Client, Questions, Report, Team,
Audit, Workspaces (Start), Landing (the startup website).

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\clearstone\` = the git clone of **github.com/arkulinskis/clearstone**, branch `master`.
  "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live: https://appclearstone.com
  (editor https://anvil.works/build/apps/UXWJASVPRTHHO2V2).
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026). Anvil's own agent
  skills describe the same model: `client-forms`, `data-models`, `server-code`, `client-modules`, `anvil-yaml`
  (github.com/anvil-works/anvil-agent-references; see APP_MAKER/ANVIL_NOTES.md, "Native Anvil Forms").
- **README.md** lists every feature. Keep it up to date.

**What the user wants:** design "Quarry Ledger": stone #f4f3ef + ink #1c2321, mineral green #1f6b55, brass
#c8902e for sign-off stamps; Instrument Serif (400 only) headings, Public Sans body, IBM Plex Mono for codes; 6px radius,
hairlines. Rules the user set: checklist words (Milestone -> Checklist -> Item, never epic/story); a checklist
sign-off and item ticks are INDEPENDENT (reports count a signed-off checklist as all done, items stay open; no rollup
either way); RBAC with a separate approve right; revoking it keeps past approvals; QA and QC first-class; very
detailed items plus global checklists; per-client sub-checklists (questionnaire, contracts, go-live, ongoing ops). Claude assumes
details and builds; Claude deploys. Mobile-first: every page must fit 390 px. Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `clearstone-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  session_guard.py         expired server session -> quiet reload at the same address (start() first in startup.py);
                           server_code/KeepAlive.py session_ping; test: python -I tools/session_test.py
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="Clearstone.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py clearstone` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.

## Clearstone recipes

- **Library text:** edit `content/part_*.json`, then `python -I tools/build_library.py` (checks codes, kinds, refs,
  covered_by, no dashes; writes server_code/library_data.py). Never renumber an item code: workspace state rows
  (item_state / list_state) point at codes. New items get new codes.
- **State model:** the library is code; workspaces store only state rows keyed by (org, client, code). client=None is
  the global plan. Custom items are item_state rows with `custom` = {title, detail, done_when, kind} and code
  `<LIST>.C<n>`.
- **Permissions:** `Workspace.ctx(need)` with need "edit" | "manage" | "approve"; every change calls `Workspace.log`
  (append-only chain in orgs.audit_head/audit_seq; HMAC-SHA256 'k1:' hashes when the App Secret `audit_key` is set,
  plain SHA-256 otherwise; `verify_audit` recomputes it). CSV exports pass cells through `Workspace.safe_cell`.
- **Compliance profile and frameworks (2026-12-07, the user's ask: "ISO and SOC 2 style compliances to tick",
  frameworks suggested from the business, not just location, driving the checklist):** `Frameworks.py` = intake
  QUESTIONS, `suggest(profile)` (tiers law/buyer/rec/later + reasons), `needed(code, profile, selected)` decides which
  checklists the profile controls, `apply_to_plan` switches them (na_reason prefix `Profile:`; never undoes a person's
  own n/a). `frameworks_data.py` = the catalogue; requirement codes live in req_state rows (never renumber). A
  requirement's met tick needs the approve right and is independent of its checklists. Before the intake is answered,
  AI and content checklists stay in scope. orgs.profile + orgs.frameworks hold the answers and the selection.
- **Lens (the user, 2026-12-07):** a client (health AI avatar company selling to pharma) needs to know what compliance
  its medical app needs. The flagship example is "Medical Advisor" (Sample.create_example); keep every company invented.
- **Reports rule:** `Plan.summarize` -> report_done = applicable if signed_off else done. Don't change it without the user.
- **Approved answers and answer rooms (new-dawn, 2026-12-25):** `answers.approved_text` / `room_rows.approved_text` is the only text a client
  ever sees; editing makes a draft beside it. `Rooms.open_room` / `ask_in_room` are the two public functions (token, optional code with a
  lockout): never return drafts, member names or evidence that isn't shared. `Match.py` is plain word matching: tune FOLD / STOP / LIGHT and the
  CLOSE / POSSIBLE limits, and keep "no match" better than a wrong one. `Sheets.fill_xlsx` edits the client's workbook as text, only empty cells.
- **Evidence shelf:** `Evidence.py`; one evidence row, many evidence_use rows; expired proof stops counting.
- **Round 2 (new-dawn, 2026-12-26):** `Docs.py` = every printed document (signer, versions in doc_versions, the draft mark on every page, own brand).
  Privacy assessments: `Pia.py` + `pia_data.py` (our own words after the CAI guide v3.1; section, page, link and read date on each part; never
  copy its text, never write "compliant"). Policies: `Policies.py` + `policy_data.py`; blanks stay visible, the mark returns when the text changes.
  Trust page: `Trust.py`; a published line shows its snapshot (`shown`), a certificate needs shared proof with an end date. `Controls.py` +
  `controls_data.py` = the shared map: clause numbers and our words only, it never ticks. `Changes.py` + `changes_data.py` = rule changes:
  only entries whose source you opened. `Reviews.py`: a review lapses when the checklist's words change; never invent a reviewer.
  `Deals.py` (#deadline) is a view of the plan and stores no order in it. `Consult.py` = the workspace list; check membership on every row.
- **Two people at once:** saves send the value the page showed (`old`, `n`, `rev`). Inside `@tables.in_transaction` read the row again by id.
- **Pack:** gate only through `Pack.unlocked(org, me)`; what was free on 2026-12-25 stays free.
- **Readiness arch:** `Components/Arch` + `theme/assets/cs-nd.js` (`CSArch.mount / layout / still`); one stone per checklist in scope.
  `Dialogs/StoneSet` lays the stone after a real sign-off.
- **Words people see:** Milestone > Checklist > Item (M1 to M6 are milestones), never epic or story.
- **CSS files:** cs-nd.css (New Dawn: open sections, ar- ev- rm- dk- ro-; round 2: pi- po- tr- tp- dl- mp- ch-), cs.css (shared), cs-plan.css (home/plan/checklist/items, prefixes hm- pl- ck- it-), cs-landing.css
  (ln- st-), cs-pages.css (cl- qu- rp- tm- lg-).

## Recipes

- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply clearstone <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## Gotchas

- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/clearstone.json`, then there
`python -I build.py clearstone && python -I install.py clearstone` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.
