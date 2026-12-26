/* qx-bench.js: draws a Bug Hunt practice app (client_code/bench.py decides everything; this only paints its screen and passes
   clicks back). Used by Components/Bench and, as a small still picture, by Items/HuntApp.
   QX.device(el, onAct, onPoint) -> { draw(viewJson), point(on), mark(fieldId), stop() }
     onAct(actionJson)     a button, a box or a choice was used
     onPoint(fieldId)      the learner pointed at something on the screen (only while point(true))
   QX.still(el, viewJson)  the same screen as a picture: nothing can be pressed */
(function () {
  'use strict';
  var QX = window.QX = window.QX || {}, uid = 0;
  function esc(s) {
    return String(s == null ? '' : s).replace(/[&<>"']/g, function (c) { return { '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]; });
  }
  var ART = {
    mint: '<path d="M6 9h13v6a5 5 0 0 1-5 5h-3a5 5 0 0 1-5-5z"/><path d="M19 11h1.5a2.5 2.5 0 0 1 0 5H19"/><path d="M12.5 7c0-3 2-4 4-4 0 3-1.500 4-4 4z"/>',
    earl: '<path d="M7 7h10v13H7z"/><path d="M9 7V4h6v3"/><path d="M9.500 12h5M9.500 15h5"/>',
    pot: '<path d="M6 11c0-2 3-3 6-3s6 1 6 3v5c0 2-2 4-6 4s-6-2-6-4z"/><path d="M18 12c3 0 3-3 4-3"/><path d="M6 12c-3 0-3 5 0 5"/><path d="M10.500 6h3"/>',
    sampler: '<rect x="4" y="6" width="16" height="13" rx="1.500"/><path d="M4 12.500h16M9.300 6v13M14.700 6v13"/>',
    slot: '<circle cx="12" cy="12" r="8"/><path d="M12 7.500V12l3 2"/>', mine: '<rect x="4" y="6" width="16" height="14" rx="1.500"/><path d="M4 10.500h16M8.500 4v4M15.500 4v4"/>',
    in: '<path d="M12 4v12M7 11l5 5 5-5M5 20h14"/>', out: '<path d="M12 16V4M7 9l5-5 5 5M5 20h14"/>'
  };
  function art(n) { return ART[n] ? '<svg class="qx-art" viewBox="0 0 24 24" aria-hidden="true">' + ART[n] + '</svg>' : ''; }
  function field(f, cls) {
    return '<span class="qx-f ' + (cls || '') + (f.strong ? ' qx-strong' : '') + '" data-f="' + esc(f.f) + '" data-l="' + esc(f.label) + '">' + esc(f.text) + '</span>';
  }
  function btn(b, still) {
    return '<button type="button" class="qx-b' + (b.main ? ' qx-main' : '') + (b.label.length === 1 ? ' qx-sq' : '') + '" data-a="' + esc(JSON.stringify(b.a)) + '" data-key="' + esc(b.a.join('|')) + '"' +
      (b.on ? '' : ' disabled') + (still ? ' tabindex="-1"' : '') + (b.say && b.say.indexOf('Ask:') ? ' aria-label="' + esc(b.say.replace(/^Press /, '')) + '"' : '') + '>' + esc(b.label) + '</button>';
  }
  function html(v, still) {
    var u = 'qx' + (++uid);
    return '<div class="qx-top"><b>' + esc(v.title) + '</b><span>' + esc(v.sub) + '</span></div><div class="qx-screen">' + v.blocks.map(function (b, bi) {
      var h = b.title ? '<div class="qx-h"><h3>' + esc(b.title) + '</h3>' + (b.head ? field(b.head, 'qx-badge') : '') + '</div>' : '';
      var btns = (b.btns || []).length ? '<div class="qx-btns' + (b.ask ? ' qx-ask' : '') + '">' + b.btns.map(function (x) { return btn(x, still); }).join('') + '</div>' : '';
      if (b.t === 'rows') {
        return '<section class="qx-block qx-rows">' + h + (b.rows.length ? '<ul>' + b.rows.map(function (r) {
          return '<li>' + art(r.icon) + '<div class="qx-n"><b>' + esc(r.name) + '</b>' + (r.sub ? '<small>' + esc(r.sub) + '</small>' : '') + '</div><div class="qx-fs">' +
            r.fields.map(function (f) { return field(f); }).join('') + '</div>' + (r.btns.length ? '<div class="qx-rb">' + r.btns.map(function (x) { return btn(x, still); }).join('') + '</div>' : '') + '</li>';
        }).join('') + '</ul>' : '<p class="qx-empty">' + esc(b.empty) + '</p>') + '</section>';
      }
      if (b.t === 'form') {
        return '<section class="qx-block qx-form">' + h + ((b.inputs || []).length ? '<div class="qx-ins">' + b.inputs.map(function (x) {
          var id = u + '-' + bi + '-' + x.k, t = still ? ' tabindex="-1"' : '';
          return '<div class="qx-in"><label for="' + id + '">' + esc(x.label) + '</label>' + (x.options
            ? '<select id="' + id + '" data-k="' + esc(x.k) + '" data-key="in-' + esc(x.k) + '"' + t + '>' + x.options.map(function (o) {
              return '<option value="' + esc(o[0]) + '"' + (o[0] === x.value ? ' selected' : '') + '>' + esc(o[1]) + '</option>';
            }).join('') + '</select>'
            : '<input type="text" id="' + id + '" autocomplete="off" autocapitalize="off" spellcheck="false" maxlength="40" data-k="' + esc(x.k) + '" data-key="in-' + esc(x.k) + '" data-was="' + esc(x.value) + '" value="' + esc(x.value) + '" placeholder="' + esc(x.hint) + '"' + t + '>') + '</div>';
        }).join('') + '</div>' : '') + btns + '</section>';
      }
      if (b.t === 'sum') {
        return '<section class="qx-block qx-sum">' + h + '<dl>' + b.fields.map(function (f) {
          return '<div class="' + (f.strong ? 'qx-tot' : '') + '"><dt>' + esc(f.label) + '</dt><dd>' + field(f) + '</dd></div>';
        }).join('') + '</dl>' + btns + '</section>';
      }
      if (b.t === 'chat') {
        var last = b.msgs.length - 1;
        return '<section class="qx-block qx-chat"><h3 class="sr-only">Conversation</h3>' + (b.msgs.length ? b.msgs.map(function (m, i) {
          return '<p class="qx-q">' + esc(m[0]) + '</p><div class="qx-ans">' + (i === last ? field(b.field) : '<span>' + esc(m[1]) + '</span>') +
            '<small>Source: ' + (i === last ? field(b.cite) : esc(m[2])) + '</small>' + '</div>';
        }).join('') : '<p class="qx-empty">Ask something to start.</p>') + '</section>';
      }
      return '<div class="qx-note' + (b.quiet ? ' qx-quiet' : '') + '" role="status">' + field(b.field) + '</div>';
    }).join('') + '</div>';
  }
  QX.still = function (el, json) {
    var v = JSON.parse(json);
    el.className = 'qx-device qx-still qx-' + v.skin; el.setAttribute('aria-hidden', 'true'); el.setAttribute('inert', '');
    el.innerHTML = html(v, true);
  };
  QX.device = function (el, onAct, onPoint) {
    var pointing = false, marked = '', down = false, timer = 0, cur = null;
    function boxes() { return Array.prototype.filter.call(el.querySelectorAll('input[data-k]'), function (i) { return i.value !== i.getAttribute('data-was'); }); }
    function flush() {               // typed text counts as a step when the learner moves on, presses Enter or presses a button
      clearTimeout(timer);
      boxes().forEach(function (i) { i.setAttribute('data-was', i.value); onAct(JSON.stringify(['set', i.getAttribute('data-k'), i.value])); });
    }
    function later() { clearTimeout(timer); timer = setTimeout(function () { if (down) later(); else flush(); }, 250); }
    function click(e) {
      var f = e.target.closest('[data-f]');
      if (pointing) {
        e.preventDefault(); e.stopPropagation();
        if (f) onPoint(f.getAttribute('data-f'));
        return;
      }
      var b = e.target.closest('button[data-a]');
      if (!b || b.disabled) return;
      var a = b.getAttribute('data-a'), key = b.getAttribute('data-key');
      flush(); onAct(a);
      var again = el.querySelector('[data-key="' + CSS.escape(key) + '"]');
      if (again && !again.disabled) again.focus({ preventScroll: true });
    }
    function change(e) {
      if (e.target.matches('select[data-k]')) { flush(); onAct(JSON.stringify(['set', e.target.getAttribute('data-k'), e.target.value])); }
    }
    function key(e) {
      if (e.key === 'Enter' && e.target.matches('input[data-k]')) { e.preventDefault(); flush(); }
      if (pointing && (e.key === 'Enter' || e.key === ' ') && e.target.matches('[data-f]')) { e.preventDefault(); onPoint(e.target.getAttribute('data-f')); }
    }
    function out(e) { if (e.target.matches('input[data-k]')) later(); }
    function pd() { down = true; } function pu() { down = false; }
    el.addEventListener('click', click, true); el.addEventListener('change', change); el.addEventListener('keydown', key); el.addEventListener('focusout', out);
    el.addEventListener('pointerdown', pd); window.addEventListener('pointerup', pu); window.addEventListener('pointercancel', pu);
    function dress() {
      el.classList.toggle('qx-pointing', pointing);
      Array.prototype.forEach.call(el.querySelectorAll('[data-f]'), function (f) {
        if (pointing) { f.tabIndex = 0; f.setAttribute('role', 'button'); f.setAttribute('aria-label', f.getAttribute('data-l') + ': ' + f.textContent); }
        else { f.removeAttribute('tabindex'); f.removeAttribute('role'); f.removeAttribute('aria-label'); }
        f.classList.toggle('qx-hit', f.getAttribute('data-f') === marked);
      });
      Array.prototype.forEach.call(el.querySelectorAll('button[data-a],input,select'), function (c) { if (pointing) c.setAttribute('tabindex', '-1'); else c.removeAttribute('tabindex'); });
    }
    return {
      draw: function (json) {
        var v = JSON.parse(json), a = document.activeElement, k = a && el.contains(a) && a.getAttribute('data-key'), old = {};
        Array.prototype.forEach.call(el.querySelectorAll('[data-f]'), function (f) { old[f.getAttribute('data-f')] = f.textContent; });
        el.className = 'qx-device qx-' + v.skin; el.innerHTML = html(v, false);
        if (cur) Array.prototype.forEach.call(el.querySelectorAll('[data-f]'), function (f) { if (old[f.getAttribute('data-f')] !== f.textContent) f.classList.add('qx-new'); });
        cur = v; dress();
        if (k) { var n = el.querySelector('[data-key="' + CSS.escape(k) + '"]'); if (n && !n.disabled) n.focus({ preventScroll: true }); }
      },
      point: function (on) { flush(); pointing = !!on; dress(); if (on) { var f = el.querySelector('[data-f]'); if (f) f.focus({ preventScroll: true }); } },
      mark: function (f) { marked = f || ''; dress(); },
      flush: flush,
      stop: function () { clearTimeout(timer); window.removeEventListener('pointerup', pu); window.removeEventListener('pointercancel', pu); el.innerHTML = ''; }
    };
  };
})();
