/* px-labs.js: the five hands-on labs (they run entirely in the browser; nothing is sent anywhere).
   PX.lab(el, id, onDone)  mounts lab `id` ('pyramid' | 'flaky' | 'mutant' | 'evals' | 'census') into el and returns a
                            destroy function. onDone(score, detailJson) is called when the learner reaches the goal (once per mount).
   PX.labTest              pure functions for tests (suite-shape model, flaky-suite model, mutants, eval power, capture-recapture).
   Python wraps it in Components/LabStage. */
(function () {
  'use strict';
  var PX = window.PX = window.PX || {};
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function money(n) { return '$' + Math.round(n).toLocaleString('en-US'); }
  function num(n) { return Math.round(n).toLocaleString('en-US'); }
  function pct(x, d) { return (Math.round(x * 100 * Math.pow(10, d || 0)) / Math.pow(10, d || 0)) + '%'; }
  var uid = 0;
  function id(p) { uid += 1; return 'lab-' + p + '-' + uid; }
  function rng(seed) {                 // mulberry32: a small seeded random generator, so results repeat
    var a = seed >>> 0;
    return function () {
      a = (a + 0x6D2B79F5) >>> 0;
      var t = a;
      t = Math.imul(t ^ (t >>> 15), t | 1);
      t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
      return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
    };
  }
  function gauss(r) { var u = 1 - r(), v = r(); return Math.sqrt(-2 * Math.log(u)) * Math.cos(2 * Math.PI * v); }
  function slider(key, label, hint, min, max, step, value) {
    var i = id(key);
    return '<div class="lab-sl"><label for="' + i + '"><b>' + label + '</b>' + (hint ? '<small>' + hint + '</small>' : '') + '</label>' +
      '<div class="row"><input type="range" id="' + i + '" min="' + min + '" max="' + max + '" step="' + step + '" value="' + value + '" data-k="' + key + '"><output data-o="' + key + '"></output></div></div>';
  }
  /* A small line chart. series: [{pts: [y...], cls, label, dash}], opts: {ymax, ymin, xlabel(i), target, w, h, aria} */
  function chart(series, opts) {
    var W = opts.w || 520, H = opts.h || 220, L = 52, R = 12, T = 12, B = 28;
    var n = series[0].pts.length, ymin = opts.ymin || 0;
    var ymax = opts.ymax || Math.max.apply(null, series.map(function (s) { return Math.max.apply(null, s.pts); }).concat([opts.target || 0])) * 1.08 || 1;
    function X(i) { return L + (W - L - R) * (n <= 1 ? 0 : i / (n - 1)); }
    function Y(v) { return T + (H - T - B) * (1 - (v - ymin) / (ymax - ymin)); }
    var out = '';
    for (var g = 0; g <= 4; g++) {
      var v = ymin + (ymax - ymin) * g / 4;
      out += '<line class="ch-grid" x1="' + L + '" y1="' + Y(v) + '" x2="' + (W - R) + '" y2="' + Y(v) + '"/>' +
        '<text class="ch-ax" x="' + (L - 6) + '" y="' + (Y(v) + 4) + '" text-anchor="end">' + (opts.yfmt ? opts.yfmt(v) : num(v)) + '</text>';
    }
    var every = Math.max(1, Math.round(n / 6));
    for (var i = 0; i < n; i += every) {
      out += '<text class="ch-ax" x="' + X(i) + '" y="' + (H - 8) + '" text-anchor="middle">' + esc(opts.xlabel ? opts.xlabel(i) : i) + '</text>';
    }
    if (opts.target) out += '<line class="ch-target" x1="' + L + '" y1="' + Y(opts.target) + '" x2="' + (W - R) + '" y2="' + Y(opts.target) + '"/>';
    if (opts.vline != null) out += '<line class="ch-v" x1="' + opts.vline + '" y1="' + T + '" x2="' + opts.vline + '" y2="' + (H - B) + '"/>';
    series.forEach(function (s) {
      var d = s.pts.map(function (v, j) { return (j ? 'L' : 'M') + X(j).toFixed(1) + ' ' + Y(Math.max(ymin, Math.min(ymax, v))).toFixed(1); }).join('');
      out += '<path class="ch-line ' + (s.cls || '') + '" d="' + d + '"' + (s.dash ? ' stroke-dasharray="5 4"' : '') + '/>';
    });
    var legend = '<div class="ch-legend">' + series.map(function (s) { return '<span><i class="' + (s.cls || '') + '"></i>' + esc(s.label) + '</span>'; }).join('') +
      (opts.target ? '<span><i class="ch-tgt"></i>' + esc(opts.targetLabel || 'Target') + '</span>' : '') + '</div>';
    return '<svg class="lab-chart" viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="' + esc(opts.aria || 'Chart') + '">' + out + '</svg>' + legend;
  }
  function wire(el, onInput) {
    function h(e) { if (e.target.getAttribute && e.target.getAttribute('data-k')) onInput(e); }
    el.addEventListener('input', h);
    el.addEventListener('change', h);
    return function () { el.removeEventListener('input', h); el.removeEventListener('change', h); };
  }

  /* ================================================================ pyramid: the shape of a test suite */
  var PYR = {
    runs: 25, workers: 8, overhead: 2,                       // pipeline runs per day, parallel workers, fixed minutes
    sec: { u: 0.02, a: 0.6, e: 45 },                         // seconds per test
    flake: { u: 0.000002, a: 0.00003, e: 0.0004 },           // chance a test fails for no reason on one run
    upkeep: { u: 0.001, a: 0.012, e: 0.09 },                 // hours a week to keep one test working
    bugs: { logic: 22, integration: 12, journey: 6 },        // 40 seeded bugs
    start: { u: 200, a: 50, e: 150 }                         // the ice-cream cone the team has today
  };
  function pyramidModel(u, a, e) {
    var cu = 1 - Math.exp(-u / 450), ca = 1 - Math.exp(-a / 150), ce = 1 - Math.exp(-e / 40);
    var pl = 1 - (1 - 0.95 * cu) * (1 - 0.5 * ca) * (1 - 0.3 * ce);
    var pi = 1 - (1 - 0.9 * ca) * (1 - 0.6 * ce);
    var pj = 0.95 * ce;
    var caught = PYR.bugs.logic * pl + PYR.bugs.integration * pi + PYR.bugs.journey * pj;
    var minutes = (u * PYR.sec.u + a * PYR.sec.a + e * PYR.sec.e) / PYR.workers / 60 + PYR.overhead;
    var lam = u * PYR.flake.u + a * PYR.flake.a + e * PYR.flake.e;
    var flakyPerDay = PYR.runs * (1 - Math.exp(-lam));
    var upkeep = u * PYR.upkeep.u + a * PYR.upkeep.a + e * PYR.upkeep.e;
    return { caught: caught, share: caught / 40, minutes: minutes, flakyPerDay: flakyPerDay, upkeep: upkeep,
             byKind: { logic: PYR.bugs.logic * pl, integration: PYR.bugs.integration * pi, journey: PYR.bugs.journey * pj } };
  }
  function pyramidOk(m) { return m.share >= 0.9 && m.minutes <= 15 && m.flakyPerDay < 1; }
  function labPyramid(el, done) {
    var st = { u: PYR.start.u, a: PYR.start.a, e: PYR.start.e }, fired = false;
    el.innerHTML = '<div class="lab lab-pyr"><div class="lab-brief"><b>The setup:</b> a checkout service with <b>40 seeded bugs</b>: 22 in the logic, ' +
      '12 where services meet, 6 that only show in a full user journey. The team runs the pipeline ' + PYR.runs + ' times a day on ' + PYR.workers +
      ' workers. Today the suite is an ice-cream cone: mostly slow end-to-end tests. Reshape it.</div><div class="lab-cols"><div class="lab-ctl">' +
      slider('u', 'Unit tests', '0.02 s each, almost never flaky', 0, 3000, 50, st.u) +
      slider('a', 'API and integration tests', '0.6 s each, rarely flaky', 0, 800, 10, st.a) +
      slider('e', 'End-to-end UI tests', '45 s each, the flakiest', 0, 250, 5, st.e) +
      '<p class="small muted">Each layer catches different bugs: unit tests find logic slips, API tests find broken contracts between services, ' +
      'only end-to-end tests see a whole journey. More tests in a layer find more, with diminishing returns. This is a simplified model with made-up but consistent numbers, not a measurement of your team.</p></div>' +
      '<div class="lab-out"><div class="qx-on-blue qx-lab-sieve"><div class="qx-sieve" data-r="sieve" role="img"></div></div><div class="lab-pyr-shape" data-r="shape" aria-hidden="true"></div><div class="lab-kpis four">' +
      '<div><span>Bugs caught</span><b data-r="caught"></b><small>goal: 36 of 40</small></div>' +
      '<div><span>Pipeline</span><b data-r="min"></b><small>goal: 15 min or less</small></div>' +
      '<div><span>Flaky red runs</span><b data-r="flaky"></b><small>per day, goal: under 1</small></div>' +
      '<div><span>Upkeep</span><b data-r="upkeep"></b><small>hours a week</small></div></div>' +
      '<ul class="lab-checks" data-r="kinds"></ul><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    var nets = null;
    function draw() {
      if (window.QX && QX.suite && QX.sieve) {   // the same nets as on the landing, fed by the sliders
        var d = QX.suite(st.u, st.a, st.e);
        if (nets) nets.set(d); else nets = QX.sieve(q('[data-r=sieve]'), d);
        q('[data-r=sieve]').setAttribute('aria-label', 'Unit tests catch ' + d.layers[0].stop + ' bugs, API tests ' + d.layers[1].stop + ', end-to-end tests ' + d.layers[2].stop + '; ' + d.floor + ' reach the users');
      }
      ['u', 'a', 'e'].forEach(function (k) { q('[data-o=' + k + ']').textContent = num(st[k]); });
      var m = pyramidModel(st.u, st.a, st.e);
      var mx = Math.max(st.u / 10, st.a, st.e * 4, 1);
      q('[data-r=shape]').innerHTML = [['e', st.e * 4, 'End-to-end'], ['a', st.a, 'API'], ['u', st.u / 10, 'Unit']].map(function (r) {
        return '<div class="pyr-row pyr-' + r[0] + '"><i style="transform:scaleX(' + Math.max(0.02, r[1] / mx).toFixed(3) + ')"></i><span>' + r[2] + '</span></div>';
      }).join('');
      q('[data-r=caught]').textContent = Math.round(m.caught) + ' / 40';
      q('[data-r=min]').textContent = (Math.round(m.minutes * 10) / 10) + ' min';
      q('[data-r=flaky]').textContent = (Math.round(m.flakyPerDay * 10) / 10).toString();
      q('[data-r=upkeep]').textContent = (Math.round(m.upkeep * 10) / 10) + ' h';
      var kinds = [['logic', 'Logic bugs', PYR.bugs.logic], ['integration', 'Integration bugs', PYR.bugs.integration], ['journey', 'Journey bugs', PYR.bugs.journey]];
      q('[data-r=kinds]').innerHTML = kinds.map(function (k) {
        var c = m.byKind[k[0]];
        return '<li class="' + (c >= k[2] * 0.85 ? 'ok' : '') + '"><b>' + k[1] + ': ' + Math.round(c) + ' of ' + k[2] + ' caught</b></li>';
      }).join('');
      var ok = pyramidOk(m), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'A healthy shape: fast feedback, almost no noise, and still the few end-to-end tests that see whole journeys. The exact ratio matters less than this balance.';
      else if (m.minutes > 15) v.textContent = 'The pipeline takes ' + Math.round(m.minutes) + ' minutes. People stop waiting for it and merge anyway. Push checks down to faster layers.';
      else if (m.flakyPerDay >= 1) v.textContent = 'About ' + (Math.round(m.flakyPerDay * 10) / 10) + ' red runs a day are pure noise. After a week of that, nobody trusts red. Fewer, better end-to-end tests.';
      else v.textContent = 'Fast and quiet, but ' + (40 - Math.round(m.caught)) + ' bugs get through. Look at which kind is escaping and add tests in the layer that can see it.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ u: st.u, a: st.a, e: st.e, caught: Math.round(m.caught), minutes: Math.round(m.minutes * 10) / 10 })); }
    }
    var stop = wire(el, function (e) { st[e.target.getAttribute('data-k')] = +e.target.value; draw(); });
    draw();
    return function () { stop(); if (nets) { nets.stop(); nets = null; } };
  }

  /* ================================================================ flaky: a little flake per test becomes a red pipeline */
  var FLK = { flakyShare: 0.16, stableFactor: 0.05, bugRate: 0.3, runs: 30, visible: 0.25 };
  function flakyRates(p, fixWaits) {
    var f = fixWaits ? 0.4 : 1;
    var stable = p * FLK.stableFactor * f;
    var flaky = p * (1 - (1 - FLK.flakyShare) * FLK.stableFactor) / FLK.flakyShare * f;
    return { stable: Math.min(stable, 0.5), flaky: Math.min(flaky, 0.9) };
  }
  function flakyModel(n, p, retries, quarantine, fixWaits) {
    var r = flakyRates(p, fixWaits), k = retries + 1;
    var nf = Math.round(n * FLK.flakyShare), ns = n - nf;
    if (quarantine) nf = 0;
    var green = Math.pow(1 - Math.pow(r.stable, k), ns) * Math.pow(1 - Math.pow(r.flaky, k), nf);
    var bugSeen = Math.pow(FLK.bugRate, k);
    return { green: green, bugSeen: bugSeen, quarantined: quarantine ? Math.round(n * FLK.flakyShare) : 0,
             bugVisible: bugSeen >= FLK.visible, redPerDay: FLK.runs * (1 - green) };
  }
  function flakyOk(m) { return m.green >= 0.95 && m.bugVisible; }
  function labFlaky(el, done) {
    var st = { n: 400, p: 0.005, retries: 0, quarantine: false, fix: false }, fired = false, gname = id('r');
    el.innerHTML = '<div class="lab lab-flaky"><div class="lab-brief"><b>The setup:</b> an end-to-end suite where most tests are solid and about 16% are flaky ' +
      '(timing, shared data, real network). One test, <i>checkout total</i>, also guards a <b>real race-condition bug</b> that breaks checkout in 30% of runs. ' +
      'The team runs the suite ' + FLK.runs + ' times a day. Get the pipeline trustworthy without hiding that bug.</div><div class="lab-cols"><div class="lab-ctl">' +
      slider('n', 'Tests in the suite', '', 50, 1000, 10, st.n) +
      slider('p', 'Average flake rate per test', 'chance a test fails for no reason on one run', 0.001, 0.02, 0.001, st.p) +
      '<fieldset class="lab-seg"><legend>Automatic retries on failure</legend>' + [0, 1, 2, 3].map(function (r) {
        return '<label><input type="radio" name="' + gname + '" value="' + r + '"' + (r === 0 ? ' checked' : '') + '> ' + (r === 0 ? 'None' : r) + '</label>';
      }).join('') + '</fieldset>' +
      '<label class="lab-tog"><input type="checkbox" data-t="quarantine"><span><b>Quarantine the flaky tests</b><small>They still run, off the critical path, each with an owner and a fix-by date</small></span></label>' +
      '<label class="lab-tog"><input type="checkbox" data-t="fix"><span><b>Fix the waits</b><small>Replace fixed sleeps with auto-waiting on real conditions: cuts every flake rate by 60%</small></span></label></div>' +
      '<div class="lab-out"><div class="lab-kpis"><div><span>Runs that come back green</span><b data-r="green"></b><small>goal: 95% or more</small></div>' +
      '<div><span>Real bug shows up in</span><b data-r="bug"></b><small>of runs (it breaks 30% of checkouts)</small></div></div>' +
      '<div class="lab-runs" data-r="runs" role="img"></div><div class="ch-legend"><span><i class="s1"></i>green run</span><span><i class="s3"></i>red: flaky noise</span><span><i class="s2"></i>red: the real bug</span></div>' +
      '<p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function draw() {
      q('[data-o=n]').textContent = num(st.n);
      q('[data-o=p]').textContent = pct(st.p, 1);
      var m = flakyModel(st.n, st.p, st.retries, st.quarantine, st.fix);
      q('[data-r=green]').textContent = pct(m.green, 0);
      q('[data-r=bug]').textContent = pct(m.bugSeen, 1);
      var r = rng(11 + st.n + Math.round(st.p * 1000) + st.retries * 7 + (st.quarantine ? 3 : 0) + (st.fix ? 5 : 0)), cells = '', reds = 0, bugs = 0;
      for (var i = 0; i < FLK.runs; i++) {
        var isBug = r() < m.bugSeen, noise = r() > m.green, cls = isBug ? 'bug' : noise ? 'noise' : 'pass';
        if (isBug) bugs++; else if (noise) reds++;
        cells += '<i class="' + cls + '"></i>';
      }
      var runsEl = q('[data-r=runs]');
      runsEl.innerHTML = cells;
      runsEl.setAttribute('aria-label', 'One day, ' + FLK.runs + ' runs: ' + (FLK.runs - reds - bugs) + ' green, ' + reds + ' red from flaky tests, ' + bugs + ' red from the real bug');
      var ok = flakyOk(m), v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'Trustworthy: red now means something, and the race condition still turns runs red often enough for someone to chase it. That is what quarantine with owners plus fixing root causes buys you.';
      else if (!m.bugVisible) v.textContent = 'Green, but the real bug now shows up in only ' + pct(m.bugSeen, 1) + ' of runs. Retries passed it on the second try, so customers will find it instead. Turn retries off and remove the noise another way.';
      else if (st.quarantine && !st.fix) v.textContent = 'Better: quarantined tests no longer block anyone. The rest still flake a little. Fix the waits too.';
      else v.textContent = 'Only ' + pct(m.green, 0) + ' of runs are green, about ' + Math.round(m.redPerDay) + ' red runs a day. People start re-running until it passes and stop reading failures.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ n: st.n, p: st.p, retries: st.retries, quarantine: st.quarantine, fix: st.fix, green: Math.round(m.green * 1000) / 10 })); }
    }
    var stop = wire(el, function (e) { var k = e.target.getAttribute('data-k'); st[k] = +e.target.value; draw(); });
    function onChange(e) {
      if (e.target.type === 'radio') { st.retries = +e.target.value; draw(); }
      var t = e.target.getAttribute && e.target.getAttribute('data-t');
      if (t) { st[t] = !!e.target.checked; draw(); }
    }
    el.addEventListener('change', onChange);
    draw();
    return function () { stop(); el.removeEventListener('change', onChange); };
  }

  /* ================================================================ mutant: kill the mutants of a shipping-fee function */
  // The original: free shipping on home orders of 50 or more; abroad adds 10; express adds 7.
  function feeOriginal(t, home, ex) { var f = (t >= 50 && home) ? 0 : 5; if (!home) f += 10; if (ex) f += 7; return f; }
  var MUTANTS = [
    ['m1', 'total > 50 instead of >= 50', function (t, h, x) { var f = (t > 50 && h) ? 0 : 5; if (!h) f += 10; if (x) f += 7; return f; }],
    ['m2', 'threshold typed as 40', function (t, h, x) { var f = (t >= 40 && h) ? 0 : 5; if (!h) f += 10; if (x) f += 7; return f; }],
    ['m3', 'or instead of and', function (t, h, x) { var f = (t >= 50 || h) ? 0 : 5; if (!h) f += 10; if (x) f += 7; return f; }],
    ['m4', 'abroad adds 1, not 10', function (t, h, x) { var f = (t >= 50 && h) ? 0 : 5; if (!h) f += 1; if (x) f += 7; return f; }],
    ['m5', 'express ignored', function (t, h, x) { var f = (t >= 50 && h) ? 0 : 5; if (!h) f += 10; return f; }],
    ['m6', 'express only for home orders', function (t, h, x) { var f = (t >= 50 && h) ? 0 : 5; if (!h) f += 10; if (x && h) f += 7; return f; }],
    ['m7', 'total rounded before the check', function (t, h, x) { var f = (Math.round(t) >= 50 && h) ? 0 : 5; if (!h) f += 10; if (x) f += 7; return f; }],
    ['m8', 'express free on big orders', function (t, h, x) { var f = (t >= 50 && h) ? 0 : 5; if (!h) f += 10; if (x && t < 50) f += 7; return f; }]];
  function killedBy(test) {
    var want = feeOriginal(test.total, test.home, test.express), out = [];
    MUTANTS.forEach(function (m) { if (m[2](test.total, test.home, test.express) !== want) out.push(m[0]); });
    return out;
  }
  function lineCoverage(tests) {
    // lines of the original: L1 free-shipping check (both outcomes), L2 abroad, L3 express
    var seen = { free: false, paid: false, abroad: false, express: false };
    tests.forEach(function (t) { if (t.total >= 50 && t.home) seen.free = true; else seen.paid = true; if (!t.home) seen.abroad = true; if (t.express) seen.express = true; });
    var n = 0; for (var k in seen) if (seen[k]) n++;
    return n / 4;
  }
  function labMutant(el, done) {
    var tests = [], fired = false, tid = id('t'), cid = id('c'), xid = id('x');
    el.innerHTML = '<div class="lab lab-mut"><div class="lab-brief"><b>The code under test:</b>' +
      '<pre class="lab-code">def shipping_fee(total, country, express):\n    fee = 0 if (total >= 50 and country == "home") else 5\n    if country != "home":\n        fee += 10\n    if express:\n        fee += 7\n    return fee</pre>' +
      'Eight <b>mutants</b> of it are hiding: each is the original with one small slip, the kind a hurried human or an AI assistant makes. ' +
      'A test kills a mutant when the mutant gives a different answer. Write test inputs; the expected fee comes from the original (your oracle).</div>' +
      '<div class="lab-cols"><div class="lab-ctl"><label class="ui-field"><span>Order total</span><input id="' + tid + '" type="number" min="0" max="500" step="0.01" value="20" inputmode="decimal"></label>' +
      '<label class="ui-field"><span>Country</span><select id="' + cid + '"><option value="home">home</option><option value="abroad">abroad</option></select></label>' +
      '<label class="lab-tog"><input type="checkbox" id="' + xid + '"><span><b>Express delivery</b></span></label>' +
      '<div class="ui-row"><button type="button" class="ui-btn primary" data-act="add">Add this test</button><button type="button" class="ui-btn ghost" data-act="clear">Start over</button></div>' +
      '<p class="small muted">Goal: kill all eight with six tests or fewer. Watch the line coverage: it hits 100% long before the mutants are dead.</p></div>' +
      '<div class="lab-out"><div class="lab-kpis"><div><span>Mutants killed</span><b data-r="killed"></b><small data-r="tests"></small></div>' +
      '<div><span>Line coverage</span><b data-r="cov"></b><small>what most dashboards show</small></div></div>' +
      '<ul class="lab-checks" data-r="mutants"></ul><table class="lab-table" data-r="table"></table><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function draw() {
      var dead = {};
      tests.forEach(function (t) { killedBy(t).forEach(function (m) { dead[m] = true; }); });
      var nDead = Object.keys(dead).length;
      q('[data-r=killed]').textContent = nDead + ' / 8';
      q('[data-r=tests]').textContent = tests.length + ' test' + (tests.length === 1 ? '' : 's') + ' written';
      q('[data-r=cov]').textContent = tests.length ? pct(lineCoverage(tests), 0) : '0%';
      q('[data-r=mutants]').innerHTML = MUTANTS.map(function (m) {
        return '<li class="' + (dead[m[0]] ? 'ok' : '') + '"><b>' + (dead[m[0]] ? 'Killed: ' : 'Alive: ') + esc(m[1]) + '</b></li>';
      }).join('');
      q('[data-r=table]').innerHTML = tests.length ? '<thead><tr><th>Total</th><th>Country</th><th>Express</th><th>Expected fee</th><th>Kills</th></tr></thead><tbody>' +
        tests.map(function (t) {
          var k = killedBy(t);
          return '<tr><td class="pos">' + t.total + '</td><td>' + (t.home ? 'home' : 'abroad') + '</td><td>' + (t.express ? 'yes' : 'no') + '</td><td class="pos">' +
            feeOriginal(t.total, t.home, t.express) + '</td><td>' + (k.length ? k.length + ' mutant' + (k.length === 1 ? '' : 's') : 'none') + '</td></tr>';
        }).join('') + '</tbody>' : '';
      var ok = nDead === 8 && tests.length <= 6, v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'Every mutant dead with ' + tests.length + ' tests. The killers sit on the boundaries: exactly 50, just under 50 (49.5 catches the rounding slip), and the combinations (abroad with express, a big order with express).';
      else if (nDead === 8) v.textContent = 'All eight dead, but with ' + tests.length + ' tests. Three well-chosen boundary tests can do it. Start over and aim for fewer, sharper tests.';
      else if (tests.length && lineCoverage(tests) === 1) v.textContent = '100% line coverage and still ' + (8 - nDead) + ' mutants alive. Coverage says the code ran, not that a wrong answer would be noticed. Try the edges.';
      else v.textContent = tests.length ? 'Keep going. Which slips would your tests not notice? Think about the boundary at 50 and the combinations.' : 'Add your first test.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ tests: tests.length })); }
    }
    function onClick(e) {
      var b = e.target.closest && e.target.closest('[data-act]');
      if (!b) return;
      if (b.getAttribute('data-act') === 'clear') { tests = []; draw(); return; }
      var t = parseFloat(q('#' + tid).value);
      if (isNaN(t) || t < 0 || t > 500) { q('[data-r=verdict]').textContent = 'Enter an order total between 0 and 500.'; return; }
      if (tests.length >= 12) { q('[data-r=verdict]').textContent = 'Twelve tests is plenty. Start over and choose sharper ones.'; return; }
      tests.push({ total: Math.round(t * 100) / 100, home: q('#' + cid).value === 'home', express: !!q('#' + xid).checked });
      draw();
    }
    el.addEventListener('click', onClick);
    draw();
    return function () { el.removeEventListener('click', onClick); };
  }

  /* ================================================================ evals: how many eval cases do you need? */
  function erf(x) {                      // Abramowitz and Stegun 7.1.26
    var s = x < 0 ? -1 : 1; x = Math.abs(x);
    var t = 1 / (1 + 0.3275911 * x);
    var y = 1 - (((((1.061405429 * t - 1.453152027) * t) + 1.421413741) * t - 0.284496736) * t + 0.254829592) * t * Math.exp(-x * x);
    return s * y;
  }
  function phi(z) { return 0.5 * (1 + erf(z / Math.SQRT2)); }
  var ZA = { '0.01': 2.5758, '0.05': 1.96, '0.1': 1.6449 };
  function evalPower(n, p0, p1, alpha) {
    var za = ZA[String(alpha)] || 1.96, pb = (p0 + p1) / 2, d = Math.abs(p0 - p1);
    var se0 = Math.sqrt(2 * pb * (1 - pb) / n), se1 = Math.sqrt((p0 * (1 - p0) + p1 * (1 - p1)) / n);
    return phi((d - za * se0) / se1);
  }
  function evalNeeded(p0, p1, alpha, power) {
    for (var n = 10; n <= 20000; n += 10) if (evalPower(n, p0, p1, alpha) >= power) return n;
    return 20000;
  }
  var EV = { p0: 0.86, p1: 0.81 };
  function labEvals(el, done) {
    var st = { n: 50, alpha: 0.05 }, fired = false, gname = id('a');
    el.innerHTML = '<div class="lab lab-ev"><div class="lab-brief"><b>The setup:</b> your support assistant passes <b>86%</b> of its eval cases. A new prompt ' +
      'is cheaper but might drop that to <b>81%</b>. You run both on the same number of cases and compare. How many cases before a 5-point drop shows up ' +
      'reliably, and a lucky difference doesn\'t fool you?</div><div class="lab-cols"><div class="lab-ctl">' +
      slider('n', 'Eval cases per version', '', 20, 2000, 10, st.n) +
      '<fieldset class="lab-seg"><legend>False-alarm rate you accept</legend>' + [0.01, 0.05, 0.1].map(function (a) {
        return '<label><input type="radio" name="' + gname + '" value="' + a + '"' + (a === 0.05 ? ' checked' : '') + '> ' + Math.round(a * 100) + '%</label>';
      }).join('') + '</fieldset>' +
      '<p class="small muted">Power is the chance the comparison flags the regression when it is real. 80% is the usual minimum. The false-alarm rate is how often a ' +
      'difference this big appears by luck when nothing changed.</p></div>' +
      '<div class="lab-out"><div class="lab-kpis"><div><span>Chance to catch the drop</span><b data-r="power"></b><small>power, goal 80% or more</small></div>' +
      '<div><span>Cases needed for 80%</span><b data-r="need"></b><small>per version, at this false-alarm rate</small></div></div>' +
      '<div data-r="chart"></div><p class="lab-verdict" data-r="verdict" role="status"></p></div></div></div>';
    function q(s) { return el.querySelector(s); }
    function draw() {
      q('[data-o=n]').textContent = num(st.n);
      var pw = evalPower(st.n, EV.p0, EV.p1, st.alpha), need = evalNeeded(EV.p0, EV.p1, st.alpha, 0.8);
      q('[data-r=power]').textContent = pct(pw, 0);
      q('[data-r=need]').textContent = num(need);
      var pts = [], xs = [];
      for (var n = 50; n <= 2000; n += 50) { pts.push(evalPower(n, EV.p0, EV.p1, st.alpha)); xs.push(n); }
      q('[data-r=chart]').innerHTML = chart([{ pts: pts, cls: 's1', label: 'Power by eval set size' }],
        { ymax: 1, target: 0.8, targetLabel: '80% power', yfmt: function (v) { return Math.round(v * 100) + '%'; }, xlabel: function (i) { return xs[i]; },
          aria: 'Power to detect a drop from 86% to 81% as the eval set grows' });
      var ok = pw >= 0.8 && st.alpha <= 0.05, v = q('[data-r=verdict]');
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      if (ok) v.textContent = 'With ' + num(st.n) + ' cases a 5-point drop is caught ' + pct(pw, 0) + ' of the time. That is why serious eval sets have hundreds of cases per behaviour you care about, and why a 50-case set is a smoke test, not a verdict.';
      else if (pw >= 0.8) v.textContent = 'Enough power, but a 10% false-alarm rate means one comparison in ten cries wolf. Tighten it to 5% and add cases.';
      else v.textContent = 'At ' + num(st.n) + ' cases you would miss this regression ' + pct(1 - pw, 0) + ' of the time. Small eval sets make every prompt change look safe.';
      if (ok && !fired && done) { fired = true; done(100, JSON.stringify({ n: st.n, alpha: st.alpha, power: Math.round(pw * 100) })); }
    }
    var stop = wire(el, function (e) { st.n = +e.target.value; draw(); });
    function onChange(e) { if (e.target.type === 'radio') { st.alpha = +e.target.value; draw(); } }
    el.addEventListener('change', onChange);
    draw();
    return function () { stop(); el.removeEventListener('change', onChange); };
  }

  /* ================================================================ census: capture-recapture estimate of hidden bugs */
  var RELEASES = [
    { name: 'Release 3.1: payments', a: 24, b: 20, both: 10, total: 48 },
    { name: 'Release 3.2: settings', a: 18, b: 15, both: 9, total: 31 },
    { name: 'Release 4.0: the rewrite', a: 40, b: 33, both: 12, total: 120 }];
  function lincoln(a, b, both) { return both ? a * b / both : null; }
  function chapman(a, b, both) { return (a + 1) * (b + 1) / (both + 1) - 1; }
  function labCensus(el, done) {
    var answers = [null, null, null], fired = false;
    el.innerHTML = '<div class="lab lab-census"><div class="lab-brief"><b>The setup:</b> for each release, two testers explored separately for a day. ' +
      'Biologists count fish this way: catch some, tag them, catch again, see how many are tagged. If tester B re-found half of what A found, ' +
      'A probably found about half of everything. <b>Estimated total = A x B / both</b> (the Lincoln-Petersen estimate). Estimate how many bugs each release really has.</div>' +
      '<div class="lab-census-list">' + RELEASES.map(function (r, i) {
        var fid = id('e');
        return '<section class="lab-out lab-rel" data-i="' + i + '"><h3>' + esc(r.name) + '</h3>' +
          '<div class="lab-dots" role="img" aria-label="Tester A found ' + r.a + ' bugs, tester B found ' + r.b + ', ' + r.both + ' were found by both">' +
          dots(r.a - r.both, 'a') + dots(r.both, 'ab') + dots(r.b - r.both, 'b') + '</div>' +
          '<dl class="lab-dl"><div><dt>Tester A found</dt><dd>' + r.a + '</dd></div><div><dt>Tester B found</dt><dd>' + r.b + '</dd></div><div><dt>Found by both</dt><dd>' + r.both + '</dd></div></dl>' +
          '<div class="ui-row lab-guess"><label class="ui-field"><span>Your estimate of all bugs in this release</span><input id="' + fid + '" type="number" min="1" max="999" inputmode="numeric"></label>' +
          '<button type="button" class="ui-btn primary" data-act="check" data-i="' + i + '">Check</button></div><p class="lab-verdict" data-r="v' + i + '" role="status" hidden></p></section>';
      }).join('') + '</div><div class="ch-legend"><span><i class="s1"></i>found by A only</span><span><i class="s2"></i>found by both</span><span><i class="s3"></i>found by B only</span></div>' +
      '<p class="lab-verdict" data-r="sum" role="status"></p></div>';
    function dots(n, cls) { var s = ''; for (var i = 0; i < n; i++) s += '<i class="' + cls + '"></i>'; return s; }
    function q(s) { return el.querySelector(s); }
    function summary() {
      var good = answers.filter(function (x) { return x === true; }).length, v = q('[data-r=sum]');
      v.className = 'lab-verdict ' + (good === 3 ? 'ok' : '');
      v.textContent = good === 3 ? 'Three for three. Use it after an exploratory round to say "we found 60, there are probably about 120" instead of "we tested it". It runs low when some bugs are much easier to find than others, so read it as a floor.'
        : good + ' of 3 releases estimated within 20%.';
      if (good === 3 && !fired && done) { fired = true; done(100, JSON.stringify({ releases: 3 })); }
    }
    function onClick(e) {
      var b = e.target.closest && e.target.closest('[data-act=check]');
      if (!b) return;
      var i = +b.getAttribute('data-i'), r = RELEASES[i], sec = el.querySelector('.lab-rel[data-i="' + i + '"]');
      var guess = parseFloat(sec.querySelector('input').value), v = q('[data-r=v' + i + ']');
      v.hidden = false;
      if (isNaN(guess) || guess < 1) { v.className = 'lab-verdict'; v.textContent = 'Enter a number first.'; return; }
      var found = r.a + r.b - r.both, err = Math.abs(guess - r.total) / r.total, ok = err <= 0.2;
      answers[i] = ok;
      v.className = 'lab-verdict ' + (ok ? 'ok' : '');
      v.textContent = (ok ? 'Within 20%. ' : 'Off by ' + Math.round(err * 100) + '%. ') + 'This release really had ' + r.total + ' bugs. The testers found ' + found +
        ' between them, so about ' + (r.total - found) + ' were still hiding. Lincoln-Petersen gives ' + Math.round(lincoln(r.a, r.b, r.both)) +
        ' (the Chapman correction for small samples: ' + Math.round(chapman(r.a, r.b, r.both)) + ').';
      summary();
    }
    el.addEventListener('click', onClick);
    summary();
    return function () { el.removeEventListener('click', onClick); };
  }

  var LABS = { pyramid: labPyramid, flaky: labFlaky, mutant: labMutant, evals: labEvals, census: labCensus };
  PX.lab = function (el, name, onDone) {
    var f = LABS[name];
    if (!el || !f) return function () {};
    return f(el, function (score, detail) { if (onDone) { try { onDone(score, detail); } catch (e) { console.error(e); } } }) || function () {};
  };
  PX.labTest = { pyramidModel: pyramidModel, pyramidOk: pyramidOk, PYR: PYR, flakyModel: flakyModel, flakyOk: flakyOk,
                 feeOriginal: feeOriginal, MUTANTS: MUTANTS, killedBy: killedBy, lineCoverage: lineCoverage,
                 evalPower: evalPower, evalNeeded: evalNeeded, lincoln: lincoln, chapman: chapman, RELEASES: RELEASES };
})();
