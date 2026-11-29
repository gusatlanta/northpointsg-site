/* Hire talent search. Same public candidate search as the homepage
   (100xrecruiting.com/api/public/candidates/search). Title suggestions are
   the real titles that search returns. Past titles and education come back
   from /api/hire-talent/cards, which keeps names, employers, and schools off
   this page. */
(function () {
  var API = 'https://100xrecruiting.com/api/public';
  var CITIES = ['Alpharetta, GA','Atlanta, GA','Decatur, GA','Duluth, GA','Duluth, MN','Johns Creek, GA','Kennesaw, GA','Lawrenceville, GA','Marietta, GA','Norcross, GA','Roswell, GA','Sandy Springs, GA','Smyrna, GA','Suwanee, GA','Woodstock, GA','Austin, TX','Boston, MA','Charlotte, NC','Chicago, IL','Dallas, TX','Denver, CO','Detroit, MI','Durham, NC','Houston, TX','Jacksonville, FL','Los Angeles, CA','Miami, FL','Minneapolis, MN','Nashville, TN','New York, NY','Philadelphia, PA','Phoenix, AZ','Portland, OR','Raleigh, NC','San Antonio, TX','San Diego, CA','San Francisco, CA','Seattle, WA','Tampa, FL','Washington, DC'];
  var BRIEF = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><rect x="3" y="7" width="18" height="13" rx="2"/><path d="M8 7V5a2 2 0 0 1 2-2h4a2 2 0 0 1 2 2v2"/></svg>';
  var CAP = '<svg viewBox="0 0 24 24" width="16" height="16" aria-hidden="true" fill="none" stroke="currentColor" stroke-width="2"><path d="M22 10 12 5 2 10l10 5 10-5z"/><path d="M6 12v5c0 1 2.5 3 6 3s6-2 6-3v-5"/></svg>';

  var form = document.getElementById('hireForm');
  var field = document.getElementById('htField');
  var input = document.getElementById('jobTitle');
  var clearBtn = document.getElementById('htClear');
  var suggest = document.getElementById('htSuggest');
  var results = document.getElementById('htResults');
  var countEl = document.getElementById('htCount');
  var grid = document.getElementById('htGrid');
  var filters = document.getElementById('htFilters');
  if (!form || !input || !results || !countEl || !grid) return;

  var applied = { loc: '', skill: [], years: [], edu: [] };
  var picks = {};
  var extra = {};
  var allRows = [];
  var lastTotal = 0;
  var pagesDone = true;
  var searchGen = 0;
  var pumping = false;
  var active = -1;
  var suggestTimer = null;
  var suggestCtl = null;

  function esc(s) {
    return String(s == null ? '' : s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');
  }
  function words(q) {
    return String(q || '').toLowerCase().trim().split(/\s+/).filter(Boolean);
  }
  function titleHit(title, q) {
    var t = String(title || '').toLowerCase();
    return words(q).every(function (w) { return t.indexOf(w) >= 0; });
  }
  function bold(title, q) {
    var ws = words(q);
    if (!ws.length) return esc(title);
    var re = new RegExp('(' + ws.map(function (w) { return w.replace(/[.*+?^${}()|[\]\\]/g, '\\$&'); }).join('|') + ')', 'ig');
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
    field.classList.toggle('has-value', on);
    clearBtn.hidden = !on;
  }
  function isUS(loc) {
    var s = String(loc || '').trim();
    if (!s) return false;
    return /,\s*[A-Z]{2}$/.test(s) || /United States/i.test(s) || /Metropolitan Area$/i.test(s) || /^Remote/i.test(s);
  }
  function cityName(loc) {
    var s = String(loc || '').trim().replace(/\s+/g, ' ');
    s = s.replace(/,\s*[A-Za-z]{2}$/, '').replace(/\s+metropolitan area$/i, '').replace(/\s+united states$/i, '');
    if (!s) return '';
    return s.toLowerCase().replace(/\b[a-z]/g, function (ch) { return ch.toUpperCase(); });
  }
  function placeLine(loc) {
    var s = String(loc || '').trim();
    var m = s.match(/^(.*?),\s*([A-Za-z]{2})$/);
    if (m) return (m[1] + ', ' + m[2]).toUpperCase();
    return s.toUpperCase();
  }
  function locHit(c, q) {
    var nq = String(q || '').toLowerCase().trim().replace(/\s+/g, ' ');
    if (!nq) return true;
    var raw = String(c.location || '').toLowerCase().replace(/\s+/g, ' ');
    var city = cityName(c.location).toLowerCase();
    var st = (String(c.location || '').match(/,\s*([A-Za-z]{2})$/) || [])[1];
    st = st ? st.toLowerCase() : '';
    if (raw === nq || (city && st && (city + ', ' + st) === nq)) return true;
    if (st && nq === st) return true;
    if (city && (city === nq || city.indexOf(nq) === 0)) return true;
    if (/^\d{5}$/.test(nq) && raw.indexOf(nq) >= 0) return true;
    return false;
  }
  function checked(name) {
    return Array.prototype.map.call(
      filters.querySelectorAll('input[name="' + name + '"]:checked'),
      function (el) { return el.value; }
    );
  }
  function eduHit(key, selected) {
    if (!key || !selected.length) return false;
    if (selected.indexOf(key) >= 0) return true;
    if (key === 'mba' && selected.indexOf('master') >= 0) return true;
    if (key === 'jd' && selected.indexOf('doctor') >= 0) return true;
    return false;
  }
  function matchBase(c) {
    if (applied.loc && !locHit(c, applied.loc)) return false;
    if (applied.skill.length) {
      var have = {};
      (c.skills || []).forEach(function (s) { have[String(s).toLowerCase()] = 1; });
      if (!applied.skill.some(function (s) { return have[String(s).toLowerCase()]; })) return false;
    }
    if (applied.years.length) {
      var n = parseInt(c.years, 10);
      var yok = false;
      if (!isFinite(n)) return false;
      applied.years.forEach(function (b) {
        if (b === '0-2' && n <= 2) yok = true;
        if (b === '3-5' && n >= 3 && n <= 5) yok = true;
        if (b === '6-10' && n >= 6 && n <= 10) yok = true;
        if (b === '11-15' && n >= 11 && n <= 15) yok = true;
        if (b === '16+' && n >= 16) yok = true;
      });
      if (!yok) return false;
    }
    return true;
  }
  function matchRow(c) {
    if (!matchBase(c)) return false;
    if (!applied.edu.length) return true;
    var info = extra[String(c.id)];
    if (!info || !info.done) return false;
    return eduHit(info.key, applied.edu);
  }
  function filtering() {
    return !!(applied.loc || applied.skill.length || applied.years.length || applied.edu.length);
  }
  function pastLine(c, titles) {
    var head = String(c.title || '').trim().toLowerCase();
    var out = [];
    (titles || []).forEach(function (t) {
      var text = String(t || '').trim();
      if (!text || text.toLowerCase() === head || out.length >= 3) return;
      out.push(text);
    });
    return out.join(', ');
  }
  function resultCard(c) {
    var id = String(c.id);
    var info = extra[id];
    var bits = '';
    if (info && info.done) {
      var past = pastLine(c, info.past);
      if (past) bits += '<div class="ht-line">' + BRIEF + '<span>' + esc(past) + '</span></div>';
      if (info.education) bits += '<div class="ht-line">' + CAP + '<span>' + esc(info.education) + '</span></div>';
    }
    if (String(c.availability || '') === 'immediately') {
      bits += '<div class="ht-line"><span class="ht-now">Available now</span></div>';
    }
    return '<article class="ht-card"><img class="card-logo" src="/logo.jpg" alt="NorthPoint Search Group" width="168" height="32"><div class="ht-card-top"><h3>' + esc(c.title || 'Professional') + '</h3>'
      + '<label class="ht-pick"><input type="checkbox" data-pick="' + esc(id) + '"' + (picks[id] ? ' checked' : '') + ' aria-label="Select this candidate"></label></div>'
      + '<div class="ht-loc">' + esc(placeLine(c.location)) + '</div>'
      + (bits ? '<div class="ht-rule"></div>' + bits : '') + '</article>';
  }
  function showResults() { results.hidden = false; }
  function clearResults() {
    results.hidden = true;
    grid.innerHTML = '';
    countEl.textContent = '';
    allRows = [];
    lastTotal = 0;
  }
  function paint() {
    if (!allRows.length) { grid.innerHTML = ''; return; }
    var base = allRows.filter(matchBase);
    var rows = base.filter(matchRow);
    var eduWait = applied.edu.length && base.some(function (c) {
      var info = extra[String(c.id)];
      return !info || !info.done;
    });
    if (!rows.length) {
      grid.innerHTML = '';
      countEl.textContent = eduWait ? 'Checking education...' : 'No candidates matched those filters.';
      if (!pumping) pump();
      return;
    }
    var shown = rows.slice(0, 9);
    var n = filtering() ? (pagesDone || !eduWait ? rows.length : 0) : (lastTotal || rows.length);
    if (applied.edu.length && eduWait) {
      var known = base.filter(function (c) { var info = extra[String(c.id)]; return info && info.done; }).length;
      var allKnown = known >= Math.min(base.length, 36);
      n = allKnown || pagesDone && known >= base.length ? rows.length : 0;
    }
    countEl.textContent = n ? ('Top ' + shown.length + ' of ' + n + ' candidates') : ('Top ' + shown.length + ' candidates');
    grid.innerHTML = shown.map(resultCard).join('');
    if (!pumping) pump();
  }
  function wantedIds() {
    var base = allRows.filter(matchBase);
    var limit = applied.edu.length ? 36 : 9;
    return base.slice(0, limit).map(function (c) { return String(c.id); });
  }
  function need(id) {
    var info = extra[id];
    return !info || (!info.done && !info.pending);
  }
  function pump() {
    if (pumping) return;
    var ids = wantedIds().filter(need);
    if (!ids.length) return;
    var batch = ids.slice(0, 9);
    var gen = searchGen;
    pumping = true;
    batch.forEach(function (id) { extra[id] = { pending: true, done: false, past: [], education: '', key: '' }; });
    fetch('/api/hire-talent/cards?ids=' + batch.join(','))
      .then(function (r) { return r.json(); })
      .then(function (data) {
        if (gen !== searchGen) { pumping = false; return; }
        var got = {};
        ((data && data.cards) || []).forEach(function (card) {
          var id = String(card.id);
          got[id] = 1;
          extra[id] = { pending: false, done: true, past: card.past_titles || [], education: card.education || '', key: card.education_key || '' };
        });
        batch.forEach(function (id) {
          if (!got[id]) extra[id] = { pending: false, done: true, past: [], education: '', key: '' };
        });
        pumping = false;
        paint();
      })
      .catch(function () {
        if (gen === searchGen) {
          batch.forEach(function (id) {
            if (!extra[id] || !extra[id].done) extra[id] = { pending: false, done: true, past: [], education: '', key: '' };
          });
        }
        pumping = false;
        if (gen === searchGen) paint();
      });
  }
  function setOpts(el, name, items) {
    if (!el) return;
    var sig = items.map(function (it) { return it.value; }).join('\n');
    if (el.getAttribute('data-sig') === sig) return;
    var prev = {};
    el.querySelectorAll('input:checked').forEach(function (i) { prev[i.value] = 1; });
    el.innerHTML = items.map(function (it) {
      return '<label><input type="checkbox" name="' + name + '" value="' + esc(it.value) + '"' + (prev[it.value] ? ' checked' : '') + '> ' + esc(it.label) + '</label>';
    }).join('');
    el.setAttribute('data-sig', sig);
  }
  function rebuildSkills() {
    var skills = {};
    allRows.forEach(function (c) {
      (c.skills || []).forEach(function (s) {
        var t = String(s || '').trim();
        if (t) skills[t] = (skills[t] || 0) + 1;
      });
    });
    var items = Object.keys(skills).map(function (k) { return { value: k, label: k, n: skills[k] }; })
      .sort(function (a, b) { return b.n - a.n || a.label.localeCompare(b.label); })
      .slice(0, 40);
    setOpts(document.getElementById('htSkillOpts'), 'skill', items);
    markPills();
  }
  function markPills() {
    filters.querySelectorAll('.ht-pill').forEach(function (p) {
      var name = p.getAttribute('data-name');
      var on = name === 'loc' ? !!applied.loc : (applied[name] && applied[name].length);
      p.classList.toggle('is-on', !!on);
    });
  }
  function closePills() {
    filters.querySelectorAll('.ht-pill.open').forEach(function (p) {
      p.classList.remove('open');
      var b = p.querySelector('.ht-pill-btn');
      if (b) b.setAttribute('aria-expanded', 'false');
    });
  }
  function syncApply(pill) {
    var btn = pill.querySelector('.ht-apply');
    if (!btn) return;
    if (pill.getAttribute('data-name') === 'loc') {
      var inp = pill.querySelector('input[type="text"]');
      btn.disabled = !(inp && inp.value.trim());
    } else btn.disabled = !pill.querySelector('input[type="checkbox"]:checked');
  }
  function applyPill(name) {
    if (name === 'loc') applied.loc = (document.getElementById('htLoc').value || '').trim();
    else applied[name] = checked(name);
    markPills();
    closePills();
    paint();
  }
  function clearPill(name) {
    if (name === 'loc') {
      applied.loc = '';
      var inp = document.getElementById('htLoc');
      if (inp) inp.value = '';
      var box = document.getElementById('htLocSuggest');
      if (box) { box.classList.remove('open'); box.innerHTML = ''; }
    } else {
      applied[name] = [];
      filters.querySelectorAll('input[name="' + name + '"]').forEach(function (i) { i.checked = false; });
    }
    var pill = filters.querySelector('.ht-pill[data-name="' + name + '"]');
    if (pill) syncApply(pill);
    markPills();
    paint();
  }
  function renderLoc(q) {
    var box = document.getElementById('htLocSuggest');
    if (!box) return;
    var nq = String(q || '').trim().toLowerCase();
    if (!nq) { box.classList.remove('open'); box.innerHTML = ''; return; }
    var hits = CITIES.filter(function (c) { return c.toLowerCase().indexOf(nq) >= 0; });
    hits.sort(function (a, b) {
      var as = a.toLowerCase().indexOf(nq) === 0 ? 0 : 1;
      var bs = b.toLowerCase().indexOf(nq) === 0 ? 0 : 1;
      return as - bs || a.localeCompare(b);
    });
    hits = hits.slice(0, 8);
    if (!hits.length) { box.classList.remove('open'); box.innerHTML = ''; return; }
    box.innerHTML = hits.map(function (c, i) {
      return '<button type="button" class="' + (i === 0 ? 'is-best' : '') + '" data-city="' + esc(c) + '">' + esc(c) + '</button>';
    }).join('');
    box.classList.add('open');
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
  function renderSuggest(list) {
    active = -1;
    if (!list.length) { closeSuggest(); return; }
    suggest.innerHTML = list.map(function (t, i) {
      return '<button type="button" role="option" id="ht-opt-' + i + '" data-title="' + esc(t) + '">' + bold(t, input.value) + '</button>';
    }).join('');
    suggest.hidden = false;
    input.setAttribute('aria-expanded', 'true');
  }
  /* The search sometimes answers warming:true with an empty list while its
     index comes up. Treat that as "not ready yet", not as zero candidates. */
  function fetchJson(url, signal) {
    function once(left) {
      return fetch(url, signal ? { signal: signal } : undefined).then(function (r) { return r.json(); }).then(function (d) {
        if (d && d.warming && !(d.results && d.results.length) && left > 0) {
          return new Promise(function (resolve, reject) {
            setTimeout(function () { once(left - 1).then(resolve, reject); }, 800);
          });
        }
        return d;
      });
    }
    return once(8);
  }
  function titlesFrom(d, mine) {
    var rows = [];
    if (d && Array.isArray(d.titles)) rows = d.titles;
    else if (d && Array.isArray(d.results)) rows = d.results;
    else if (d && Array.isArray(d.candidates)) rows = d.candidates;
    var seen = {};
    var titles = [];
    rows.forEach(function (c) {
      var t = String(c && typeof c === 'object' ? (c.title || c.name || '') : c || '').trim();
      var k = t.toLowerCase();
      if (!t || seen[k] || !titleHit(t, mine)) return;
      seen[k] = 1;
      titles.push(t);
    });
    titles.sort(function (a, b) {
      var nq = mine.toLowerCase();
      function score(t) {
        var x = t.toLowerCase();
        if (x === nq) return 0;
        if (x.indexOf(nq) === 0) return 1;
        return 2;
      }
      return score(a) - score(b) || a.length - b.length || a.localeCompare(b);
    });
    return titles.slice(0, 8);
  }
  function fetchSuggest(q) {
    if (suggestCtl) suggestCtl.abort();
    suggestCtl = new AbortController();
    var mine = q;
    var signal = suggestCtl.signal;
    function fromCandidates() {
      return fetchJson(API + '/candidates/search?metro=atlanta&per=40&title=' + encodeURIComponent(q), signal)
        .then(function (d) {
          if (input.value.trim() !== mine) return;
          renderSuggest(titlesFrom(d, mine));
        });
    }
    /* search-titles is the dedicated list when it is up. A 405 (or any
       other failure) falls through to the candidate search with no message. */
    fetch(API + '/search-titles?q=' + encodeURIComponent(q), { signal: signal })
      .then(function (r) {
        if (!r.ok) throw new Error('titles');
        return r.json();
      })
      .then(function (d) {
        if (input.value.trim() !== mine) return;
        var titles = titlesFrom(d, mine);
        if (!titles.length) throw new Error('titles');
        renderSuggest(titles);
      })
      .catch(function (err) {
        if (err && err.name === 'AbortError') return;
        if (signal.aborted) return;
        fromCandidates().catch(function (err2) {
          if (err2 && err2.name === 'AbortError') return;
        });
      });
  }
  function chooseTitle(title) {
    input.value = title;
    syncField();
    closeSuggest();
    run(title);
  }
  function writeUrl(q) {
    var next = '/hire-talent?title=' + encodeURIComponent(q);
    var current = new URLSearchParams(location.search).get('title') || '';
    if (current === q) history.replaceState({ title: q }, '', next);
    else history.pushState({ title: q }, '', next);
  }
  function finish(gen, rows, total) {
    if (gen !== searchGen) return;
    allRows = rows;
    lastTotal = total || rows.length;
    pagesDone = true;
    if (!rows.length) {
      countEl.textContent = 'No candidates matched that title.';
      grid.innerHTML = '';
      return;
    }
    rebuildSkills();
    paint();
  }
  function run(q, skipUrl) {
    q = String(q || '').trim();
    if (!q) {
      history.pushState({}, '', '/hire-talent');
      clearResults();
      return;
    }
    if (!skipUrl) writeUrl(q);
    var gen = ++searchGen;
    pumping = false;
    Object.keys(extra).forEach(function (id) { if (extra[id] && extra[id].pending) delete extra[id]; });
    pagesDone = false;
    allRows = [];
    showResults();
    countEl.textContent = 'Searching...';
    grid.innerHTML = '';
    var base = API + '/candidates/search?metro=atlanta&per=100&title=' + encodeURIComponent(q);
    function page(n) { return fetchJson(base + '&page=' + n); }
    page(1).then(function (d) {
      if (gen !== searchGen) return;
      if (!d || d.metro !== 'atlanta') { runLegacy(q, gen); return; }
      var rows = (d.results || []).slice();
      allRows = rows.slice();
      lastTotal = d.total || rows.length;
      if (!rows.length) { finish(gen, [], 0); return; }
      rebuildSkills();
      paint();
      var pages = d.pages || 1;
      var n = 2;
      (function next() {
        if (n > pages || gen !== searchGen) {
          if (gen === searchGen && n > pages) { pagesDone = true; paint(); }
          return;
        }
        page(n).then(function (m) {
          if (gen !== searchGen) return;
          allRows = allRows.concat((m && m.results) || []);
          rebuildSkills();
          paint();
          n += 1;
          next();
        }).catch(function () { if (gen === searchGen) { pagesDone = true; paint(); } });
      })();
    }).catch(function () {
      if (gen !== searchGen) return;
      countEl.textContent = 'Talent search is momentarily unavailable. Call 678-777-5627 and we will look for you.';
      grid.innerHTML = '';
    });
    results.scrollIntoView({ behavior: 'smooth', block: 'start' });
  }
  function runLegacy(q, gen) {
    var url = API + '/candidates/search?page=1&title=' + encodeURIComponent(q);
    fetchJson(url).then(function (d) {
      if (gen !== searchGen) return;
      var rows = ((d && (d.results || d.candidates)) || []).filter(function (c) { return isUS(c.location); });
      finish(gen, rows, (d && d.total) || rows.length);
    }).catch(function () {
      if (gen !== searchGen) return;
      countEl.textContent = 'Talent search is momentarily unavailable. Call 678-777-5627 and we will look for you.';
      grid.innerHTML = '';
    });
  }

  input.addEventListener('input', function () {
    syncField();
    clearTimeout(suggestTimer);
    var q = input.value.trim();
    if (q.length < 2) { closeSuggest(); return; }
    suggestTimer = setTimeout(function () { fetchSuggest(q); }, 180);
  });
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
    if (!btn) return;
    chooseTitle(btn.getAttribute('data-title'));
  });
  clearBtn.addEventListener('click', function () {
    input.value = '';
    syncField();
    closeSuggest();
    input.focus();
  });
  form.addEventListener('submit', function (e) {
    e.preventDefault();
    closeSuggest();
    run(input.value);
  });

  filters.addEventListener('click', function (e) {
    var city = e.target.closest('[data-city]');
    if (city) {
      var val = city.getAttribute('data-city');
      document.getElementById('htLoc').value = val;
      renderLoc('');
      applied.loc = val;
      markPills();
      closePills();
      paint();
      return;
    }
    if (e.target.closest('.ht-x')) { closePills(); return; }
    var apply = e.target.closest('.ht-apply');
    if (apply) { if (!apply.disabled) applyPill(apply.getAttribute('data-apply')); return; }
    var clr = e.target.closest('[data-clear]');
    if (clr) { clearPill(clr.getAttribute('data-clear')); return; }
    var btn = e.target.closest('.ht-pill-btn');
    if (!btn) return;
    var pill = btn.closest('.ht-pill');
    var was = pill.classList.contains('open');
    closePills();
    if (!was) {
      pill.classList.add('open');
      btn.setAttribute('aria-expanded', 'true');
      syncApply(pill);
    }
  });
  filters.addEventListener('input', function (e) {
    if (e.target.id === 'htLoc') renderLoc(e.target.value);
    var pill = e.target.closest('.ht-pill');
    if (pill) syncApply(pill);
  });
  filters.addEventListener('change', function (e) {
    var pill = e.target.closest('.ht-pill');
    if (pill) syncApply(pill);
  });
  document.getElementById('htClearFilters').addEventListener('click', function () {
    applied = { loc: '', skill: [], years: [], edu: [] };
    filters.querySelectorAll('input').forEach(function (i) {
      if (i.type === 'checkbox') i.checked = false;
      else i.value = '';
    });
    var box = document.getElementById('htLocSuggest');
    if (box) { box.classList.remove('open'); box.innerHTML = ''; }
    filters.querySelectorAll('.ht-apply').forEach(function (b) { b.disabled = true; });
    markPills();
    closePills();
    paint();
  });
  grid.addEventListener('change', function (e) {
    var box = e.target;
    if (!box || !box.getAttribute('data-pick')) return;
    var id = box.getAttribute('data-pick');
    if (box.checked) picks[id] = 1;
    else delete picks[id];
  });
  document.addEventListener('click', function (e) {
    if (!e.target.closest('.ht-combo')) closeSuggest();
    if (!e.target.closest('#htFilters')) closePills();
  });
  document.addEventListener('keydown', function (e) {
    if (e.key === 'Escape') { closeSuggest(); closePills(); }
  });
  window.addEventListener('popstate', function () {
    var q = new URLSearchParams(location.search).get('title') || '';
    input.value = q;
    syncField();
    closeSuggest();
    if (q) run(q, true);
    else clearResults();
  });

  var initial = new URLSearchParams(location.search).get('title') || '';
  if (initial) {
    input.value = initial;
    syncField();
    run(initial, true);
  }
})();
