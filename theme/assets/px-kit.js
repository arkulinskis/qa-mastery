/* px-kit.js: QA Mastery's drawing engines (the parts Python is too slow or clumsy for). window.PX:
     PX.today()                the browser's local date, YYYY-MM-DD (streaks and due dates follow the member's day)
     PX.fmtDate(iso, style)    'short' (6 Nov 2026), 'long' (6 November 2026), 'month', 'time'
     PX.weekday(day)           'M', 'T', ...
     PX.verifyUrl(code)        the public verification address of a credential
     PX.seal(size, label)      the verification stamp (SVG string): a hexagon with the green beetle
     PX.ring(pct, size, label) a progress ring (SVG string)
     PX.confetti()             a short burst of paper squares (skipped under reduced motion)
     PX.cert(c)                the 1000x707 certificate; c = {holder, credential, code, issued, status, demo, modules, track}
     PX.fitCert(wrap)          scale a certificate to its wrapper; returns a cleanup function
     PX.fig(name, opts)        a line diagram (SVG string) for a module or program (FIGS below). Colours come from CSS
                               variables, so it themes itself.
     PX.bugboard(el)           the landing hero: a tray of twelve bug species a test run turns from red to green
     PX.beetle(size, cls)      the green-bug mark (SVG string)
     PX.radar(rows, opts)      the Bug Sense Check radar (SVG string): one spoke per program, weak spokes in bug red
   Python reaches these through client_code/px.py and the Certificate / Seal / Ring / Hero / BugBoard components. */
