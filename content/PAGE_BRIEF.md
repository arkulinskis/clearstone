# Clearstone page brief (for the agents building pages in parallel)

App folder: `C:\Users\arkvi\Documents\CLAUDE\clearstone` (native Anvil Forms, package name `Clearstone`).
Clearstone = compliance, QA and process for software going from MVP to production ("we validate apps").
First customers: health-AI companies selling to pharma and hospitals. The library: 6 milestones (M1 Foundations,
M2 Secure and recoverable, M3 Quality system, M4 Privacy and health data, M5 AI agent safety, M6 Audit and enterprise
ready) + per-client checklists (CQ-01 questionnaire, CL-01 contracts, CD-01 go-live, CO-01 ongoing ops); 36 checklists,
406 items, 47 buyer questions, 74 sources. Terms: Milestone -> Checklist -> Item (never epic/story).

## Read first
- `APP_MAKER\vendor\anvil-agent-references\skills\client-forms\SKILL.md` + `references/cheat-sheet.md`,
  `examples/repeating-panel-item-template.md`, `examples/custom-component.md` (APP_MAKER = C:\Users\arkvi\Documents\CLAUDE\APP_MAKER)
- `APP_MAKER\design\README.md` (design kit: no eyebrow labels, no gradient text, no rows of identical icon cards,
  motion tokens only, states for everything, 16px body, 390px phone)
- `.claude\skills\clearstone\SKILL.md` sections "How things are done here" + "Accessibility" (template patterns)
- Working examples in this app: `client_code/Pages/Profile`, `client_code/Pages/Admin`, `client_code/Items/UserRow`,
  `client_code/Components/Meter` (progress bar component: `<anvil-component type="Clearstone.Components.Meter" bind:value="..." prop:tone="good">`)
- Server API (read the modules, they are the contract; every page reply has "ws" -> call `state.set_ws(d["ws"])`):
  `server_code/Workspace.py`, `Plan.py`, `Clients.py`, `Questions.py`, `Reports.py`, `Library.py`.
- Client helpers: `client_code/state.py` (call, toast, ws(), can("edit"|"manage"|"approve"), short_date, ago, plural,
  set_attr, heading, live), `client_code/router.py` (go, href; PAGES already list every page).

## Rules
- Page = `client_code/Pages/<Name>/__init__.py` + `form_template.html` with
  `<anvil-form layout="Clearstone.Layouts.Shell"><anvil-block slot="content"><div class="ui-wrap">...`.
  Class takes `args=()` (URL parts after `#page/`). Title Label role `cs-title` + `state.heading(self.title, 1)`.
- Lists = RepeatingPanel + item Form in `client_code/Items/<Name>`; dialogs = `client_code/Dialogs/<Name>` opened with
  `alert(Form(), buttons=[], role="app-dialog")`, closed with `self.raise_event("x-close-alert", value=...)`.
  Item -> page events: `self.parent.raise_event("x-...")` + `panel.add_event_handler("x-...", fn)`.
  No HTML strings built in Python, no innerHTML loops.
- Roles render as `.anvil-role-<role>` classes (never plain `.x`). TextBox/DropDown put the role on the input itself.
- Every field has a `<label class="ui-field"><span>Caption</span>...</label>` or `state.set_control_attr(box, "aria-label", ...)`
  (after `.items` on DropDowns). One h1 per page.
- Look: Quarry Ledger (stone + ink, mineral green `--c-brand`, brass `--c-accent` for stamps; Instrument Serif headings
  at weight 400 only, Public Sans body, IBM Plex Mono for codes/numbers; 6px radius, hairlines, almost no shadow).
  Use the shared classes in `theme/assets/cs.css` (cs-head, cs-title role, cs-panel/-head/-body, cs-rows, cs-chip roles
  cs-ok/cs-part/cs-open/cs-na, cs-stamp, cs-stats/cs-stat, cs-filters + cs-filt/cs-on button roles, cs-code, cs-num,
  cs-big, cs-link, cs-empty) and the template's (ui-wrap, ui-row, ui-field, btn roles: btn, btn-primary, btn-ghost,
  btn-sm, btn-danger, ic-<icon>). Icons: `<i class="ic ic-name">`; names in theme/assets/icons.css (list, chart, file,
  flag, stamp, key, history, building, check, shield, lock, users, user, plus, edit, trash, download, print, search,
  filter, copy, link, chat, clock, calendar, info, arrow, back, chevron, external, refresh, sparkle, x, inbox, grid).
- Your CSS goes ONLY in your own file (named below), class names prefixed with your prefix. Transitions use
  `var(--dur-fast)`/`var(--ease-out)` etc., never `transition: all`, never `ease-in`, nothing over 300ms in the app.
- Copy: plain, specific, no buzzwords (streamline, empower, seamless, unlock, elevate...), NO em or en dashes anywhere.
  Buttons say what they do. Every list has an empty state; every page works at 390px.
- Do NOT run tools/check.py, tools/assets.py or tools/ui_test.py, and don't touch files outside your list.
  Validate your own files: `"C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\vendor\anvil-cli\node_modules\.bin\anvil.cmd" --json validate <file>`
  from the app folder (fix what it says; `typing` isn't available in client code; for dict data the validator infers
  badly, annotate `x: dict = ...`; `dict(self.dom_nodes)[key]` for dynamic keys; `getattr(obj, "method")()` for
  untyped calls).
- Never assign `window.$`. Comprehension variables leak in Skulpt: never name loop variables `t`, `_` or an import.
