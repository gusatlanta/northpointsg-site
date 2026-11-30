/* Hire talent search (HIRE_TALENT_RESULTS_v1).
   Two pages share this file:
   - /hire-talent is the start page: a job title box with suggestions. A search opens
     /hire-talent/results?title=...
   - /hire-talent/results runs the search. Same logic as Staff Financial's
     hire-talent/results page, with field=exec (sales, marketing and HR titles) where
     Staff Financial sends its accounting-only flag. It reads the public candidate search on
     100xrecruiting.com across the whole database, shows a progress bar while it loads,
     prints "Top 9 of 11,287 candidates", and filters by location (a new search for that
     place), skills, education and years (in the browser). Up to five people can be picked
     for the "Let's talk about your shortlist" banner, which fills the Get Started form on
     the same page (js/np-pages.js sends it to the 100X inquiry API).
   Cards show only what the public search returns: no names, employers or schools. */
(function () {
  var API = 'https://100xrecruiting.com/api/public/candidates/search';
  var TITLES_URL = 'https://100xrecruiting.com/api/public/search-titles';
  var FIELD = 'exec';
  var RESULTS_PATH = '/hire-talent/results';
  var SHOW = 9;
  var MAX_SELECT = 5;
  var MAX_PAGES = 8;
  var TITLE_WAIT = 200;
  var RANK_KEYS = ['rank', 'grade', 'abc', 'abc_rank', 'candidate_rank', 'letter', 'letter_grade', 'recruiter_rank', 'assessment', 'rating'];
  var CITIES = ['Alpharetta, GA','Atlanta, GA','Decatur, GA','Duluth, GA','Duluth, MN','Johns Creek, GA','Kennesaw, GA','Lawrenceville, GA','Marietta, GA','Norcross, GA','Roswell, GA','Sandy Springs, GA','Smyrna, GA','Suwanee, GA','Woodstock, GA','Austin, TX','Boston, MA','Charlotte, NC','Chicago, IL','Dallas, TX','Denver, CO','Detroit, MI','Durham, NC','Houston, TX','Jacksonville, FL','Los Angeles, CA','Miami, FL','Minneapolis, MN','Nashville, TN','New York, NY','Philadelphia, PA','Phoenix, AZ','Portland, OR','Raleigh, NC','San Antonio, TX','San Diego, CA','San Francisco, CA','Seattle, WA','Tampa, FL','Washington, DC'];
  var BRIEF = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>';
  var CAP = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c0 1 2.5 3 6 3s6-2 6-3v-5"/></svg>';
  var BADGE = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round"><path d="M3.85 8.62a4 4 0 0 1 4.78-4.77 4 4 0 0 1 6.74 0 4 4 0 0 1 4.78 4.78 4 4 0 0 1 0 6.74 4 4 0 0 1-4.77 4.78 4 4 0 0 1-6.75 0 4 4 0 0 1-4.78-4.77 4 4 0 0 1 0-6.76Z"/><path d="m9 12 2 2 4-4"/></svg>';

  var form = document.getElementById('hireForm');
  var field = document.getElementById('htField');
  var input = document.getElementById('jobTitle');
  var clearBtn = document.getElementById('htClear');
  var suggest = document.getElementById('htSuggest');
  if (!form || !input || !suggest) return;

  var grid = document.getElementById('htGrid');
  var onResults = !!grid;

  /* ---------- shared: the job title box and its suggestions ---------- */
  var titleTimer = 0;
  var titleAbort = null;
  var active = -1;

  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function escReg(s) { return s.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }
  function words(q) { return String(q || '').toLowerCase().trim().split(/\s+/).filter(Boolean); }
  function bold(title, q) {
    var ws = words(q);
    if (!ws.length) return esc(title);
    var re = new RegExp('(' + ws.map(escReg).join('|') + ')', 'ig');
    var out = '';
    var last = 0;
    String(title).replace(re, function (m, _g, i) {
      out += esc(String(title).slice(last, i)) + '<strong>' + esc(m) + '</strong>';
      last = i + m.length;
      return m;
    });
    return out + esc(String(title).slice(last));
  }
  function syncField() {
    var on = !!input.value.trim();
    if (field) field.classList.toggle('has-value', on);
    if (clearBtn) clearBtn.hidden = !on;
  }
  function plainTitle(value) {
    var text = '';
    var fromDict = false;
    if (typeof value === 'string') text = value;
    else if (value && typeof value === 'object') {
      fromDict = true;
      if (typeof value.name === 'string') text = value.name;
      else if (typeof value.title === 'string') text = value.title;
      else if (typeof value.label === 'string') text = value.label;
    }
    text = String(text || '').replace(/\s+/g, ' ').trim();
    if (!text) return '';
    if (/[{[\]]/.test(text) || /['"]\s*(?:name|title)\s*['"]\s*:/i.test(text)) {
      var match = text.match(/['"]\s*(?:name|title)\s*['"]\s*:\s*['"]([^'"]+)/i);
      if (!match) return '';
      text = match[1].replace(/\s+/g, ' ').trim();
      fromDict = true;
    }
    if (fromDict && text && text === text.toLowerCase()) {
      text = text.replace(/\b([a-z])/g, function (letter) { return letter.toUpperCase(); });
    }
    if (!text || text.length < 2) return '';
    if (/[{}[\]<>]/.test(text) || /['"]\s*:/.test(text)) return '';
    if (!/[A-Za-z]/.test(text)) return '';
    if (/^(null|none|undefined|nan|n\/a)$/i.test(text)) return '';
    return text.slice(0, 90);
  }
  function titlesFrom(data) {
    var list = [];
    if (Array.isArray(data)) list = data;
    else if (data && Array.isArray(data.titles)) list = data.titles;
    else if (data && Array.isArray(data.results)) list = data.results;
    else if (data && Array.isArray(data.items)) list = data.items;
    var out = [];
    var seen = {};
    list.forEach(function (item) {
      var text = plainTitle(item);
      var key = text.toLowerCase();
      if (!text || seen[key]) return;
      seen[key] = true;
      out.push(text);
    });
    return out;
  }
  function fetchTitles(q, signal) {
    var opts = { headers: { Accept: 'application/json' }, signal: signal };
    var primary = TITLES_URL + '?q=' + encodeURIComponent(q) + '&field=' + FIELD;
    return fetch(primary, opts).then(function (r) {
      if (!r.ok) throw new Error('titles');
      return r.json();
    }).then(function (data) {
      var list = titlesFrom(data);
      if (!list.length) throw new Error('empty');
      return list;
    }).catch(function (err) {
      if (err && err.name === 'AbortError') throw err;
      if (signal && signal.aborted) {
        var aborted = new Error('aborted');
        aborted.name = 'AbortError';
        throw aborted;
      }
      /* The title list is down or empty: fall back to the titles of real matches. */
      var catalog = API + '?field=' + FIELD + '&per=20&title=' + encodeURIComponent(q);
      return fetch(catalog, opts).then(function (r) {
        if (!r.ok) throw new Error('catalog');
        return r.json();
      }).then(function (data) { return titlesFrom(data && data.results); });
    });
  }
  function cancelTitles() {
    window.clearTimeout(titleTimer);
    titleTimer = 0;
    if (titleAbort) {
      titleAbort.abort();
      titleAbort = null;
    }
  }
  function closeSuggest() {
    active = -1;
    suggest.hidden = true;
    suggest.innerHTML = '';
    input.setAttribute('aria-expanded', 'false');
    input.removeAttribute('aria-activedescendant');
  }
  function markActive() {
    var opts = suggest.querySelectorAll('[role="option"]');
    opts.forEach(function (el, i) { el.classList.toggle('is-active', i === active); });
    if (opts[active]) {
      opts[active].scrollIntoView({ block: 'nearest' });
      input.setAttribute('aria-activedescendant', opts[active].id);
    }
  }
  function showTitles(q) {
    var needle = String(q || '').trim();
    if (needle.length < 2 || input.value.trim() !== needle) { closeSuggest(); return; }
    titleAbort = typeof AbortController !== 'undefined' ? new AbortController() : null;
    var signal = titleAbort ? titleAbort.signal : undefined;
    fetchTitles(needle, signal).then(function (hits) {
      if (input.value.trim() !== needle) return;
      var low = needle.toLowerCase();
      hits.sort(function (a, b) {
        var as = a.toLowerCase() === low ? 0 : a.toLowerCase().indexOf(low) === 0 ? 1 : 2;
        var bs = b.toLowerCase() === low ? 0 : b.toLowerCase().indexOf(low) === 0 ? 1 : 2;
        return as - bs || a.localeCompare(b);
      });
      hits = hits.slice(0, 8);
      if (!hits.length) { closeSuggest(); return; }
      active = -1;
      suggest.innerHTML = hits.map(function (t, i) {
        return '<button type="button" role="option" id="ht-opt-' + i + '" data-title="' + esc(t) + '">' + bold(t, needle) + '</button>';
      }).join('');
      suggest.hidden = false;
      input.setAttribute('aria-expanded', 'true');
    }).catch(function (err) {
      if (err && err.name === 'AbortError') return;
      if (input.value.trim() === needle) closeSuggest();
    });
  }
  function scheduleTitles() {
    cancelTitles();
    syncField();
    var needle = input.value.trim();
    if (needle.length < 2) { closeSuggest(); return; }
    titleTimer = window.setTimeout(function () { showTitles(needle); }, TITLE_WAIT);
  }
  function chooseTitle(title) {
    cancelTitles();
    input.value = title;
    syncField();
    closeSuggest();
    go(title);
  }
  /* The start page opens the results page; the results page searches in place. */
  function go(q) {
    q = String(q || '').trim();
    if (onResults) { searchHere(q); return; }
    if (!q) { input.focus(); return; }
    location.href = RESULTS_PATH + '?title=' + encodeURIComponent(q);
  }

  input.addEventListener('input', scheduleTitles);
  input.addEventListener('keydown', function (e) {
    var opts = suggest.querySelectorAll('[role="option"]');
    if (e.key === 'ArrowDown' && opts.length) {
      e.preventDefault();
      active = Math.min(opts.length - 1, active + 1);
      markActive();
    } else if (e.key === 'ArrowUp' && opts.length) {
      e.preventDefault();
      active = Math.max(0, active - 1);
      markActive();
    } else if (e.key === 'Escape') {
      closeSuggest();
    } else if (e.key === 'Enter' && active >= 0 && opts[active]) {
      e.preventDefault();
      chooseTitle(opts[active].getAttribute('data-title'));
    }
  });
  suggest.addEventListener('click', function (e) {
    var btn = e.target.closest('[data-title]');
    if (btn) chooseTitle(btn.getAttribute('data-title'));
  });
  if (clearBtn) {
    clearBtn.addEventListener('click', function () {
      cancelTitles();
      input.value = '';
      syncField();
      closeSuggest();
      input.focus();
    });
  }
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    cancelTitles();
    closeSuggest();
    go(input.value.trim());
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('.ht-combo')) closeSuggest();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closeSuggest();
  });

  syncField();
  if (!onResults) return;

  /* ---------- the results page ---------- */
  var countEl = document.getElementById('htCount');
  var emptyEl = document.getElementById('htEmpty');
  var filters = document.getElementById('htFilters');
  var eduFilter = document.getElementById('htEduPill');
  var locInput = document.getElementById('htLoc');
  var locSuggest = document.getElementById('htLocSuggest');
  var skillOpts = document.getElementById('htSkillOpts');
  var skillMsg = document.getElementById('htSkillMsg');
  var bannerEl = document.getElementById('htBanner');
  var connectEl = document.getElementById('htConnect');
  var limitEl = document.getElementById('htLimit');
  var titleEl = document.getElementById('rsTitle');
  var askForm = document.getElementById('getStartedForm');
  var applied = { loc: '', skills: [], edu: [], years: [] };
  var selected = [];
  var picked = {};
  var allRows = [], lastTotal = null, lastFloor = false, loadedAll = false, currentQ = '', runNo = 0, loading = false;

  /* SEARCH_PROGRESS_v1: the bar creeps while the first answer is on its way (a cold search can
     take several seconds), then steps forward with each page of 100 and fills when the cards show. */
  var progEl = document.getElementById('htProgress');
  var progBar = progEl ? progEl.querySelector('.ht-progress-bar') : null;
  var progHide = 0, progTick = 0, progVal = 0;
  function drawProgress() {
    var v = Math.max(0, Math.min(100, Math.round(progVal)));
    progBar.style.width = v + '%';
    progEl.setAttribute('aria-valuenow', String(v));
  }
  function startProgress() {
    if (!progEl || !progBar) return;
    window.clearTimeout(progHide);
    window.clearInterval(progTick);
    progEl.hidden = false;
    progVal = 4;
    drawProgress();
    /* quick at first, slower as it nears 90%, so a slow first answer never looks stuck */
    progTick = window.setInterval(function () { progVal += (90 - progVal) * 0.05; drawProgress(); }, 200);
  }
  function stepProgress(pct) {
    if (!progEl || !progBar || progEl.hidden) return;
    progVal = Math.max(progVal, pct);
    drawProgress();
  }
  function endProgress() {
    if (!progEl || !progBar || progEl.hidden) return;
    window.clearInterval(progTick);
    progVal = 100;
    drawProgress();
    progHide = window.setTimeout(function () { progEl.hidden = true; progVal = 0; drawProgress(); }, 450);
  }
  function stopProgress() {
    if (!progEl || !progBar) return;
    window.clearTimeout(progHide);
    window.clearInterval(progTick);
    progEl.hidden = true;
    progVal = 0;
    drawProgress();
  }
  function fmtCount(n) { return Number(n).toLocaleString('en-US'); }

  function setHeading(q) {
    if (!titleEl) return;
    titleEl.textContent = '';
    if (q) {
      titleEl.appendChild(document.createTextNode('Available '));
      var b = document.createElement('b');
      b.textContent = q;
      titleEl.appendChild(b);
      titleEl.appendChild(document.createTextNode(' talent for hire'));
      document.title = q + ' talent for hire | NorthPoint Search Group';
    } else {
      titleEl.textContent = 'Discover Your Next Hire';
      document.title = 'Discover Your Next Hire | NorthPoint Search Group';
    }
  }
  function searchHere(q) {
    var next = new URLSearchParams(location.search);
    if (q) next.set('title', q);
    else next.delete('title');
    var query = next.toString();
    history.replaceState(null, '', RESULTS_PATH + (query ? '?' + query : ''));
    setHeading(q);
    if (q) run(q);
    else {
      runNo++;
      loading = false;
      allRows = [];
      lastTotal = null;
      currentQ = '';
      stopProgress();
      countEl.textContent = 'Type a job title to see who is ready to interview.';
      grid.textContent = '';
      emptyEl.hidden = true;
      if (bannerEl) bannerEl.hidden = true;
    }
  }

  function textOf(value) {
    if (typeof value === 'number' && isFinite(value)) return String(value);
    if (typeof value !== 'string') return '';
    return value.replace(/\s+/g, ' ').trim();
  }
  function yearKey(value) {
    var n = parseInt(value, 10);
    if (!isFinite(n)) return '';
    if (n <= 2) return '0-2';
    if (n <= 5) return '3-5';
    if (n <= 10) return '6-10';
    if (n <= 15) return '11-15';
    return '16+';
  }
  function filterLabels(value) {
    return (Array.isArray(value) ? value : []).map(function (entry) {
      return textOf(typeof entry === 'string' ? entry : entry && entry.name);
    }).filter(Boolean);
  }
  function skillKey(value) { return value.toLowerCase(); }
  function eduLevel(c) {
    var raw = c && (c.education_level || c.degree || c.education || c.edu || '');
    if (Array.isArray(raw)) raw = raw[0] || '';
    if (raw && typeof raw === 'object') raw = raw.level || raw.degree || raw.name || '';
    var text = textOf(raw);
    if (!text) return '';
    var low = text.toLowerCase();
    if (/doctor|ph\.?d/.test(low)) return 'Doctorate';
    if (/master|mba|m\.s\.|m\.b\.a/.test(low)) return 'Masters';
    if (/bachelor|b\.s\.|b\.a\.|b\.b\.a/.test(low)) return 'Bachelors';
    if (/associate/.test(low)) return 'Associates';
    if (/certif/.test(low)) return 'Certification';
    if (text.length <= 20 && !/university|college|school|institute/i.test(text)) return text;
    return '';
  }
  function certList(c) {
    var raw = c && (c.certifications || c.certs || c.certificates);
    if (typeof raw === 'string') raw = raw.split(/[,;]/);
    if (!Array.isArray(raw)) return [];
    var out = [];
    raw.forEach(function (item) {
      var name = '';
      if (typeof item === 'string') name = item;
      else if (item && typeof item.name === 'string') name = item.name;
      name = textOf(name);
      if (!name || name.length > 40 || /university|college|school|institute/i.test(name)) return;
      if (out.indexOf(name) < 0) out.push(name);
    });
    return out.slice(0, 4);
  }
  function hasEducation(rows) {
    return rows.some(function (c) { return !!eduLevel(c) || certList(c).length > 0; });
  }
  function matchRow(c) {
    if (applied.skills.length) {
      var have = {};
      filterLabels(c.skills).concat(filterLabels(c.systems)).forEach(function (s) { have[skillKey(s)] = 1; });
      if (!applied.skills.some(function (s) { return have[skillKey(s)]; })) return false;
    }
    if (applied.years.length) {
      var key = yearKey(c.years);
      if (!key || applied.years.indexOf(key) < 0) return false;
    }
    if (applied.edu.length) {
      var level = eduLevel(c).toLowerCase();
      var hit = applied.edu.some(function (v) {
        if (v === 'certification') return level === 'certification' || certList(c).length > 0;
        return level === String(v).toLowerCase();
      });
      if (!hit) return false;
    }
    return true;
  }
  function realOn() { return !!(applied.skills.length || applied.edu.length || applied.years.length); }
  function cardId(c) {
    var id = c && (c.ref != null ? c.ref : c.id);
    if (typeof id === 'number' && isFinite(id)) id = String(Math.trunc(id));
    if (typeof id !== 'string') return '';
    id = id.trim();
    return /^[A-Za-z0-9][A-Za-z0-9._-]{0,80}$/.test(id) ? id : '';
  }
  function rankLetter(c) {
    if (!c || typeof c !== 'object') return '';
    for (var i = 0; i < RANK_KEYS.length; i++) {
      if (!Object.prototype.hasOwnProperty.call(c, RANK_KEYS[i])) continue;
      var v = c[RANK_KEYS[i]];
      if (v && typeof v === 'object') v = v.rank || v.grade || v.letter || v.value || '';
      var s = String(v == null ? '' : v).trim().toUpperCase();
      var m = s.match(/^[ABC][+-]?$/);
      if (m) return m[0].charAt(0);
    }
    return '';
  }
  function starRating(c) {
    if (!c || typeof c !== 'object') return null;
    var keys = ['star_rating', 'stars', 'star'];
    for (var i = 0; i < keys.length; i++) {
      if (!Object.prototype.hasOwnProperty.call(c, keys[i])) continue;
      var v = c[keys[i]];
      if (typeof v === 'string' && /^\d+(\.\d+)?$/.test(v.trim())) v = Number(v.trim());
      if (typeof v === 'number' && isFinite(v) && v >= 0 && v <= 5) return Math.round(v * 10) / 10;
    }
    if (typeof c.rating === 'number' && isFinite(c.rating) && c.rating >= 0 && c.rating <= 5) return Math.round(c.rating * 10) / 10;
    return null;
  }
  function rankWeight(c) {
    var letter = rankLetter(c);
    var stars = starRating(c);
    var letterScore = letter === 'A' ? 30 : letter === 'B' ? 20 : letter === 'C' ? 10 : 0;
    return letterScore + (stars == null ? 0 : stars);
  }
  function sortCandidates(rows) {
    return rows.map(function (c, i) { return { c: c, i: i }; }).sort(function (a, b) {
      return rankWeight(b.c) - rankWeight(a.c) || a.i - b.i;
    }).map(function (row) { return row.c; });
  }
  function resumeHref(c) {
    var keys = ['resume_url', 'preview_url', 'digital_resume_url', 'share_url'];
    for (var i = 0; i < keys.length; i++) {
      var u = c && c[keys[i]];
      if (typeof u !== 'string') continue;
      u = u.trim();
      if (/^https:\/\/([a-z0-9-]+\.)?100xrecruiting\.com\//i.test(u)) return u;
    }
    return '';
  }
  function pastTitles(c) {
    var raw = c && (c.titles || c.past_titles || c.job_titles || c.previous_titles);
    var list = [];
    if (Array.isArray(raw)) list = raw;
    else if (typeof raw === 'string') list = raw.split(',');
    else if (Array.isArray(c && c.jobs)) list = c.jobs;
    var head = textOf(c && c.title).toLowerCase();
    var out = [];
    list.forEach(function (item) {
      var title = '';
      if (typeof item === 'string') title = item;
      else if (item && typeof item.title === 'string') title = item.title;
      title = textOf(title);
      if (title && title.toLowerCase() !== head && out.indexOf(title) < 0) out.push(title);
    });
    return out.slice(0, 3).join(', ');
  }
  function yearsLine(c) {
    var y = c && c.years;
    if (typeof y === 'string' && /^\d+(\.\d+)?$/.test(y.trim())) y = Number(y.trim());
    if (typeof y !== 'number' || !isFinite(y) || y < 0) return '';
    var n = Math.round(y);
    if (n < 1) return 'Less than 1 year of experience';
    return n === 1 ? '1 year of experience' : n + ' years of experience';
  }
  function availLabel(c) {
    var start = textOf(c && (c.start_date || c.start || c.available_on || c.availability_date));
    if (start && start.length <= 40) return 'Available ' + start;
    var a = textOf(c && c.availability);
    if (a) {
      if (/immediate|^now$|^available$/i.test(a)) return 'Available now';
      if (a.length <= 40) return 'Available ' + a;
    }
    if (c && (c.available_temp === true || c.available === true || c.available_now === true)) return 'Available now';
    return '';
  }
  function skillPills(c) {
    var out = [];
    var list = c && c.skills;
    if (!Array.isArray(list)) return out;
    list.forEach(function (item) {
      var skill = '';
      if (typeof item === 'string') skill = item;
      else if (item && typeof item.name === 'string') skill = item.name;
      skill = textOf(skill);
      if (skill) skill = skill.charAt(0).toUpperCase() + skill.slice(1);
      if (skill && out.indexOf(skill) < 0) out.push(skill);
    });
    return out.slice(0, 3);
  }
  function placeLine(c) {
    var raw = textOf(c && c.location) || [textOf(c && c.city), textOf(c && c.state)].filter(Boolean).join(', ');
    if (!raw) return '';
    var parts = raw.split(',');
    if (parts.length >= 2) {
      var city = parts[0].trim().replace(/\b([a-z])/g, function (ch) { return ch.toUpperCase(); });
      var st = parts[1].trim().toUpperCase();
      if (city && st) return city + ', ' + st;
    }
    return raw;
  }
  function metaLine(svg, label) {
    var row = document.createElement('div');
    row.className = 'ht-line';
    row.insertAdjacentHTML('afterbegin', svg);
    var span = document.createElement('span');
    span.textContent = label;
    row.appendChild(span);
    return row;
  }

  /* The Get Started form at the bottom of the page. The banner button and a card's
     "Ask about this candidate" fill it with the title and the picked refs, then jump to it.
     Text the visitor typed is kept, not replaced. */
  var lastAsk = '';
  var lastRole = '';
  function fillAsk(cards) {
    if (!askForm) return;
    var role = document.getElementById('role');
    var msg = document.getElementById('message');
    if (role && currentQ && (!role.value.trim() || role.value.trim() === lastRole)) {
      role.value = currentQ;
      lastRole = currentQ;
    }
    var line = '';
    if (cards.length) {
      line = (cards.length === 1 ? 'I would like to hear more about this candidate: ' : 'I would like to hear more about these candidates: ')
        + cards.map(function (c) {
          var bits = [textOf(c.title) || 'Candidate', placeLine(c)].filter(Boolean).join(', ');
          return bits + ' (ref #' + cardId(c) + ')';
        }).join('; ') + '.';
    }
    if (msg) {
      var cur = msg.value.trim();
      if (!cur || cur === lastAsk) msg.value = line;
      else if (line && cur.indexOf(line) < 0) msg.value = cur + '\n' + line;
      lastAsk = msg.value.trim();
    }
    /* 100X attaches one candidate to an inquiry; with more, the refs are in the message. */
    if (cards.length === 1) askForm.setAttribute('data-cand', cardId(cards[0]));
    else askForm.removeAttribute('data-cand');
    if (applied.loc) askForm.setAttribute('data-location', applied.loc);
    else askForm.removeAttribute('data-location');
    setTimeout(function () {
      var first = document.getElementById('firstName');
      if (first) first.focus({ preventScroll: true });
    }, 600);
  }
  function pickedCards() {
    return selected.map(function (id) { return picked[id]; }).filter(Boolean);
  }
  function updateConnect() {
    if (!connectEl) return;
    var n = selected.length;
    connectEl.textContent = n ? 'Talk with a recruiter about ' + (n === 1 ? '1 person' : n + ' people') : 'Talk with a recruiter';
  }

  function renderCard(c) {
    var card = document.createElement('article');
    card.className = 'ht-card';
    var id = cardId(c);
    var title = textOf(c.title) || 'Candidate';
    var logo = document.createElement('img');
    logo.className = 'card-logo';
    logo.src = '/logo.jpg';
    logo.alt = 'NorthPoint Search Group';
    logo.width = 168;
    logo.height = 32;
    card.appendChild(logo);
    var top = document.createElement('div');
    top.className = 'ht-card-top';
    var h = document.createElement('h3');
    h.textContent = title;
    top.appendChild(h);
    if (id) {
      var pick = document.createElement('label');
      pick.className = 'ht-pick';
      var box = document.createElement('input');
      box.type = 'checkbox';
      box.checked = selected.indexOf(id) !== -1;
      box.setAttribute('aria-label', 'Select this ' + title);
      if (box.checked) card.classList.add('is-selected');
      box.addEventListener('change', function () {
        if (box.checked) {
          if (selected.length >= MAX_SELECT) {
            box.checked = false;
            if (limitEl) limitEl.hidden = false;
            return;
          }
          selected.push(id);
          picked[id] = c;
          if (limitEl) limitEl.hidden = true;
        } else {
          selected = selected.filter(function (item) { return item !== id; });
          if (limitEl) limitEl.hidden = true;
        }
        card.classList.toggle('is-selected', box.checked);
        updateConnect();
      });
      pick.appendChild(box);
      top.appendChild(pick);
    }
    card.appendChild(top);
    var whereText = placeLine(c);
    if (whereText) {
      var where = document.createElement('div');
      where.className = 'ht-loc';
      where.textContent = whereText;
      card.appendChild(where);
    }
    var avail = availLabel(c);
    if (avail) {
      var nowLine = document.createElement('div');
      nowLine.className = 'ht-line';
      var now = document.createElement('span');
      now.className = 'ht-now';
      now.textContent = avail;
      nowLine.appendChild(now);
      card.appendChild(nowLine);
    }
    var rank = '';
    if (c && Object.prototype.hasOwnProperty.call(c, 'rank')) {
      var rankText = String(c.rank == null ? '' : c.rank).trim().toUpperCase();
      if (rankText === 'A' || rankText === 'B' || rankText === 'C') rank = rankText;
    }
    var stars = null;
    if (c && Object.prototype.hasOwnProperty.call(c, 'star_rating')) {
      var starValue = c.star_rating;
      if (typeof starValue === 'string' && /^\d+$/.test(starValue.trim())) starValue = Number(starValue.trim());
      if (typeof starValue === 'number' && isFinite(starValue) && Math.floor(starValue) === starValue && starValue >= 1 && starValue <= 5) {
        stars = starValue;
      }
    }
    if (rank || stars != null) {
      var grade = document.createElement('p');
      grade.className = 'ht-grade';
      if (rank) {
        var badge = document.createElement('span');
        badge.className = 'ht-rank';
        badge.textContent = rank;
        badge.setAttribute('aria-label', 'Grade ' + rank);
        grade.appendChild(badge);
      }
      if (stars != null) {
        var glyphs = document.createElement('span');
        glyphs.className = 'ht-stars';
        glyphs.setAttribute('aria-label', stars + ' out of 5 stars');
        glyphs.appendChild(document.createTextNode('★★★★★'.slice(0, stars)));
        var emptyStars = document.createElement('span');
        emptyStars.className = 'is-empty';
        emptyStars.textContent = '☆☆☆☆☆'.slice(0, 5 - stars);
        glyphs.appendChild(emptyStars);
        grade.appendChild(glyphs);
      }
      card.appendChild(grade);
    }
    var rule = document.createElement('div');
    rule.className = 'ht-rule';
    card.appendChild(rule);
    var years = yearsLine(c);
    if (years) {
      var yearsEl = document.createElement('p');
      yearsEl.className = 'ht-years';
      yearsEl.textContent = years;
      card.appendChild(yearsEl);
    }
    var held = pastTitles(c);
    if (held) card.appendChild(metaLine(BRIEF, held));
    var level = eduLevel(c);
    if (level) card.appendChild(metaLine(CAP, level));
    var certs = certList(c);
    if (certs.length) card.appendChild(metaLine(BADGE, certs.join(', ')));
    var skills = skillPills(c);
    if (skills.length) {
      var chips = document.createElement('div');
      chips.className = 'ht-chips';
      skills.forEach(function (skill) {
        var chip = document.createElement('span');
        chip.className = 'ht-chip';
        chip.textContent = skill;
        chips.appendChild(chip);
      });
      card.appendChild(chips);
    }
    var link = document.createElement('a');
    link.className = 'ht-resume';
    var preview = resumeHref(c);
    if (preview) {
      link.href = preview;
      link.target = '_blank';
      link.rel = 'noopener noreferrer';
      link.textContent = 'View confidential profile';
    } else {
      link.href = '#get-started';
      link.textContent = 'Ask about this candidate';
      link.addEventListener('click', function () { fillAsk([c]); });
    }
    card.appendChild(link);
    return card;
  }
  function paint() {
    /* A filter picked while the search is still loading waits for the answer. */
    if (loading || !currentQ) { markPills(); return; }
    var filtering = realOn();
    var pool = sortCandidates(allRows.slice());
    var keep = {};
    pool.forEach(function (c) { var id = cardId(c); if (id) keep[id] = true; });
    selected = selected.filter(function (id) { return keep[id]; }).slice(0, MAX_SELECT);
    var rows = filtering ? pool.filter(matchRow) : pool;
    var shown = rows.slice(0, SHOW);
    grid.textContent = '';
    if (!shown.length) {
      countEl.textContent = filtering ? 'No candidates matched those filters.'
        : applied.loc ? 'No matching candidates in ' + applied.loc + '.' : 'No candidates matched that title.';
      emptyEl.hidden = false;
      emptyEl.textContent = 'Try another title, or talk with a recruiter.';
      if (bannerEl) bannerEl.hidden = false;
      if (limitEl) limitEl.hidden = true;
      updateConnect();
      markPills();
      return;
    }
    emptyEl.hidden = true;
    if (bannerEl) bannerEl.hidden = false;
    var total = !filtering && typeof lastTotal === 'number' ? lastTotal : (filtering && loadedAll ? rows.length : null);
    countEl.textContent = typeof total === 'number'
      ? 'Top ' + shown.length + ' of ' + fmtCount(total) + (lastFloor && !filtering ? '+' : '') + ' candidates'
      : 'Top ' + shown.length + ' candidates';
    shown.forEach(function (c) { grid.appendChild(renderCard(c)); });
    updateConnect();
    markPills();
  }
  function buildSkills() {
    var software = {}, softwareLabels = [], skills = {};
    allRows.forEach(function (c) {
      filterLabels(c.systems).forEach(function (label) {
        var key = skillKey(label);
        if (!software[key]) { software[key] = label; softwareLabels.push(label); }
      });
      var seen = {};
      filterLabels(c.skills).forEach(function (label) {
        var key = skillKey(label);
        if (seen[key]) return;
        seen[key] = 1;
        var stat = skills[key] || { label: label, count: 0 };
        stat.count++;
        skills[key] = stat;
      });
    });
    softwareLabels.sort(function (a, b) { return a.localeCompare(b); });
    var skillLabels = Object.keys(skills).filter(function (key) { return !software[key]; })
      .map(function (key) { return skills[key]; })
      .sort(function (a, b) { return b.count - a.count || a.label.localeCompare(b.label); })
      .slice(0, 40).map(function (stat) { return stat.label; });
    skillOpts.textContent = '';
    skillMsg.hidden = !!(softwareLabels.length || skillLabels.length);
    function group(title, names) {
      if (!names.length) return;
      var section = document.createElement('fieldset');
      section.className = 'ht-skill-group';
      var heading = document.createElement('legend');
      heading.textContent = title;
      section.appendChild(heading);
      names.forEach(function (name) {
        var label = document.createElement('label');
        var box = document.createElement('input');
        box.type = 'checkbox';
        box.name = 'skill';
        box.value = name;
        box.checked = applied.skills.some(function (skill) { return skillKey(skill) === skillKey(name); });
        label.appendChild(box);
        label.appendChild(document.createTextNode(' ' + name));
        section.appendChild(label);
      });
      skillOpts.appendChild(section);
    }
    group('Software', softwareLabels);
    group('Other skills', skillLabels);
  }

  /* ---------- filter pills ---------- */
  function pillOf(name) { return filters.querySelector('.ht-pill[data-name="' + name + '"]'); }
  function closePills() {
    filters.querySelectorAll('.ht-pill.open').forEach(function (p) {
      p.classList.remove('open');
      var b = p.querySelector('.ht-pill-btn');
      if (b) b.setAttribute('aria-expanded', 'false');
    });
  }
  function markPills() {
    filters.querySelectorAll('.ht-pill').forEach(function (p) {
      var name = p.getAttribute('data-name');
      var on = name === 'loc' ? !!applied.loc : (applied[name] || []).length > 0;
      p.classList.toggle('is-on', !!on);
      if (name === 'loc') {
        var label = p.querySelector('.ht-pill-label');
        if (label) label.textContent = applied.loc ? 'Location: ' + applied.loc : 'Location';
      }
    });
  }
  function checkedIn(name) {
    var out = [];
    var pill = pillOf(name);
    if (pill) pill.querySelectorAll('input[type="checkbox"]:checked').forEach(function (b) { out.push(b.value); });
    return out;
  }
  function syncApply(pill) {
    var btn = pill.querySelector('.ht-apply');
    if (!btn) return;
    if (pill.getAttribute('data-name') === 'loc') btn.disabled = !(locInput && locInput.value.trim());
    else btn.disabled = !pill.querySelector('input[type="checkbox"]:checked');
  }
  function cityKey(q) { return String(q || '').toLowerCase().replace(/[,\s]+/g, ' ').trim(); }
  function cityHits(q) {
    var needle = cityKey(q);
    if (!needle) return [];
    var hits = CITIES.filter(function (city) { return cityKey(city).indexOf(needle) >= 0; });
    hits.sort(function (a, b) {
      var as = cityKey(a).indexOf(needle) === 0 ? 0 : 1;
      var bs = cityKey(b).indexOf(needle) === 0 ? 0 : 1;
      return as - bs || a.localeCompare(b);
    });
    return hits.slice(0, 8);
  }
  function showCities(q) {
    var hits = cityHits(q);
    if (!hits.length) { locSuggest.classList.remove('open'); locSuggest.innerHTML = ''; return; }
    locSuggest.innerHTML = hits.map(function (c, i) {
      return '<button type="button" class="' + (i === 0 ? 'is-best' : '') + '" data-city="' + esc(c) + '">' + esc(c) + '</button>';
    }).join('');
    locSuggest.classList.add('open');
  }
  /* A place is a new search for that place, not a filter on the rows already loaded. */
  function applyLocation(value) {
    var text = textOf(value).slice(0, 80);
    var key = cityKey(text);
    var hits = cityHits(text).filter(function (city) {
      return cityKey(city) === key || cityKey(city.split(',')[0]) === key;
    });
    if (hits.length === 1) text = hits[0];
    locInput.value = text;
    locSuggest.classList.remove('open');
    locSuggest.innerHTML = '';
    closePills();
    if (text === applied.loc) return;
    applied.loc = text;
    if (currentQ) run(currentQ, true);
    else markPills();
  }
  filters.addEventListener('click', function (e) {
    var city = e.target.closest('[data-city]');
    if (city) { applyLocation(city.getAttribute('data-city')); return; }
    if (e.target.closest('.ht-x')) { closePills(); return; }
    var apply = e.target.closest('.ht-apply');
    if (apply) {
      if (apply.disabled) return;
      var which = apply.getAttribute('data-apply');
      if (which === 'loc') { applyLocation(locInput.value); return; }
      applied[which] = checkedIn(which);
      closePills();
      paint();
      return;
    }
    var clr = e.target.closest('[data-clear]');
    if (clr) {
      var target = clr.getAttribute('data-clear');
      if (target === 'loc') { applyLocation(''); return; }
      applied[target] = [];
      var pill = pillOf(target);
      if (pill) {
        pill.querySelectorAll('input').forEach(function (i) { i.checked = false; });
        syncApply(pill);
      }
      closePills();
      paint();
      return;
    }
    var btn = e.target.closest('.ht-pill-btn');
    if (!btn) return;
    var wrap = btn.closest('.ht-pill');
    var was = wrap.classList.contains('open');
    closePills();
    if (!was) {
      wrap.classList.add('open');
      btn.setAttribute('aria-expanded', 'true');
      syncApply(wrap);
      if (wrap.getAttribute('data-name') === 'loc' && locInput) locInput.focus();
    }
  });
  filters.addEventListener('input', function (e) {
    if (e.target === locInput) showCities(locInput.value);
    var pill = e.target.closest('.ht-pill');
    if (pill) syncApply(pill);
  });
  filters.addEventListener('change', function (e) {
    var pill = e.target.closest('.ht-pill');
    if (pill) syncApply(pill);
  });
  locInput.addEventListener('keydown', function (e) {
    if (e.key === 'Enter' && locInput.value.trim()) {
      e.preventDefault();
      applyLocation(locInput.value);
    }
  });
  document.getElementById('htClearFilters').addEventListener('click', function () {
    var reload = !!applied.loc;
    applied = { loc: '', skills: [], edu: [], years: [] };
    locInput.value = '';
    locSuggest.classList.remove('open');
    locSuggest.innerHTML = '';
    filters.querySelectorAll('input[type="checkbox"]').forEach(function (b) { b.checked = false; });
    filters.querySelectorAll('.ht-apply').forEach(function (b) { b.disabled = true; });
    closePills();
    if (reload && currentQ) run(currentQ, true);
    else paint();
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('#htFilters')) closePills();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') closePills();
  });
  if (connectEl) connectEl.addEventListener('click', function () { fillAsk(pickedCards()); });

  /* ---------- the search ---------- */
  function loadPage(q, place, page, tries) {
    var params = new URLSearchParams({ field: FIELD, per: '100', page: String(page), title: q });
    if (place) params.set('location', place);
    var url = API + '?' + params.toString();
    return fetch(url, { headers: { Accept: 'application/json' } }).then(function (r) {
      if (!r.ok) throw new Error('search');
      return r.json();
    }).then(function (data) {
      /* The search can answer warming:true while its index comes up. That is "not ready yet". */
      if (data && data.warming && tries < 3) {
        return new Promise(function (resolve) { setTimeout(function () { resolve(loadPage(q, place, page, tries + 1)); }, 1000); });
      }
      return data || {};
    });
  }
  function phoneLink(text, tel) {
    var a = document.createElement('a');
    a.href = 'tel:' + tel;
    a.textContent = text;
    return a;
  }
  function run(q, keepFilters) {
    var mine = ++runNo;
    currentQ = q || '';
    var place = applied.loc;
    input.value = currentQ;
    syncField();
    countEl.textContent = 'Searching our candidates…';
    startProgress();
    grid.textContent = '';
    emptyEl.hidden = true;
    if (!keepFilters) {
      applied = { loc: place, skills: [], edu: [], years: [] };
      selected = [];
      picked = {};
      filters.querySelectorAll('input[type="checkbox"]').forEach(function (box) { box.checked = false; });
    }
    allRows = [];
    lastTotal = null;
    lastFloor = false;
    loadedAll = false;
    skillOpts.textContent = '';
    skillMsg.hidden = false;
    if (eduFilter) eduFilter.hidden = true;
    if (bannerEl) bannerEl.hidden = true;
    markPills();
    closePills();
    if (limitEl) limitEl.hidden = true;
    loading = true;
    var rows = [], total = null, floor = false;
    function next(page) {
      return loadPage(q, place, page, 0).then(function (data) {
        if (mine !== runNo) return;
        if (typeof data.total === 'number') total = data.total;
        if (page === 1) floor = !!data.total_is_floor;
        var batch = data.results || [];
        rows = rows.concat(batch);
        var pages = data.pages || 1;
        var want = Math.max(1, Math.min(pages, MAX_PAGES));
        if (page < pages && page < MAX_PAGES && batch.length) {
          stepProgress(30 + 65 * page / want);
          return next(page + 1);
        }
        allRows = rows;
        lastTotal = total;
        lastFloor = floor;
        loadedAll = typeof total === 'number' ? rows.length >= total : true;
        loading = false;
        buildSkills();
        if (eduFilter) eduFilter.hidden = !hasEducation(rows);
        endProgress();
        paint();
        window.scrollTo(0, 0);
      });
    }
    next(1).catch(function () {
      if (mine !== runNo) return;
      loading = false;
      stopProgress();
      countEl.textContent = '';
      countEl.appendChild(document.createTextNode('Search is unavailable right now. Call '));
      countEl.appendChild(phoneLink('678-777-5627', '+16787775627'));
      countEl.appendChild(document.createTextNode(' or '));
      countEl.appendChild(phoneLink('404-250-0790', '+14042500790'));
      countEl.appendChild(document.createTextNode(' and we will look for you.'));
    });
  }

  var initial = new URLSearchParams(location.search).get('title') || '';
  setHeading(initial);
  input.value = initial;
  syncField();
  updateConnect();
  if (initial) run(initial);
  else countEl.textContent = 'Type a job title to see who is ready to interview.';
})();