(function () {
  'use strict';
  var PX = window.PX = window.PX || {};
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) {
      return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c];
    });
  }
  function reduced() { return !!(window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); }

  PX.today = function () {
    var d = new Date();
    return d.getFullYear() + '-' + String(d.getMonth() + 1).padStart(2, '0') + '-' + String(d.getDate()).padStart(2, '0');
  };
  PX.fmtDate = function (iso, style) {
    if (!iso) return '';
    var d = iso.length <= 10 ? new Date(iso + 'T12:00:00') : new Date(iso);
    if (isNaN(d.getTime())) return '';
    if (style === 'time') return d.toLocaleString(undefined, { day: 'numeric', month: 'short', hour: '2-digit', minute: '2-digit' });
    var opts = style === 'long' ? { day: 'numeric', month: 'long', year: 'numeric' }
      : style === 'month' ? { month: 'long', year: 'numeric' } : { day: 'numeric', month: 'short', year: 'numeric' };
    return d.toLocaleDateString(undefined, opts);
  };
  PX.weekday = function (day) { return 'SMTWTFS'[new Date(day + 'T12:00:00').getDay()]; };
  PX.verifyUrl = function (code) { return location.origin + location.pathname + '#verify/' + encodeURIComponent(code); };

  /* ---------------------------------------------------------------- the stamp */
  PX.seal = function (size, label) {
    var s = size || 120, id = 'sl' + Math.random().toString(36).slice(2, 7);
    var hex = function (r) {
      var p = [];
      for (var i = 0; i < 6; i++) { var a = Math.PI / 6 + i * Math.PI / 3; p.push((50 + r * Math.cos(a)).toFixed(2) + ',' + (50 + r * Math.sin(a)).toFixed(2)); }
      return p.join(' ');
    };
    return '<svg class="px-seal" width="' + s + '" height="' + s + '" viewBox="0 0 100 100" role="img" aria-label="QA Mastery verification stamp">' +
      '<defs><path id="' + id + '" d="M50 50m-33 0a33 33 0 1 1 66 0a33 33 0 1 1-66 0"/></defs>' +
      '<polygon points="' + hex(48) + '" fill="var(--seal-bg, #14794a)"/>' +
      '<polygon points="' + hex(43.5) + '" fill="none" stroke="var(--seal-ink, #fff)" stroke-width=".9" opacity=".75"/>' +
      '<text font-family="JetBrains Mono, ui-monospace, monospace" font-weight="700" font-size="6.4" letter-spacing="1.2" fill="var(--seal-ink, #fff)"><textPath href="#' + id + '" startOffset="0">' +
      esc(label || 'QA MASTERY · VERIFIED · CAUGHT GREEN ·') + '</textPath></text>' +
      '<g fill="none" stroke="var(--seal-ink, #fff)" stroke-width="2.2" stroke-linecap="round">' +
      '<path d="M43 44l-6-3M43 50h-7M43 56l-6 4M57 44l6-3M57 50h7M57 56l6 4M47 34l-3-5M53 34l3-5"/></g>' +
      '<circle cx="50" cy="37" r="4" fill="var(--seal-ink, #fff)"/>' +
      '<path d="M50 40c-6 0-8.5 4.5-8.5 10 0 6.5 3.8 11 8.5 11s8.5-4.5 8.5-11c0-5.5-2.5-10-8.5-10z" fill="var(--seal-ink, #fff)"/>' +
      '<path d="M45.5 50.5l3.2 3.2 6-6.2" fill="none" stroke="var(--seal-bg, #14794a)" stroke-width="2.2" stroke-linecap="round" stroke-linejoin="round"/>' +
      '<circle cx="50" cy="72" r="1.8" fill="var(--seal-accent, #d2452f)"/></svg>';
  };

  PX.ring = function (pct, size, label) {
    var s = size || 64, r = s / 2 - 5, c = 2 * Math.PI * r, p = Math.max(0, Math.min(100, pct || 0));
    return '<span class="px-ring" style="width:' + s + 'px;height:' + s + 'px" role="img" aria-label="' + p + '% complete"><svg width="' + s + '" height="' + s + '" aria-hidden="true">' +
      '<circle cx="' + s / 2 + '" cy="' + s / 2 + '" r="' + r + '" fill="none" stroke="var(--c-surface-2)" stroke-width="5"/>' +
      '<circle cx="' + s / 2 + '" cy="' + s / 2 + '" r="' + r + '" fill="none" stroke="var(--c-brand)" stroke-width="5" stroke-linecap="round" stroke-dasharray="' + (c * p / 100).toFixed(1) + ' ' + c.toFixed(1) + '" transform="rotate(-90 ' + s / 2 + ' ' + s / 2 + ')"/></svg>' +
      '<b aria-hidden="true">' + esc(label != null && label !== '' ? label : p + '%') + '</b></span>';
  };

  PX.confetti = function () {
    if (reduced()) return;
    var box = document.createElement('div'); box.className = 'px-confetti'; box.setAttribute('aria-hidden', 'true');
    var cols = ['#14794a', '#5fd38d', '#13201a', '#d2452f', '#b8e6c8'];
    for (var i = 0; i < 64; i++) {
      var p = document.createElement('i');
      p.style.left = Math.random() * 100 + 'vw';
      p.style.background = cols[i % cols.length];
      p.style.animationDuration = (1.6 + Math.random() * 1.6) + 's';
      p.style.animationDelay = (Math.random() * .35) + 's';
      p.style.transform = 'rotate(' + Math.random() * 180 + 'deg)';
      box.appendChild(p);
    }
    document.body.appendChild(box);
    setTimeout(function () { box.remove(); }, 3800);
  };

  /* ---------------------------------------------------------------- diagrams */
  /* A diagram spec: nodes [id, x, y, w, label, kind] on a 400x225 grid, edges [from, to, dashed?].
     kind: '' (plain box), 'b' (brand: the good move), 'a' (accent: the bug, risk or gate), 'g' (ghost: context/data) */
  /* Generic diagrams. Every module and program has its own, written next to its content (FIGS in
     server_code/content_*.py) and built into window.QA_FIGS by tools/build_figs.py; those are merged in below. */
  var FIGS = {
    director: { cap: 'Find the risk, test what matters, watch production, learn', n: [
      ['r', 10, 30, 110, 'risks', 'a'], ['t', 145, 30, 110, 'tests that matter', 'b'], ['s', 280, 30, 110, 'ship safely', ''],
      ['w', 280, 140, 110, 'watch production', 'g'], ['l', 145, 140, 110, 'learn', 'b'], ['q', 10, 140, 110, 'new questions', '']],
      e: [['r', 't'], ['t', 's'], ['s', 'w'], ['w', 'l'], ['l', 'q'], ['q', 'r', 1]] },
    judgement: { cap: 'Green or red: the same statement, judged by evidence', n: [
      ['c', 10, 100, 100, 'a statement', 'g'], ['g', 150, 40, 110, 'green: do it', 'b'], ['x', 150, 160, 110, 'red: a flag', 'a'],
      ['w', 290, 100, 100, 'the why', '']],
      e: [['c', 'g'], ['c', 'x'], ['g', 'w'], ['x', 'w']] },
    strategy: { cap: 'A test strategy: risks first, then the right level for each', n: [
      ['r', 10, 100, 100, 'risk list', 'a'], ['d', 150, 30, 110, 'test deep', 'b'], ['l', 150, 100, 110, 'test light', ''],
      ['a', 150, 170, 110, 'accept + watch', 'g'], ['o', 295, 100, 95, 'evidence', 'b']],
      e: [['r', 'd'], ['r', 'l'], ['r', 'a'], ['d', 'o'], ['l', 'o'], ['a', 'o', 1]] },
    influence: { cap: 'Four rounds, one panel, one verdict', n: [
      ['s', 10, 30, 110, 'test strategy', 'b'], ['t', 145, 30, 110, 'deep dive', ''], ['r', 280, 30, 110, 'release call', 'a'],
      ['e', 280, 140, 110, 'the CTO', ''], ['v', 145, 140, 110, 'verdict', 'b'], ['d', 10, 140, 110, 'debrief', 'g']],
      e: [['s', 't'], ['t', 'r'], ['r', 'e'], ['e', 'v'], ['v', 'd']] },
    metrics: { cap: 'Measure outcomes, not activity', n: [
      ['a', 10, 40, 110, 'test counts', 'g'], ['b', 10, 150, 110, 'coverage %', 'g'], ['e', 160, 40, 110, 'escaped bugs', 'b'],
      ['f', 160, 150, 110, 'change failures', 'b'], ['o', 300, 95, 90, 'quality', 'a']],
      e: [['a', 'e', 1], ['b', 'f', 1], ['e', 'o'], ['f', 'o']] },
    casefile: { cap: 'What happened, the gap the tests missed, the lesson', n: [
      ['h', 10, 100, 100, 'what happened', 'a'], ['g', 150, 40, 110, 'the testing gap', ''], ['c', 150, 160, 110, 'the cost', 'g'],
      ['l', 290, 100, 100, 'the lesson', 'b']],
      e: [['h', 'g'], ['h', 'c'], ['g', 'l'], ['c', 'l', 1]] },
    library: { cap: 'Primary sources, checked, sorted by program', n: [
      ['b', 10, 40, 90, 'books', 'g'], ['p', 10, 110, 90, 'papers', 'g'], ['t', 10, 180, 90, 'tools', 'g'],
      ['l', 160, 110, 90, 'library', 'b'], ['m', 300, 110, 90, 'modules', 'a']],
      e: [['b', 'l'], ['p', 'l'], ['t', 'l'], ['l', 'm']] },
    studio: { cap: 'A bug report a developer can act on in one read', n: [
      ['t', 10, 20, 110, 'clear title', 'b'], ['s', 10, 100, 110, 'steps + data', ''], ['o', 10, 180, 110, 'expected oracle', ''],
      ['a', 150, 100, 100, 'actual + proof', 'a'], ['i', 285, 60, 105, 'impact', 'b'], ['f', 285, 140, 105, 'fixed fast', 'g']],
      e: [['t', 'a'], ['s', 'a'], ['o', 'a'], ['a', 'i'], ['i', 'f']] },
    riskplan: { cap: 'Each risk gets a level, a test and a signal', n: [
      ['r', 10, 100, 100, 'what can fail', 'a'], ['d', 150, 30, 110, 'test deep', 'b'], ['l', 150, 100, 110, 'test light', ''],
      ['a', 150, 170, 110, 'accept + watch', 'g'], ['s', 295, 100, 95, 'tripwire', 'b']],
      e: [['r', 'd'], ['r', 'l'], ['r', 'a'], ['a', 's', 1], ['d', 's']] },
    pyramid: { cap: 'Many fast checks low down, a few slow ones on top', n: [
      ['e', 145, 20, 110, 'end-to-end', 'a'], ['a', 115, 85, 170, 'API + integration', ''], ['u', 70, 150, 260, 'unit tests: fast, many', 'b']],
      e: [['e', 'a'], ['a', 'u']] },
    flaky: { cap: 'A little flake per test becomes a red run', n: [
      ['t', 10, 100, 100, '400 tests', 'g'], ['p', 150, 40, 110, '0.5% flake each', 'a'], ['r', 150, 160, 110, 'retries', ''],
      ['g', 290, 40, 100, '13% green runs', 'a'], ['h', 290, 160, 100, 'hidden bugs', 'a']],
      e: [['t', 'p'], ['p', 'g'], ['t', 'r'], ['r', 'h', 1]] },
    mutant: { cap: 'A test suite is only as good as the mutants it kills', n: [
      ['c', 10, 100, 90, 'the code', 'g'], ['m', 140, 30, 110, 'mutants', 'a'], ['t', 140, 170, 110, 'your tests', 'b'],
      ['k', 290, 100, 100, 'killed?', 'b']],
      e: [['c', 'm'], ['m', 'k'], ['t', 'k']] },
    evals: { cap: 'Enough eval cases to tell a regression from noise', n: [
      ['b', 10, 40, 110, 'baseline 86%', 'g'], ['n', 10, 160, 110, 'candidate 81%', 'a'], ['s', 160, 100, 100, 'sample size', 'b'],
      ['p', 295, 40, 95, 'power', ''], ['f', 295, 160, 95, 'false alarms', '']],
      e: [['b', 's'], ['n', 's'], ['s', 'p'], ['s', 'f']] },
    census: { cap: 'Two testers, the overlap, the bugs still hiding', n: [
      ['a', 10, 40, 110, 'tester A finds', 'b'], ['b', 10, 160, 110, 'tester B finds', 'b'], ['o', 160, 100, 90, 'both found', 'g'],
      ['n', 290, 100, 100, 'est. total', 'a']],
      e: [['a', 'o'], ['b', 'o'], ['o', 'n']] },
  };
  if (window.QA_FIGS) { for (var fk in window.QA_FIGS) { if (Object.prototype.hasOwnProperty.call(window.QA_FIGS, fk)) FIGS[fk] = window.QA_FIGS[fk]; } }
  function renderFig(spec, opts) {
    opts = opts || {};
    var H = 26, byId = {}, out = '';
    spec.n.forEach(function (n) { byId[n[0]] = n; });
    var mid = function (n) { return [n[1] + n[3] / 2, n[2] + H / 2]; };
    var aid = 'ar' + Math.random().toString(36).slice(2, 7);
    out += '<defs><marker id="' + aid + '" viewBox="0 0 8 8" refX="7" refY="4" markerWidth="7" markerHeight="7" orient="auto-start-reverse"><path d="M0 0 8 4 0 8z" fill="var(--fig-line)"/></marker></defs>';
    spec.e.forEach(function (e) {
      var a = byId[e[0]], b = byId[e[1]];
      if (!a || !b) return;
      var p = mid(a), q = mid(b), x1, y1, x2, y2;
      if (Math.abs(q[0] - p[0]) > Math.abs(q[1] - p[1]) * 1.2) {
        x1 = p[0] < q[0] ? a[1] + a[3] : a[1]; y1 = p[1]; x2 = p[0] < q[0] ? b[1] : b[1] + b[3]; y2 = q[1];
      } else {
        x1 = p[0]; y1 = p[1] < q[1] ? a[2] + H : a[2]; x2 = q[0]; y2 = p[1] < q[1] ? b[2] : b[2] + H;
      }
      var cx = (x1 + x2) / 2;
      var d = Math.abs(y2 - y1) < 2 || Math.abs(x2 - x1) < 2 ? 'M' + x1 + ' ' + y1 + 'L' + x2 + ' ' + y2
        : (Math.abs(x2 - x1) > Math.abs(y2 - y1) ? 'M' + x1 + ' ' + y1 + 'C' + cx + ' ' + y1 + ' ' + cx + ' ' + y2 + ' ' + x2 + ' ' + y2
          : 'M' + x1 + ' ' + y1 + 'C' + x1 + ' ' + (y1 + y2) / 2 + ' ' + x2 + ' ' + (y1 + y2) / 2 + ' ' + x2 + ' ' + y2);
      out += '<path class="fe" d="' + d + '" fill="none" stroke="var(--fig-line)" stroke-width="1.3"' + (e[2] ? ' stroke-dasharray="4 3"' : '') + ' marker-end="url(#' + aid + ')"/>';
    });
    spec.n.forEach(function (n) {
      var k = n[5] || '';
      out += '<g class="fn' + (k ? ' k-' + k : '') + '"><rect x="' + n[1] + '" y="' + n[2] + '" width="' + n[3] + '" height="' + H + '" rx="5"/>' +
        '<text x="' + (n[1] + n[3] / 2) + '" y="' + (n[2] + 17) + '" text-anchor="middle">' + esc(n[4]) + '</text></g>';
    });
    var title = opts.title || spec.cap;
    return '<svg class="px-fig" viewBox="0 0 400 225" role="img" aria-label="' + esc(title) + '">' + out + '</svg>';
  }
  PX.fig = function (name, opts) { return renderFig(FIGS[name] || FIGS.director, opts); };
  PX.figCaption = function (name) { return (FIGS[name] || FIGS.director).cap; };

  /* ---------------------------------------------------------------- the landing hero: the specimen tray */
  /* Twelve bug species pinned in a collector's tray. A test run sweeps the tray and each one turns from bug red
     (found) to beetle green (caught). Each specimen links to the module that teaches how to catch it. */
  var SPECIMENS = [
    ['Fencepostus offbyonae', 'Off-by-one', 'core-toolkit'],
    ['Racea conditionis', 'Race condition', 'aut-flaky'],
    ['Sleepus hardcodus', 'Flaky wait', 'aut-ui'],
    ['Injectia promptoides', 'Prompt injection', 'llm-redteam'],
    ['Confabula politicae', 'Invented policy', 'llm-evals'],
    ['Duplicata chargeii', 'Double charge', 'core-risk'],
    ['Zona temporis', 'Timezone drift', 'core-explore'],
    ['Altus absentis', 'Missing alt text', 'nfr-a11y'],
    ['Retria tempestas', 'Retry storm', 'ops-chaos'],
    ['Cachea stalis', 'Stale cache', 'ops-observe'],
    ['Unitas confusa', 'Unit mix-up', 'reg-safety'],
    ['Sanatio silentis', 'Healed-over bug', 'aia-heal']];
  PX.beetle = function (size, cls) {
    var s = size || 40;
    return '<svg class="px-beetle ' + (cls || '') + '" width="' + s + '" height="' + s + '" viewBox="0 0 40 40" aria-hidden="true">' +
      '<g class="lg" fill="none" stroke-width="1.6" stroke-linecap="round">' +
      '<path d="M12 17 6 14M12 22H5M12 27l-6 4M28 17l6-3M28 22h7M28 27l6 4"/><path d="M17 8 13 3M23 8l4-5"/></g>' +
      '<circle class="hd" cx="20" cy="10" r="4.2"/>' +
      '<path class="bd" d="M20 13c-6 0-9 5-9 11 0 7 4 12 9 12s9-5 9-12c0-6-3-11-9-11z"/>' +
      '<path class="sp" d="M20 14v21" fill="none" stroke-width="1.2"/>' +
      '<path class="ck" d="M14.5 24.5l3.6 3.6 7.4-7.6" fill="none" stroke-width="2.4" stroke-linecap="round" stroke-linejoin="round"/></svg>';
  };
  PX.bugboard = function (el) {
    if (!el) return function () {};
    var cards = SPECIMENS.map(function (sp, i) {
      return '<a class="bbd-spec" href="#module/' + sp[2] + '" style="--i:' + i + '" aria-label="' + esc(sp[1]) + ': learn to catch it">' +
        '<span class="pin" aria-hidden="true"></span>' + PX.beetle(44) +
        '<span class="lat">' + esc(sp[0]) + '</span><span class="com">' + esc(sp[1]) + '</span></a>';
    }).join('');
    el.innerHTML =
      '<div class="bbd">' +
      '<div class="bbd-run" aria-live="polite"><span class="bbd-state">Test run 4.18.2</span>' +
      '<span class="bbd-count"><b>0</b> of 12 caught</span><span class="bbd-bar" aria-hidden="true"><i></i></span></div>' +
      '<div class="bbd-tray">' + cards + '</div>' +
      '<p class="bbd-cap">Specimens from the QA Mastery collection. Tap one to learn how it is caught.</p></div>';
    var specs = el.querySelectorAll('.bbd-spec'), count = el.querySelector('.bbd-count b'),
      bar = el.querySelector('.bbd-bar i'), state = el.querySelector('.bbd-state'), root = el.querySelector('.bbd');
    var timers = [], n = 0;
    function catchOne(i) {
      specs[i].classList.add('caught');
      n += 1;
      count.textContent = String(n);
      bar.style.transform = 'scaleX(' + (n / specs.length) + ')';
      if (n === specs.length) { state.textContent = 'All green: ship it'; root.classList.add('done'); }
    }
    if (reduced()) {
      root.classList.add('calm');
      for (var i = 0; i < specs.length; i++) catchOne(i);
    } else {
      var order = [0, 5, 2, 9, 4, 11, 1, 7, 3, 10, 6, 8];
      order.forEach(function (idx, k) { timers.push(setTimeout(function () { catchOne(idx); }, 700 + k * 210)); });
    }
    return function () { timers.forEach(clearTimeout); };
  };

  /* ---------------------------------------------------------------- the certificate */
  PX.cert = function (c) {
    var arch = c.track === 'fellow';
    var issued = c.issued ? new Date(c.issued).toLocaleDateString('en-GB', { day: 'numeric', month: 'long', year: 'numeric' }) : '';
    var mods = c.modules || [];
    var grid = '';
    for (var y = 40; y < 707; y += 40) grid += '<line x1="0" y1="' + y + '" x2="1000" y2="' + y + '"/>';
    return '<div class="px-cert' + (arch ? ' arch' : '') + '" data-cert>' +
      '<svg class="grid" viewBox="0 0 1000 707" aria-hidden="true"><g>' + grid + '</g></svg>' +
      '<div class="frame"></div>' +
      (c.demo ? '<div class="sample">SAMPLE RECORD</div>' : '') +
      '<div class="inner">' +
      '<div class="top"><div class="mark">' + PX.seal(64) + '</div><div><div class="inst">QA MASTERY</div><div class="sub">' +
      (arch ? 'ARCHITECT CREDENTIAL' : 'PROGRAM CERTIFICATE') + ' · TEST RECORD</div></div>' +
      '<div class="docno">DOC. ' + esc(c.code) + '</div></div>' +
      '<div class="certify">This certifies that</div>' +
      '<div class="holder">' + esc(c.holder) + '</div>' +
      '<div class="has">' + (arch ? 'holds the Quality Foundations certificate and four specialist certificates, and is recognised as' :
        'completed every module, drill and challenge of the program and passed its final examination for the') + '</div>' +
      '<div class="cred">' + esc(c.credential) + '</div>' +
      (mods.length ? '<div class="mods">' + mods.map(function (m, i) { return '<span><b>' + String(i + 1).padStart(2, '0') + '</b> ' + esc(m) + '</span>'; }).join('') + '</div>' : '') +
      '<div class="bottom"><div class="cell"><span>ISSUED</span><b>' + esc(issued) + '</b></div>' +
      '<div class="cell"><span>CREDENTIAL ID</span><b>' + esc(c.code) + '</b></div>' +
      '<div class="cell"><span>VERIFY</span><b>QA Mastery register, #verify</b></div>' +
      '<div class="stampbox">' + PX.seal(110) + '</div></div>' +
      '</div>' + (c.status === 'revoked' ? '<div class="stamp">REVOKED</div>' : '') + '</div>';
  };
  PX.fitCert = function (wrap) {
    function fit() {
      var cert = wrap.querySelector('[data-cert]');
      if (!cert) return;
      var w = wrap.clientWidth || 1000, s = Math.min(1, w / 1000);
      cert.style.transform = 'scale(' + s + ')';
      wrap.style.height = Math.ceil(707 * s) + 'px';
    }
    fit();
    var ro = window.ResizeObserver ? new ResizeObserver(fit) : null;
    if (ro) ro.observe(wrap);
    window.addEventListener('resize', fit);
    setTimeout(fit, 60);
    return function () { window.removeEventListener('resize', fit); if (ro) ro.disconnect(); };
  };
  /* ---------------------------------------------------------------- the readiness radar (#check) */
  // PX.radar(rows, opts) -> SVG string. rows = [{code, title, score, of}] (one spoke each, clockwise from the top).
  // Full spokes are green; any spoke short of full is a weak area and is drawn in bug red. Themes itself (CSS vars).
  PX.radar = function (rows, opts) {
    rows = rows || []; opts = opts || {};
    var n = rows.length || 1, W = 340, H = 290, cx = W / 2, cy = H / 2 + 2, R = 96;
    var pt = function (i, f) {
      var a = -Math.PI / 2 + i * 2 * Math.PI / n;
      return [cx + Math.cos(a) * R * f, cy + Math.sin(a) * R * f];
    };
    var ring = function (f) {
      var p = [];
      for (var i = 0; i < n; i++) p.push(pt(i, f).map(function (v) { return v.toFixed(1); }).join(','));
      return '<polygon points="' + p.join(' ') + '" fill="none" stroke="var(--c-line)" stroke-width="1"/>';
    };
    var s = '<svg class="px-radar-svg" viewBox="0 0 ' + W + ' ' + H + '" width="100%" role="img" aria-label="' +
      esc(opts.label || ('Readiness by program: ' + rows.map(function (r) { return r.title + ' ' + r.score + ' of ' + r.of; }).join(', '))) + '">';
    s += ring(1) + ring(0.5);
    for (var i = 0; i < n; i++) {
      var e = pt(i, 1);
      s += '<line x1="' + cx + '" y1="' + cy + '" x2="' + e[0].toFixed(1) + '" y2="' + e[1].toFixed(1) + '" stroke="var(--c-line)" stroke-width="1"/>';
    }
    var poly = [];
    rows.forEach(function (r, i) { poly.push(pt(i, Math.max(0.06, (r.score || 0) / (r.of || 1))).map(function (v) { return v.toFixed(1); }).join(',')); });
    var anim = reduced() ? '' : ' class="px-radar-shape"';
    s += '<polygon' + anim + ' points="' + poly.join(' ') + '" fill="color-mix(in srgb, var(--c-brand) 16%, transparent)" stroke="var(--c-brand)" stroke-width="2" stroke-linejoin="round"/>';
    rows.forEach(function (r, i) {
      var weak = (r.score || 0) < (r.of || 1), p = pt(i, Math.max(0.06, (r.score || 0) / (r.of || 1))), l = pt(i, 1.18);
      s += '<circle cx="' + p[0].toFixed(1) + '" cy="' + p[1].toFixed(1) + '" r="' + (weak ? 5.5 : 4.5) + '" fill="' + (weak ? 'var(--c-accent)' : 'var(--c-brand)') + '" stroke="var(--c-surface)" stroke-width="2"/>';
      var anchor = Math.abs(l[0] - cx) < 8 ? 'middle' : (l[0] > cx ? 'start' : 'end');
      s += '<text x="' + l[0].toFixed(1) + '" y="' + (l[1] + 4).toFixed(1) + '" text-anchor="' + anchor + '" font-family="JetBrains Mono, ui-monospace, monospace" font-size="12" font-weight="700" fill="' +
        (weak ? 'var(--c-accent-text)' : 'var(--c-muted)') + '">' + esc(r.code) + ' ' + (r.score || 0) + '/' + (r.of || 1) + '</text>';
    });
    return s + '</svg>';
  };
  /* ---------------------------------------------------------------- the Watch section: YouTube loads only after a press */
  if (!window.__ytFilm) {
    window.__ytFilm = true;
    document.addEventListener('click', function (e) {
      var b = e.target && e.target.closest ? e.target.closest('[data-yt-film]') : null;
      if (!b) return;
      var f = document.createElement('iframe');
      f.src = 'https://www.youtube-nocookie.com/embed/' + b.getAttribute('data-yt-film') + '?autoplay=1&rel=0&playsinline=1';
      f.title = b.getAttribute('data-yt-title') || 'Video';
      f.allow = 'autoplay; encrypted-media; picture-in-picture; fullscreen';
      f.allowFullscreen = true;
      f.referrerPolicy = 'strict-origin-when-cross-origin';
      b.parentNode.replaceChild(f, b);
    });
  }
})();
