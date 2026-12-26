/* For screenshots of member pages: sign up a fresh account and add one item. Resolves to window.SEED.
   Extend it so every member page has something to show (the app's own main objects). */
(async function () {
  const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
  async function until(fn, what, ms) {
    const end = Date.now() + (ms || 30000);
    while (Date.now() < end) { try { const v = fn(); if (v) return v; } catch (e) {} await sleep(150); }
    throw new Error('timed out waiting for: ' + what);
  }
  const $ = (s) => document.querySelector(s), $$ = (s) => Array.from(document.querySelectorAll(s));
  function type(input, value) {
    input.focus(); input.value = value;
    input.dispatchEvent(new Event('input', { bubbles: true })); input.dispatchEvent(new Event('change', { bubbles: true }));
  }
  try {
    if (location.hash !== '#auth/signup') window.UI_READY = false;
    location.hash = '#auth/signup';
    await until(() => window.UI_READY && $$('.au-card input').length >= 3, 'sign-up');
    const inputs = $$('.au-card input[type=text], .au-card input[type=email], .au-card input[type=password]');
    type(inputs[0], 'Sam Rivera'); type(inputs[1], 'shots' + Date.now() + '@example.com'); type(inputs[2], 'Hb-' + Math.random().toString(36).slice(2) + '-Kq7');
    const tick = $('.au-card input[type=checkbox]'); if (tick && !tick.checked) tick.click();
    $$('.anvil-role-btn-block button').find((b) => /Create account/.test(b.textContent)).click();
    await until(() => location.hash === '#home' && window.UI_READY, 'home', 60000);
    window.UI_READY = false; location.hash = '#start';
    await until(() => window.UI_READY && $('.st-form input[type=text], .st-form input:not([type])'), 'start page', 30000);
    const nm = $('.st-form input[type=text], .st-form input:not([type])');
    type(nm, 'Northwind Health AI');
    const ca = $('.st-checks input[type=checkbox]'); if (ca && !ca.checked) ca.click();
    const sb = $('.st-sample input[type=checkbox]'); if (sb && !sb.checked) sb.click();
    $$('button').find((b) => /Create workspace/.test(b.textContent)).click();
    await until(() => window.UI_READY && $('.hm-page a[href^="#client/"]'), 'sample overview', 60000);
    window.SEED = { home: '#home', client: $('.hm-page a[href^="#client/"]').getAttribute('href') };
    window.UI_READY = false; location.hash = '#rooms';
    await until(() => window.UI_READY && $('.rm-item[href^="#desk/"]'), 'sample answer room', 30000);
    window.SEED.desk = $('.rm-item').getAttribute('href');
    window.UI_READY = false; location.hash = window.SEED.desk;
    await until(() => window.UI_READY && $$('.dk').length > 5 && $('.dk-link a[href^="#room/"]'), 'answer desk', 30000);
    window.SEED.room = $('.dk-link a[href^="#room/"]').getAttribute('href');
    const hop = async (hash, sel, key) => {   // open a page, note the address its first matching link leads to
      window.UI_READY = false; location.hash = hash;
      const a = await until(() => window.UI_READY && $(sel), hash, 30000);
      if (key) window.SEED[key] = a.getAttribute('href').replace(/^.*#/, '#');
    };
    await hop('#privacy', '.pi-page a[href^="#pia/"]', 'pia');
    window.SEED.pia_risks = window.SEED.pia.split('/').slice(0, 2).join('/') + '/risks';
    window.SEED.pia_end = window.SEED.pia.split('/').slice(0, 2).join('/') + '/approve';
    window.SEED.pia_need = window.SEED.pia.split('/').slice(0, 2).join('/') + '/need';
    window.SEED.policy = '#policy/privacy/fr';
    await hop('#trustdesk', '.dk-link a[href*="#trust/"]', 'trust');
    return window.SEED;
  } catch (e) {
    return { error: String(e && e.message || e) };
  }
})();
