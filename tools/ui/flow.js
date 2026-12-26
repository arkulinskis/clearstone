/* The main user journey, run inside the real app (Anvil App Server) by tools/ui_test.py through tools/live/drive.mjs.
   Resolves to {ok, log}. Keep log lines ASCII (the Windows console). ADD THE APP'S OWN JOURNEYS HERE as you build
   features: every page reached, every main button pressed, the result checked on screen. */
(async function () {
  const log = [], t0 = Date.now();
  const say = (m) => log.push(((Date.now() - t0) / 1000).toFixed(1) + 's ' + m);
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 20000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s);
  const $$ = (s) => Array.from(document.querySelectorAll(s));
  const byText = (sel, text) => $$(sel).find((e) => e.textContent.trim().replace(/\s+/g, ' ') === text);
  async function click(sel, text) {
    const el = await until(() => (text ? byText(sel, text) : $(sel)), sel + (text ? ' "' + text + '"' : ''));
    el.scrollIntoView({ block: 'center' });
    el.click();
    return el;
  }
  function type(input, value) {
    input.focus();
    input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true }));
    input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  async function page(hash, ready, what) {
    if (location.hash !== hash) window.UI_READY = false;  // the old page stays until the router runs
    location.hash = hash;
    await until(() => window.UI_READY && location.hash === hash && ready(), what || hash, 30000);
    await sleep(300);
  }
  const ok = (cond, msg) => { if (!cond) throw new Error('FAILED: ' + msg); say('ok   ' + msg); };

  try {
    // ---- landing (visitors)
    await page('#landing', () => $('.lp-hero'), 'landing');
    ok($('.lp-hero a[href="#auth/signup"]'), 'landing: hero with a sign-up link');
    ok($('.ui-header .ui-btn.primary'), 'landing: Get started in the header');

    // ---- members-only page sends visitors to sign in, then back
    await page('#profile', () => true);
    await until(() => window.UI_READY && $$('.au-card input').length >= 2, 'redirected to sign in');
    ok(true, 'a members-only page asks visitors to sign in');

    // ---- sign up
    await click('.au-card .ui-seg button', 'Create account');
    await until(() => $$('.au-card input[type=password]').length && $$('.au-card input').filter((i) => i.offsetParent).length >= 3, 'sign-up form');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]').filter((i) => i.offsetParent);
    type(inputs[0], 'Flow Tester'); type(inputs[1], 'flow' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]');
    if (tick && !tick.checked) tick.click();
    await click('.anvil-role-btn-block button', 'Create account');
    await until(() => location.hash === '#profile' && window.UI_READY && $('.pf-grid'), 'back on the page they wanted', 40000);
    ok(true, 'sign-up: signed in and sent on to the page they asked for');
    ok($('.anvil-role-avatar button') && /FT/.test($('.anvil-role-avatar button').textContent), 'header: account button with initials');

    // ---- no workspace yet: the overview sends you to Workspaces
    await page('#home', () => $('.st-form'), 'start page for a new account');
    ok(true, 'a new account lands on Workspaces (create or join)');
    type($('.st-form input[type=text], .st-form input:not([type])'), 'Flow Health AI');
    const ca = $('.st-checks input[type=checkbox]'); if (ca && !ca.checked) ca.click();
    const sb = $('.st-sample input[type=checkbox]'); if (sb && !sb.checked) sb.click();
    await click('button', 'Create workspace');
    await until(() => window.UI_READY && $('.hm-page') && $$('.hm-bq').length === 2, 'overview with sample progress', 60000);
    ok($('.sc-cta') && $('.sc-cta').offsetParent, 'overview: asks for the compliance profile');
    // ---- compliance profile: answers -> suggested frameworks -> plan scope
    await page('#scope', () => $('.sc-page') && $$('.sc-q').length === 8 && $$('.sc-sug').length > 10, 'compliance profile', 60000);
    ok(true, 'new workspace: the compliance profile with 8 questions and suggested frameworks');
    const optLabel = (t) => $$('.sc-opt label').find((l) => l.textContent.trim().startsWith(t));
    optLabel('Pharmaceutical').click();
    optLabel('Patients and caregivers').click();
    optLabel('Assesses symptoms').click();
    optLabel('Health information').click();
    optLabel('A large language model').click();
    await until(() => /medical device/i.test($('.sc-result').textContent) && /Your buyers will ask/.test($('.sc-result').textContent) && /Required by law/.test($('.sc-result').textContent), 'live suggestions', 30000);
    ok(/Required by law/.test($('.sc-result').textContent) && /Your buyers will ask/.test($('.sc-result').textContent), 'profile: frameworks grouped by tier, with the medical device warning');
    await click('.sc-apply button', 'Apply to my plan');
    await until(() => window.UI_READY && $('.fw-page') && $$('.fw-card').length > 10, 'frameworks page', 60000);
    ok(/SOC 2/.test($('.fw-page').textContent) && /Medical device/.test($('.fw-page').textContent), 'frameworks: SOC 2 and medical device rules in the plan');
    $$('.fw-card').find((a) => /SOC 2/.test(a.textContent)).click();
    await until(() => window.UI_READY && $$('.fw-req').length === 15, 'SOC 2 requirements', 30000);
    $('.fw-req .qu-top').click();
    await until(() => $$('.fw-req .cl-list').length > 0, 'requirement opened');
    await click('.fw-req button', 'Mark met');
    await until(() => $('.cs-reason textarea'), 'mark met dialog');
    type($('.cs-reason textarea'), 'Board charter signed');
    await click('.cs-reason .anvil-role-btn-primary button', 'Mark met');
    await until(() => $('.fw-stats').textContent.indexOf('1/15') >= 0, 'requirement met', 30000);
    ok(true, 'framework: a requirement marked met with a note');
    await page('#home', () => $('.hm-page') && $$('.hm-bq').length === 2, 'overview with sample progress', 60000);
    ok($$('.anvil-role-hm-fws .fw-card').length > 5, 'overview: frameworks in scope');
    ok(/Flow Health AI/.test($('.hm-page').textContent), 'workspace created with sample progress');
    ok(/Is our data secure/.test($('.hm-page').textContent) && /crash/.test($('.hm-page').textContent), 'overview: the two big buyer questions');
    ok($$('.hm-ms').length === 6, 'overview: six milestones');
    ok($('.hm-page a[href^="#client/"]'), 'overview: sample clients');

    // ---- plan: milestones, filters
    await page('#plan', () => $$('.pl-ms').length === 6, 'plan');
    ok($$('.pl-row').length >= 30, 'plan: every checklist listed (' + $$('.pl-row').length + ')');
    await click('.anvil-role-cs-filt button', 'HIPAA');
    await until(() => $$('.pl-row').length > 0 && $$('.pl-row').length < 32, 'HIPAA filter');
    ok(true, 'plan: framework filter (' + $$('.pl-row').length + ' HIPAA checklists)');
    await click('.anvil-role-cs-filt button', 'All');
    await until(() => $$('.pl-row').length >= 30, 'all again');

    // ---- checklist: tick, details, evidence, sign-off, reopen
    await page('#list/PEN-01', () => $$('.it').length >= 8, 'checklist PEN-01');
    ok(/Independent penetration test/i.test($('.ck-page').textContent) || $('.anvil-role-cs-title'), 'checklist page: title');
    const firstOpen = () => $$('.it').find((i) => !i.classList.contains('done') && !i.classList.contains('na'));
    const target = firstOpen();
    const code = target.querySelector('.anvil-role-cs-code').textContent.trim();
    target.querySelector('.anvil-role-cs-tick button').click();
    await until(() => { const row = $$('.it').find((i) => i.querySelector('.anvil-role-cs-code').textContent.trim() === code); return row && row.classList.contains('done'); }, 'item ticked');
    ok(true, 'checklist: tick an item (' + code + ')');
    const row = () => $$('.it').find((i) => i.querySelector('.anvil-role-cs-code').textContent.trim() === code);
    ok(/Ticked by Flow Tester/.test(row().textContent), 'checklist: who ticked it shows');
    row().querySelector('.anvil-role-it-more button').click();
    await until(() => row().classList.contains('open') && row().querySelector('textarea'), 'details open');
    ok(/maker-checker/.test(row().textContent), 'checklist: maker-checker rule shown to the person who ticked');
    ok(!Array.from(row().querySelectorAll('button')).some((b2) => b2.offsetParent && b2.textContent.trim() === 'Verify'), 'checklist: you cannot verify your own tick');
    type(row().querySelector('textarea'), 'Pen test report link: drive/security/pentest-2026.pdf');
    Array.from(row().querySelectorAll('button')).find((b2) => /Save details/.test(b2.textContent)).click();
    await until(() => /evidence attached/.test(row().textContent), 'evidence saved');
    ok(row().classList.contains('open'), 'checklist: details stay open after saving');
    const ticked = $$('.it.done').length;
    await click('.ck-side button', 'Sign off this checklist');
    await until(() => $('.cs-reason textarea'), 'sign-off dialog');
    type($('.cs-reason textarea'), 'Scoping signed off by the CTO');
    await click('.cs-reason .anvil-role-btn-primary button', 'Sign off');
    await until(() => $('.ck-signed') && $('.ck-signed').offsetParent && /Signed off/i.test($('.ck-side').textContent), 'signed off');
    await click('.cl-dialog button, .anvil-modal-dialog button', 'Keep working');   // the stone goes in after a sign-off
    ok($$('.it.done').length === ticked, 'sign-off: no item got ticked by it (independent)');
    ok(/100%/.test($('.ck-side').textContent), 'sign-off: counts as 100% in reports');
    await click('.ck-side button', 'Reopen sign-off');
    await until(() => $('.cs-reason textarea'), 'reopen dialog');
    type($('.cs-reason textarea'), 'Scope changed');
    await click('.cs-reason .anvil-role-btn-primary button', 'Reopen');
    await until(() => $$('.ck-side button').some((b2) => b2.offsetParent && /Sign off this checklist/.test(b2.textContent)), 'reopened');
    ok(true, 'sign-off can be reopened with a reason');
    // custom item
    await click('.ck-items button', 'Add an item');
    await until(() => $('.cs-addcheck input'), 'add item dialog');
    type($('.cs-addcheck input'), 'Retest the prompt-injection fixes');
    await click('.cs-addcheck .anvil-role-btn-primary button');
    await until(() => /Retest the prompt-injection fixes/.test($('.ck-items').textContent), 'custom item added');
    ok(/Added by your team/.test($('.ck-items').textContent), 'checklist: add your own item');
    // filters
    await click('.ck-items .anvil-role-cs-filt button', 'QC');
    await until(() => $$('.it').every((i) => /QC/.test(i.querySelector('.anvil-role-cs-kind').textContent)), 'QC filter');
    ok(true, 'checklist: kind filter (QC)');

    // ---- clients: add one, open it, its four checklists
    await page('#clients', () => $('.ui-wrap') && $$('button').some((b2) => /Add a client/.test(b2.textContent)), 'clients');
    const nClients = $$('a[href^="#client/"]').length;
    ok(nClients >= 2, 'clients: sample clients listed (' + nClients + ')');
    await click('button', 'Add a client');
    await until(() => $('.cl-dialog input'), 'client dialog');
    type($('.cl-dialog input'), 'Flow Test Pharma');
    await click('.cl-dialog button', 'Add client');
    await until(() => !$('.cl-dialog') && location.hash.indexOf('#client/') === 0 && window.UI_READY && /Flow Test Pharma/.test(document.body.textContent) && $$('a[href^="#list/"]').length >= 4, 'client page of the new client', 30000);
    ok(true, 'clients: add a client, its page opens');
    ok($$('a[href^="#list/CQ-01/"]').length && $$('a[href^="#list/CD-01/"]').length, 'client page: its own questionnaire and go-live checklists');
    const cq = $('a[href^="#list/CQ-01/"]').getAttribute('href');
    await page(cq, () => $$('.it').length >= 8, 'client questionnaire checklist');
    ok(/Clients/.test($('.cs-crumb').textContent), 'client checklist: breadcrumb back to the client');

    // ---- buyer questions
    await page('#questions', () => $$('.qu-row').length >= 40, 'questions');
    ok(/Is our data secure/.test($$('.qu-row')[0].textContent), 'questions: Q-01 first');
    const qa = $('.qu-answer textarea');
    if (qa) {
      type(qa, 'Encrypted at rest and in transit, hosted in Canada, tested restores.');
      await click('.qu-answer button', 'Save answer');
      await until(() => /Flow Tester/.test($('.qu-answer').closest('.qu-row').textContent), 'answer saved');
      ok(true, 'questions: save your answer');
    }

    await click('.qu-pack button', 'Download answer pack');
    await until(() => /Answer pack downloaded/.test(document.body.textContent), 'answer pack downloaded', 30000);
    ok(true, 'questions: download the answer pack');

    // ---- report
    await page('#report', () => $('.rp-page') && /counts as/i.test($('.rp-page').textContent), 'report');
    ok(/Northwind|Flow Health AI/.test($('.rp-page').textContent), 'report: workspace name');

    // ---- team: invite code
    await page('#team', () => $$('button').some((b2) => /Create invite code/.test(b2.textContent)), 'team');
    await click('button', 'Create invite code');
    await until(() => /CS-[A-Z0-9]{8}/.test(document.body.textContent), 'invite code');
    ok(true, 'team: invite code created');

    // ---- audit: chain verifies
    await page('#audit', () => $$('.lg-table .anvil-role-cs-code, .lg-table [class*=lg-]').length > 3, 'audit');
    await click('button', 'Verify the chain');
    await until(() => /intact|unbroken|verified|checked/i.test(document.body.textContent.split('Verify the chain').pop()), 'chain verified');
    ok(!/changed after|missing or out of order/i.test(document.body.textContent), 'audit: the hash chain is intact');

    // ---- the Medical Advisor example
    await page('#start', () => $('.st-example'), 'workspaces');
    await click('.st-example button', 'Open the example');
    await until(() => window.UI_READY && $('.hm-page') && /Medical Advisor/.test($('.hm-page').textContent) && $$('.anvil-role-hm-fws .fw-card').length >= 10, 'example overview', 60000);
    ok(/Northbridge Pharma/.test($('.hm-page').textContent), 'example: Medical Advisor with its pharma client');

    // ---- profile: change the name
    await page('#profile', () => $('.pf-grid'), 'profile');
    type($('.pf-grid input'), 'Flow Tester Two');
    await click('.pf-grid .anvil-role-btn-primary button', 'Save');
    await until(() => /Flow Tester Two/.test($('.pf-head').textContent), 'name saved');
    ok(true, 'profile: name saved');

    // ---- light / dark switch in the account menu
    await click('.anvil-role-avatar button');
    await click('.ui-menu .ui-seg button', 'Dark');
    ok(document.documentElement.classList.contains('ui-dark'), 'menu: Dark switches the theme');
    await click('.ui-menu .ui-seg button', 'Auto');

    // ---- sign out
    await click('.ui-menu button', 'Sign out');
    await until(() => location.hash === '#landing' && window.UI_READY && $('.ui-header .ui-btn.primary'), 'signed out');
    ok(true, 'sign out: back to the landing page as a visitor');

    say('PASSED');
    return { ok: true, log: log };
  } catch (e) {
    say(String(e && e.message || e));
    return { ok: false, log: log };
  }
})();
