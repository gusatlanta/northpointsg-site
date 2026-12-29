/* HUMAN_CHECK_v1 — Cloudflare Turnstile's "Verify you are human" box for this site's forms.
   Gus 11-27: bot requests full of random letters were reaching the team. 100X checks the box's
   token on /api/public/inquiry (INQUIRY_HUMAN_CHECK_v1 in the hundredx app.py) for every site on
   its list. The same file runs on Staff Financial, LawStaff, NorthPoint, Hire School Staff and
   IEP Staff (MedPoint has the same code inline in its js/main.js).

   The key is 100X's public Turnstile site key. This site's domain has to be on that key's hostname
   list in Cloudflare (the "100X sign-up" widget), or the box shows error 110200.

   In a form's submit handler:
     if (window.HumanCheck && HumanCheck.blocked(form)) return;   // box loaded, not passed: says so
     body.cf_turnstile_response = window.HumanCheck ? HumanCheck.token(form) : '';
     ...once the answer is read:
     if (window.HumanCheck && HumanCheck.refused(form, json)) { put the button back; return; }
   HumanCheck.attach(form) puts the box above the form's submit button, plus a hidden hp_website
   honeypot when the form has none. A form with data-human-check gets it on page load.
   The page never blocks more than the server: if the box can't load, the form still sends and
   100X decides. refused() also resets the box, because a token works only once. */
