/* HIRING_CLUB_CHECK_v1 (Gus 12-03): the salary slider and the 3-minute hiring check on /hiring-club.
   Prices: Hiring Club members 20% of first-year salary, everyone else 25%; member temp rate = pay rate x 1.5;
   temp-to-hire conversion fee = the placement fee prorated over the first 1,000 hours, $0 after.
   The answers go to 100X's /api/public/inquiry, the same endpoint as the home page's Get Started form, with
   the "Verify you are human" box (js/human-check.js) on the last step. The results show either way; if the
   send fails, they say so and give the phone number.
   HOME_FEE_SLIDER_v1 (Gus 12-04): the home page runs the same slider. It has no hiring check, so only the
   slider part runs there, and its "hiring check" links carry the salary and hires to /hiring-club as
   ?sal=&h=, which this page reads into the slider so step 1 starts filled in. */
(() => {
  "use strict";
  const API = "https://100xrecruiting.com/api/public/inquiry";
  const JOIN = "https://100xrecruiting.com/hiring-club/join?b=northpoint";
  const CONTACT = "/#contact";
  const EXEC = "/executive-search/";
  const PHONE = '<a href="tel:+16787775627">678.777.5627</a>';
  const DUES = 249.99, MEM = 0.20, STD = 0.25, MULT = 1.5, TYPICAL = 1.7, HOURS = 2080;

  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  if (!$("#sal")) return;
  const usd = n => "$" + Math.round(n).toLocaleString("en-US");
  const usdc = n => "$" + n.toLocaleString("en-US", { minimumFractionDigits: 2, maximumFractionDigits: 2 });
  const esc = s => String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" }[c]));
  const joinAnd = a => a.length < 2 ? a.join("") : a.slice(0, -1).join(", ") + " and " + a[a.length - 1];
  const hiresText = n => n >= 5 ? "5 or more hires" : n === 1 ? "1 hire" : n + " hires";
  const val = id => $("#" + id).value.trim();
  function parseSal(v) {
    const t = String(v).trim().toLowerCase().replace(/[$,\s]/g, "");
    if (!t) return NaN;
    const k = t.endsWith("k");
    const n = parseFloat(k ? t.slice(0, -1) : t);
    return k ? n * 1000 : n;
  }

  /* ---------- Landing: salary slider ---------- */
  const sal = $("#sal");
  let calcHires = 1;
  function setCalcHires(n) {
    calcHires = n;
    $$("#calcHires .chip").forEach(x => x.setAttribute("aria-pressed", +x.dataset.h === n ? "true" : "false"));
  }
  // Arriving from the home page slider: /hiring-club?sal=85000&h=2#check
  const params = new URLSearchParams(location.search);
  const qSal = Math.round(+params.get("sal") / 1000) * 1000, qHires = Math.round(+params.get("h"));
  if (qSal >= +sal.min && qSal <= +sal.max) sal.value = qSal;
  if (qHires >= 1 && qHires <= 5) setCalcHires(qHires);
  function paintCalc() {
    const s = +sal.value, min = +sal.min, max = +sal.max;
    sal.style.setProperty("--fill", ((s - min) / (max - min) * 100) + "%");
    sal.setAttribute("aria-valuetext", usd(s) + " first-year salary");
    $("#salOut").textContent = usd(s);
    const mem = s * MEM, std = s * STD, save = std - mem, cap = max * STD;
    $("#barMem").style.width = (mem / cap * 100) + "%";
    $("#barStd").style.width = (std / cap * 100) + "%";
    $("#feeMem").textContent = usd(mem);
    $("#feeStd").textContent = usd(std);
    const total = save * calcHires;
    $("#answer").textContent = calcHires === 1
      ? `On a ${usd(s)} hire, members save ${usd(save)}.`
      : `On ${calcHires >= 5 ? "5 or more" : calcHires} hires at ${usd(s)}, members save ${calcHires >= 5 ? "at least " : ""}${usd(total)}.`;
    $("#answerSub").textContent = `The Hiring Club costs ${usdc(DUES)} a year. ${calcHires === 1 ? "One hire covers" : "These hires cover"} it ${Math.floor(total / DUES)} times over.`;
    // JOIN_THE_CLUB_v1: the home page block reads the same DUES as the slider sentence above.
    const duesEl = $("#jtcDues");
    if (duesEl) duesEl.textContent = usdc(DUES);
    const pay = s / HOURS;
    $("#tempLine").innerHTML = `Need someone sooner? A temp paid ${usdc(pay)} an hour bills at <b>${usdc(pay * MULT)} an hour</b> on the member temp rate.`;
    $("#execLine").hidden = s < 150000;
    $("#tempLine").hidden = s >= 150000;
    $$("a[data-carry]").forEach(a => { a.href = `/hiring-club?sal=${s}&h=${calcHires}#check`; });
  }
  sal.addEventListener("input", paintCalc);
  $$("#calcHires .chip").forEach(b => b.addEventListener("click", () => {
    setCalcHires(+b.dataset.h);
    paintCalc();
  }));
  paintCalc();

  /* The home page stops here: it has the slider but not the hiring check. */
  if (!$("#chkForm")) return;

  /* ---------- Hiring check ---------- */
  const form = $("#chkForm");
  const state = { ptft: "", where: "", hires: "", who: "", help: "", when: "", pri: [] };
  const LAST = 5;
  let step = 1, rendered = false, salTouched = false, sending = false, humanCheck = false, lastSent = "";

  function setPill(name, v) {
    const g = $(`.pills[data-name="${name}"]`);
    $$(".pill", g).forEach(x => x.setAttribute("aria-pressed", x.dataset.v === String(v) ? "true" : "false"));
    state[name] = String(v);
  }
  $$(".pills").forEach(g => {
    const name = g.dataset.name;
    $$(".pill", g).forEach(b => b.addEventListener("click", () => {
      setPill(name, b.dataset.v);
      const e = $("#e_" + name); if (e) e.hidden = true;
    }));
  });
  $$('#chkForm input[type="radio"]').forEach(r => r.addEventListener("change", () => {
    state[r.name] = r.value;
    const e = $("#e_" + r.name); if (e) e.hidden = true;
  }));
  $$('.tiles input[type="checkbox"]').forEach(c => c.addEventListener("change", () => {
    state.pri = $$(".tiles input:checked").map(x => x.value);
  }));
  [["fTitle", "e_title"], ["fSal", "e_sal"], ["fName", "e_name"], ["fCompany", "e_company"], ["fEmail", "e_email"]].forEach(([f, e]) =>
    $("#" + f).addEventListener("input", () => { $("#" + e).hidden = true; }));
  $("#fSal").addEventListener("input", () => { salTouched = true; });
  $("#fSal").addEventListener("blur", () => {
    const s = parseSal($("#fSal").value);
    if (s > 0) $("#fSal").value = Math.round(s).toLocaleString("en-US");
  });

  function prefill() {
    if (!salTouched) $("#fSal").value = (+sal.value).toLocaleString("en-US");
    if (!state.hires) setPill("hires", calcHires);
  }

  function showStep(n) {
    step = n;
    $$(".hc-step").forEach(s => { s.hidden = +s.dataset.step !== n; });
    $("#stepChip").textContent = n === 4 ? "Step 4 of 5 · Optional" : n === LAST ? "Step 5 of 5 · Last step" : `Step ${n} of 5`;
    $("#back").style.visibility = n === 1 ? "hidden" : "visible";
    $("#skip").hidden = n !== 4;
    $("#next").innerHTML = (n === LAST ? "Show my results" : "Continue") + ' <span aria-hidden="true">→</span>';
    $$("#stepper li").forEach(li => {
      const k = +li.dataset.s;
      li.className = k < n ? "done" : k === n ? "cur" : "";
      $(".dot", li).textContent = k < n ? "✓" : String(k);
      if (k === n) li.setAttribute("aria-current", "step"); else li.removeAttribute("aria-current");
    });
    $("#stepper").style.setProperty("--p", (n - 1) / 4);
    // The "Verify you are human" box loads only when someone reaches the last step.
    if (n === LAST && !humanCheck && window.HumanCheck) {
      humanCheck = true;
      HumanCheck.attach(form, { before: $("#hcSlot") });
    }
  }

  function valid(n) {
    let ok = true;
    const fail = id => { $("#" + id).hidden = false; ok = false; };
    if (n === 1) {
      if (!val("fTitle")) fail("e_title");
      const s = parseSal($("#fSal").value);
      if (!(s >= 20000 && s <= 500000)) fail("e_sal");
    }
    if (n === 2 && !state.help) fail("e_help");
    if (n === 3 && !state.when) fail("e_when");
    if (n === 5) {
      if (!val("fName")) fail("e_name");
      if (!val("fCompany")) fail("e_company");
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(val("fEmail"))) fail("e_email");
    }
    if (!ok) {
      const first = $(`.hc-step[data-step="${n}"] .err:not([hidden])`);
      if (first) first.scrollIntoView({ block: "center", behavior: "smooth" });
    }
    return ok;
  }

  const toTop = () => window.scrollTo({ top: 0, behavior: "smooth" });
  form.addEventListener("submit", e => {
    e.preventDefault();
    if (sending || !valid(step)) return;
    if (step < LAST) { showStep(step + 1); toTop(); }
    else sendAndShow();
  });
  $("#back").addEventListener("click", () => { if (step > 1) { showStep(step - 1); toTop(); } });
  $("#skip").addEventListener("click", () => { showStep(LAST); toTop(); });

  /* One clear pick. If they chose a kind of help, that wins; if not, their answers decide. */
  function recommend() {
    if (state.help && state.help !== "unsure") return { pick: state.help, why: [], chosen: true };
    const r = { direct: { s: 1, why: [] }, try: { s: 0, why: [] }, temp: { s: 0, why: [] } };
    const p = state.pri, add = (k, n, why) => { r[k].s += n; if (why) r[k].why.push(why); };
    if (state.when === "week") add("temp", 2, "you need someone this week");
    if (p.includes("payroll")) add("temp", 2, "you want payroll off your desk");
    if (p.includes("speed")) add("temp", 1, "speed matters most");
    if (p.includes("try")) add("try", 3, "you want to try them first");
    if (p.includes("fit")) { add("try", 1, "you want the fit right"); add("direct", 1, "you want the fit right, with a 60-day guarantee behind it"); }
    if (p.includes("cost")) add("direct", 1, "you want to keep the cost down");
    if (state.when === "quarter" || state.when === "plan") add("direct", 1, "you have time to run a search");
    let pick = "direct";
    ["try", "temp"].forEach(k => { if (r[k].s > r[pick].s) pick = k; });
    return { pick, why: r[pick].why, chosen: false };
  }

  const NAMES = { direct: "Direct placement", temp: "A temp through our back office", try: "Temp to hire" };
  const LABELS = {
    ptft: { ft: "Full-time", pt: "Part-time" },
    where: { onsite: "On-site", hybrid: "Hybrid", remote: "Remote" },
    who: { owner: "The owner or CEO", office: "An office manager, controller or admin, on top of their job", hr: "Their HR person or team", agency: "They use staffing agencies" },
    help: { direct: "Direct placement", temp: "A temp through our back office", try: "Temp to hire", unsure: "Not sure" },
    pri: { speed: "Speed", cost: "Keeping the cost down", fit: "Getting the fit right", try: "Trying them first", payroll: "Payroll off my desk", early: "Seeing strong candidates early" },
    when: { week: "This week", month: "Within a month", quarter: "This quarter", plan: "Just planning" }
  };

  /* Plain text for the recruiting manager: it lands in the 100X request and the team email. */
  function summary() {
    const s = Math.round(parseSal($("#fSal").value)), n = +(state.hires || 1), rec = recommend(), pay = s / HOURS;
    const lines = [
      "Hiring check from the Hiring Club page on NorthPointSearchGroup.com",
      "Contact: " + [val("fName"), val("fRole")].filter(Boolean).join(", "),
      val("fPhone") && "Phone: " + val("fPhone"),
      "Role: " + val("fTitle"),
      "First-year salary: " + [usd(s), LABELS.ptft[state.ptft], LABELS.where[state.where]].filter(Boolean).join(", "),
      "Hires in the next 12 months: " + (n >= 5 ? "5 or more" : n),
      state.who && "Who handles hiring now: " + LABELS.who[state.who],
      "Help they asked for: " + (LABELS.help[state.help] || "Not answered"),
      state.pri.length && "What matters: " + state.pri.map(k => LABELS.pri[k]).join(", "),
      "When: " + (LABELS.when[state.when] || "Not answered"),
      "Recommended: " + NAMES[rec.pick] + (rec.chosen ? " (their pick)" : " (from their answers)"),
      "Fee shown: " + usd(s * MEM) + " for a Hiring Club member (20%), " + usd(s * STD) + " for everyone else (25%)",
      rec.pick !== "direct" && "Member temp rate shown: " + usdc(pay) + " pay, " + usdc(pay * MULT) + " bill an hour",
      val("fWhy") && "What's driving this hire: " + val("fWhy"),
      val("fMust") && "Must-haves: " + val("fMust")
    ];
    return lines.filter(Boolean).join("\n");
  }

  async function sendAndShow() {
    const btn = $("#next");
    const notes = summary(), email = val("fEmail");
    // Back from the results and Show my results again with nothing changed: don't send it twice.
    if (lastSent && lastSent === email + "\n" + notes) { renderResults(true); return; }
    if (window.HumanCheck && HumanCheck.blocked(form)) return;
    sending = true; btn.disabled = true; btn.textContent = "Sending…";
    const name = val("fName"), company = val("fCompany");
    const body = {
      name: name, employer_name: name, company: company, employer_company: company,
      email: email, employer_email: email, phone: val("fPhone"),
      inquiry_type: "hiring-check", notes: notes, message: notes,
      source: "northpointsearchgroup.com" + location.pathname,
      cf_turnstile_response: window.HumanCheck ? HumanCheck.token(form) : "",
      hp_website: (form.querySelector('input[name="hp_website"]') || {}).value || ""
    };
    let sent = false;
    try {
      const res = await fetch(API, { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
      let data = {}; try { data = await res.json(); } catch (_) { /* not JSON */ }
      if (window.HumanCheck && HumanCheck.refused(form, data)) return;   // the box says why; the button comes back below
      sent = !!(res.ok && data.ok);
    } catch (_) {
      sent = false;
    } finally {
      sending = false; btn.disabled = false;
      btn.innerHTML = 'Show my results <span aria-hidden="true">→</span>';
    }
    if (sent) lastSent = email + "\n" + notes;
    renderResults(sent);
  }

  function renderResults(sent) {
    const title = val("fTitle");
    const s = Math.round(parseSal($("#fSal").value));
    const n = +(state.hires || 1);
    const first = val("fName").split(/\s+/)[0];
    const rec = recommend(), pick = rec.pick;
    const mem = s * MEM, std = s * STD, save = std - mem;
    const pay = s / HOURS, bill = pay * MULT, typ = pay * TYPICAL, hourSave = typ - bill;
    const whenP = { week: "this week", month: "within a month", quarter: "this quarter", plan: "when you're ready" }[state.when] || "soon";

    const CTA = {
      direct: "Talk to a recruiting manager about this search",
      temp: "Talk to a recruiting manager about a temp",
      try: "Talk to a recruiting manager about temp to hire"
    };
    const ABOUT = { direct: "this search", temp: "a temp", try: "temp to hire" };
    const BASE = {
      direct: `You want someone on your payroll for the long run. A recruiting manager runs the search from the intake call to the offer letter, and you pay once, only if you hire someone we sent.`,
      temp: `You need someone in the seat ${whenP}, without adding to your payroll. A temp works for you as a W-2 employee of our back office, so payroll, employer taxes and insurance stay off your desk.`,
      try: `You want to see them work before you commit. Start them as a temp, bring them onto your payroll whenever you're ready, and the conversion fee shrinks with every hour they work.`
    };
    const WHO = {
      owner: "Right now the hiring lands on you. A recruiting manager takes the screening off your plate.",
      office: "Right now it lands on someone who already has a full-time job. A recruiting manager takes the screening off their plate.",
      hr: "Your HR team stays in charge. A recruiting manager brings them screened candidates.",
      agency: "You've worked with agencies before. Here the fee is published up front, and members pay 20%."
    };

    let why = "";
    if (!rec.chosen) {
      const reasons = rec.why.length ? rec.why : ["nothing pointed to a temp, so a direct placement is the simplest path"];
      why += `<p class="why-lead">You weren't sure, so we went by your answers: ${esc(joinAnd(reasons))}.</p>`;
    }
    why += `<p class="why">${BASE[pick]}</p>`;
    if (WHO[state.who]) why += `<p class="who">${WHO[state.who]}</p>`;

    const formula = `
      <div class="formula">
        <div class="t">${usdc(pay)}<span class="s">pay rate<br>an hour</span></div>
        <div class="op">×</div>
        <div class="t hi">1.5<span class="s">taxes, insurance<br>and our fee</span></div>
        <div class="op">=</div>
        <div class="t">${usdc(bill)}<span class="s">member bill rate<br>an hour</span></div>
      </div>`;
    const hrs = [0, 250, 500, 750, 1000];
    const convRow = (label, rate, cls) => `<tr class="${cls}"><td>${label}</td>${hrs.map(h => {
      const v = s * rate * (1 - h / 1000);
      return `<td${v === 0 ? ' class="zero"' : ""}>${usd(v)}</td>`;
    }).join("")}</tr>`;

    const BLOCK = {
      direct: `
        <div class="rates">
          <div class="rate mem"><span class="tag">Hiring Club member</span><div class="big2">${usd(mem)}</div><small>20% of ${usd(s)}</small></div>
          <div class="rate std"><span class="lbl">Everyone else</span><div class="big2">${usd(std)}</div><small>25% of ${usd(s)}</small></div>
        </div>
        <p class="save">Members save <b>${usd(save)}</b> on this hire${n > 1 ? `, and <b>${n >= 5 ? "at least " : ""}${usd(save * n)}</b> across ${hiresText(n)} this year` : ""}.</p>
        <ul class="ticks">
          <li>One fee, once. You pay only if you hire someone we sent.</li>
          <li>Your hire joins your payroll on day one.</li>
          <li>60-day replacement guarantee, no charge.</li>
          ${state.ptft === "pt" ? "<li>Part-time roles are prorated by expected hours a week. Your recruiting manager confirms the number on the intake call.</li>" : ""}
        </ul>`,
      temp: `${formula}
        <div class="vs">Many staffing firms mark up temps 70%. The same temp at ${usdc(pay)} an hour:
          <table>
            <tr><td>Typical 70% markup</td><td>${usdc(typ)} an hour</td></tr>
            <tr class="us"><td>Hiring Club member</td><td>${usdc(bill)} an hour</td></tr>
          </table>
          <p class="vs-save">A member saves ${usdc(hourSave)} an hour, about ${usd(hourSave * 40)} a week for a full-time temp.</p>
        </div>
        <p class="fine">Pay rate here is your salary divided by 2,080 hours. The 1.5 covers employer taxes, workers' comp, general, professional and employment-practices liability, crime and auto insurance, and our fee. The temp rate is a Hiring Club member rate.</p>`,
      try: `${formula}
        <p class="save">Your conversion fee by hours worked. After 1,000 hours, it's <b>$0</b>.</p>
        <div class="conv-wrap"><table class="conv">
          <thead><tr><th>Hours worked</th><th>0</th><th>250</th><th>500</th><th>750</th><th>1,000+</th></tr></thead>
          <tbody>${convRow("Hiring Club member (20%)", MEM, "m")}${convRow("Everyone else (25%)", STD, "")}</tbody>
        </table></div>
        <p class="fine">Conversion fee on a ${usd(s)} salary. While they temp, the member bill rate is pay rate × 1.5.</p>`
    };

    const MATTERS = {
      speed: `<b>Speed.</b> Give your recruiting manager your start date on the intake call. Members can also bring the search to live office hours, Tue &amp; Thu 10:30 AM Eastern.`,
      cost: `<b>Cost.</b> Members pay 20%, not 25%. On this hire that's ${usd(save)} less.`,
      fit: `<b>Getting the fit right.</b> Every direct placement comes with a 60-day replacement guarantee, no charge.`,
      try: `<b>Trying them first.</b> With temp to hire, the conversion fee is $0 after 1,000 hours.`,
      payroll: `<b>Payroll off your desk.</b> Temps are W-2 employees of our back office. Payroll, employer taxes and insurance are ours.`,
      early: `<b>Seeing candidates early.</b> Members get Today's top candidate and Candidate Alerts by email.`
    };
    const matters = state.pri.length
      ? `<article class="card mt"><h3>What you told us matters</h3><ul class="matters">${state.pri.map(k => `<li>${MATTERS[k]}</li>`).join("")}</ul></article>`
      : "";

    const ALSO = {
      direct: ["Direct placement", "They join your payroll on day one.", `${usd(mem)} member · ${usd(std)} everyone else`],
      temp: ["A temp through our back office", "Someone soon, off your payroll.", `${usdc(bill)} an hour, member rate`],
      try: ["Temp to hire", "Try them first, then hire them.", "$0 conversion fee after 1,000 hours"]
    };
    const also = Object.keys(ALSO).filter(k => k !== pick).map(k =>
      `<div class="also-row"><div><b>${ALSO[k][0]}</b><span>${ALSO[k][1]}</span></div><div class="p">${ALSO[k][2]}</div></div>`).join("");

    const whyNote = val("fWhy"), must = val("fMust");
    const notes = (whyNote || must)
      ? `<article class="card mt"><h3>Notes for your recruiting manager</h3>${whyNote ? `<p class="nlbl">What's driving this hire</p><p class="notes">${esc(whyNote)}</p>` : ""}${must ? `<p class="nlbl">Must-haves</p><p class="notes">${esc(must)}</p>` : ""}</article>`
      : "";
    const exec = s >= 150000 ? `<p class="exec">Hiring a leader? NorthPoint also runs executive searches. <a href="${EXEC}">See executive search →</a></p>` : "";
    const clubLine = pick === "temp"
      ? `On a full-time temp, the member rate saves about <b class="hi">${usd(hourSave * 40)} a week</b> against a 70% markup.`
      : `On your ${esc(title)} hire alone, members save <b class="hi">${usd(save)}</b>.`;
    const meta = [
      `${usd(s)} first-year salary`,
      LABELS.ptft[state.ptft] || "",
      LABELS.where[state.where] || "",
      hiresText(n) + " this year"
    ].filter(Boolean).join(" · ");

    // Sent: the answers are already with a recruiting manager, so no second form. Not sent: say so, and how to reach us.
    const next = sent
      ? `<p class="sent"><span><b>Your answers are with a recruiting manager.</b> Expect a call or email within one business day about ${ABOUT[pick]}. Want to talk sooner? Call ${PHONE}.</span></p>`
      : `<div class="pick-cta">
           <a class="btn btn-navy" href="${CONTACT}">${CTA[pick]} <span aria-hidden="true">→</span></a>
           <span class="or">or call ${PHONE}</span>
         </div>`;
    const unsent = sent ? "" : `<p class="unsent">Your answers didn't reach us. Please call ${PHONE} or use the <a href="${CONTACT}">Get Started form</a>, and a recruiting manager will take it from there.</p>`;

    $("#hcResults").innerHTML = `
      ${unsent}
      <div class="res-head">
        <p class="eyebrow">Your hiring check</p>
        <h1>${esc(first)}, here's how we'd hire<br><b>your ${esc(title)}.</b></h1>
        <p class="res-meta">${esc(meta)}</p>
      </div>
      <div class="res-grid">
        <div>
          <article class="card pick">
            <span class="tag">Best fit</span>
            <h2>${NAMES[pick]}</h2>
            ${why}
            ${BLOCK[pick]}
            ${next}
            ${exec}
          </article>
          ${matters}
          <article class="card mt"><h3>Also worth a look</h3>${also}</article>
          ${notes}
        </div>
        <aside>
          <div class="club-box">
            <span class="tag tag-dark">Founding member offer</span>
            <h3>Join the Hiring Club for $249.99.</h3>
            <p class="deal">Founding members pay <b>$249.99 a year</b>, regularly $399.99. <b class="hi">Save $150.</b></p>
            <p class="deal">${clubLine}</p>
            <ul class="perks">
              <li>20% placement fee, not 25%</li>
              <li>Member temp rate: pay rate × 1.5</li>
              <li>Today's top candidate</li>
              <li>Candidate Alerts by email</li>
              <li>Live office hours with a recruiting manager, Tue &amp; Thu 10:30 AM Eastern</li>
            </ul>
            <a class="btn btn-teal" href="${JOIN}">Join for $249.99 <span aria-hidden="true">→</span></a>
            <a class="alt" href="${JOIN}">Or become a member for $49.99 a month</a>
            <p class="terms">The founding member price is for our first members. No card today: billing starts when a recruiting manager confirms your membership.</p>
          </div>
          <div class="res-tools">
            <button type="button" class="btn btn-ghost" id="printBtn">Save as PDF</button>
            <button type="button" class="btn btn-ghost" id="restartBtn">Start over</button>
          </div>
        </aside>
      </div>`;
    $("#printBtn").addEventListener("click", () => window.print());
    $("#restartBtn").addEventListener("click", restart);
    rendered = true;
    location.hash = "#results";
  }

  function restart() {
    form.reset();
    Object.assign(state, { ptft: "", where: "", hires: "", who: "", help: "", when: "", pri: [] });
    $$("#chkForm .pill").forEach(x => x.setAttribute("aria-pressed", "false"));
    $$(".hc .err").forEach(e => { e.hidden = true; });
    salTouched = false; rendered = false; step = 1;
    location.hash = "#check";
  }

  /* Views: #check and #results are the hiring check; anything else is the pricing page. */
  function route() {
    const h = location.hash;
    if (h === "#results" && !rendered) { location.replace("#check"); return; }
    const inCheck = h === "#check" || h === "#results";
    $("#landing").hidden = inCheck;
    $("#hcCheck").hidden = !inCheck;
    if (h === "#check") {
      $("#chkHead").hidden = false; $("#stepper").hidden = false; $("#stepCard").hidden = false; $("#hcResults").hidden = true;
      prefill(); showStep(step);
    } else if (h === "#results") {
      $("#chkHead").hidden = true; $("#stepper").hidden = true; $("#stepCard").hidden = true; $("#hcResults").hidden = false;
    }
    // The hashes match no element id (hcCheck, hcResults), so the browser doesn't scroll a view under the sticky nav.
    if (inCheck || h === "#pricing") window.scrollTo(0, 0);
    document.title = inCheck ? "Hiring Check | NorthPoint Search Group" : "What Will Your Next Hire Cost? | NorthPoint Search Group";
  }
  window.addEventListener("hashchange", route);
  route();
})();