(function () {
  if (window.HumanCheck) return;
  var SITE_KEY = '0x4AAAAAAFVLCgI7uu3nWXEb';
  // Local testing only: ?tskey= swaps in one of Cloudflare's published test keys on localhost.
  try {
    if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) {
      SITE_KEY = new URLSearchParams(location.search).get('tskey') || SITE_KEY;
    }
  } catch (e) {}
  // LEAD_MATH_v1 (Gus 12-29): lead forms also ask a small sum from 100X. The answer travels inside the
  // box's field (token() adds it), so no form sends anything new. Not on the salary guide, and not on a
  // form attached with {math: false}.
  var MATH_URL = 'https://100xrecruiting.com/api/public/math-question';
  try {
    if (/^(localhost|127\.0\.0\.1)$/.test(location.hostname)) {
      MATH_URL = new URLSearchParams(location.search).get('mathurl') || MATH_URL;
    }
  } catch (e) {}
  var MATH_MSG = 'Please answer the math question, then send again.';
  var WAIT_MSG = 'Please complete the "Verify you are human" box above, then send again.';
  var LOAD_MSG = 'The "Verify you are human" box didn\'t load. Please refresh the page and try again.';
  var checks = [];
  var started = false;

  function find(form) {
    for (var i = 0; i < checks.length; i++) if (checks[i].form === form) return checks[i];
    return null;
  }
  function render(c) {
    if (c.id != null || !window.turnstile) return;
    // The normal box is 300px wide; on a narrower form (small phones) use the compact one.
    var narrow = c.box.clientWidth > 0 && c.box.clientWidth < 300;
    try {
      c.id = window.turnstile.render(c.box, {
        sitekey: SITE_KEY, theme: 'light', size: narrow ? 'compact' : 'normal', 'response-field': false,
        callback: function () { c.failed = null; c.msg.hidden = true; },
        'error-callback': function (code) {
          c.failed = code || 'error';
          // 1101xx / 1102xx: this domain isn't on the key (e.g. www.stafffinancialgroup.com,
          // which serves the Staff Financial site) or the key is wrong. That's our setup, not
          // the visitor: hide the box and let the form send as it did before; 100X decides.
          if (/^110[12]/.test(String(code))) { c.box.style.display = 'none'; c.msg.hidden = true; }
        }
      });
    } catch (e) { c.failed = 'render'; }
  }
  function start() {
    if (started) return;
    started = true;
    window.__humanCheckReady = function () { checks.forEach(render); };
    if (window.turnstile) { window.__humanCheckReady(); return; }
    var s = document.createElement('script');
    s.src = 'https://challenges.cloudflare.com/turnstile/v0/api.js?render=explicit&onload=__humanCheckReady';
    s.async = true;
    s.defer = true;
    s.onerror = function () { checks.forEach(function (c) { c.failed = c.failed || 'script'; }); };
    document.head.appendChild(s);
  }
  function show(c, text) { c.msg.textContent = text; c.msg.hidden = false; }

  // If 100X can't be reached the question stays hidden and the form still sends: 100X decides.
  function ask(c) {
    if (!c.math) return;
    var m = c.math;
    fetch(MATH_URL, { cache: 'no-store' })
      .then(function (r) { return r.json(); })
      .then(function (j) {
        if (!j || !j.token) return;
        m.token = j.token;
        m.text.textContent = j.question;
        m.input.value = '';
        m.row.style.display = 'block';
      })
      .catch(function () {});
  }
  function mathRow() {
    var row = document.createElement('label');
    row.className = 'math-check';
    row.style.cssText = 'display:none;margin:0 0 14px;font-weight:600;';
    var text = document.createElement('span');
    text.style.cssText = 'display:block;margin-bottom:4px;';
    var input = document.createElement('input');
    input.type = 'text';
    input.inputMode = 'numeric';
    input.autocomplete = 'off';
    input.maxLength = 3;
    input.style.cssText = 'width:110px;padding:8px 10px;border:1px solid #c7ced8;border-radius:8px;'
      + 'font:inherit;background:#fff;color:#1d2226;';
    row.appendChild(text);
    row.appendChild(input);
    return { row: row, text: text, input: input, token: '' };
  }

  function attach(form, opts) {
    if (!form) return null;
    var had = find(form);
    if (had) return had;
    opts = opts || {};
    if (!form.querySelector('input[name="hp_website"]')) {
      var hp = document.createElement('div');
      hp.setAttribute('aria-hidden', 'true');
      hp.style.cssText = 'position:absolute;left:-9999px;width:1px;height:1px;overflow:hidden;';
      hp.innerHTML = '<label>Leave this empty <input type="text" name="hp_website" tabindex="-1" autocomplete="off"></label>';
      form.appendChild(hp);
    }
    var before = opts.before
      || form.querySelector('button[type="submit"], input[type="submit"], button:not([type])')
      || null;
    var box = document.createElement('div');
    box.className = 'human-check';
    box.style.cssText = 'margin:4px 0 14px;min-height:65px;';
    var msg = document.createElement('p');
    msg.className = 'human-check-msg';
    msg.setAttribute('role', 'alert');
    msg.hidden = true;
    msg.style.cssText = 'color:#b42318;font-size:.88rem;font-weight:500;margin:-6px 0 12px;';
    var parent = before ? before.parentNode : form;
    var math = null;
    if (opts.math !== false && !/salary-guide/i.test(location.pathname)) {
      math = mathRow();
      parent.insertBefore(math.row, before);
    }
    parent.insertBefore(box, before);
    parent.insertBefore(msg, before);
    var c = { form: form, box: box, msg: msg, id: null, failed: null, math: math };
    checks.push(c);
    ask(c);
    start();
    if (window.turnstile) render(c);
    return c;
  }
  function boxToken(c) {
    try { return (c && c.id != null && window.turnstile && window.turnstile.getResponse(c.id)) || ''; }
    catch (e) { return ''; }
  }
  function token(form) {
    var c = find(form);
    var t = boxToken(c);
    if (t && c.math && c.math.token) t += '~math~' + c.math.token + '~' + c.math.input.value.trim();
    return t;
  }
  function blocked(form) {
    var c = find(form);
    if (!c) return false;
    if (c.math && c.math.token && !c.math.input.value.trim()) { show(c, MATH_MSG); return true; }
    if (!boxToken(c) && c.id != null && !c.failed) { show(c, WAIT_MSG); return true; }
    c.msg.hidden = true;
    return false;
  }
  function refused(form, json) {
    var c = find(form);
    if (!c) return false;
    try { if (c.id != null && window.turnstile) window.turnstile.reset(c.id); } catch (e) {}
    ask(c);   // a new sum for the next send
    if (json && json.error === 'human_check') {
      show(c, c.failed && json.reason !== 'math' ? LOAD_MSG : (json.message || WAIT_MSG));
      return true;
    }
    return false;
  }

  window.HumanCheck = { attach: attach, token: token, blocked: blocked, refused: refused };
  function auto() {
    var forms = document.querySelectorAll('form[data-human-check]');
    for (var i = 0; i < forms.length; i++) attach(forms[i]);
  }
  if (document.readyState === 'loading') document.addEventListener('DOMContentLoaded', auto);
  else auto();
})();
