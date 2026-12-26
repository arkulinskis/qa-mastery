/* qx-nd.js: the Sieve. Test layers as nets hung over the floor of production; every beetle is one bug. The numbers decide
   everything: how fine a net is, how many beetles lie on it (green, caught) and how many reach the floor (red, escaped).
   QX.sieve(el, dataJson) -> { set(dataJson), stop() }
     data = { layers: [{ name, fine: 0..1, stop: n, tone: 'good' | 'warn' }], floor: n, floorName }   (top layer first)
   QX.suite(unit, api, e2e) -> the same data, worked out by PX.labTest.pyramidModel (the Suite shape lab), plus the model's numbers.
   Needs ND.stage (nd-stage.js). The flat SVG picture stays when there is no WebGL. */
(function () {
  'use strict';
  var QX = window.QX = window.QX || {};
  var GOOD = '#22a352', BAD = '#e23b3b', WARN = '#f0a020';

  /* 40 bugs, split over the nets. A bug is caught by the first net that sees it; the shares come from the lab's formula. */
  QX.suite = function (u, a, e) {
    var L = window.PX.labTest, m = L.pyramidModel(u, a, e), B = L.PYR.bugs;
    var cu = 1 - Math.exp(-u / 450), ca = 1 - Math.exp(-a / 150), ce = 1 - Math.exp(-e / 40);
    var unit = B.logic * 0.95 * cu;
    var api = (B.logic - unit) * 0.5 * ca + B.integration * 0.9 * ca;
    var e2e = (B.logic - unit) * (1 - 0.5 * ca) * 0.3 * ce + B.integration * (1 - 0.9 * ca) * 0.6 * ce + B.journey * 0.95 * ce;
    var raw = [unit, api, e2e, 40 - unit - api - e2e], n = raw.map(Math.floor), left = 40 - n.reduce(function (x, y) { return x + y; }, 0);
    raw.map(function (v, i) { return [v - n[i], i]; }).sort(function (x, y) { return y[0] - x[0]; }).slice(0, left).forEach(function (p) { n[p[1]] += 1; });
    return { layers: [{ name: 'Unit', fine: cu, stop: n[0], tone: 'good' }, { name: 'API', fine: ca, stop: n[1], tone: 'good' }, { name: 'End to end', fine: ce, stop: n[2], tone: 'good' }],
             floor: n[3], floorName: 'Reach your users', caught: 40 - n[3], minutes: m.minutes, flaky: m.flakyPerDay, upkeep: m.upkeep, ok: L.pyramidOk(m) };
  };

  function spot(i, n, r) {            // sunflower spacing: evenly over a round net
    var k = Math.max(n, 7), d = r * Math.sqrt((i + 0.6) / k), t = i * 2.39996 + 0.7;
    return [Math.cos(t) * d, Math.sin(t) * d];
  }

  function still(d) {
    var W = 460, H = 420, rows = d.layers.length + 1, out = '';
    function bugs(n, cx, cy, col) {
      var s = '';
      for (var i = 0; i < n; i++) { var p = spot(i, n, 118); s += '<ellipse cx="' + (cx + p[0]).toFixed(1) + '" cy="' + (cy + p[1] * 0.3).toFixed(1) + '" rx="6.5" ry="4.600" fill="' + col + '"/>'; }
      return s;
    }
    for (var i = 0; i < rows; i++) {
      var y = 60 + i * (H - 110) / (rows - 1), l = d.layers[i];
      if (l) {
        out += '<ellipse cx="230" cy="' + (y + 8) + '" rx="140" ry="42" fill="#0f172a" opacity=".25"/><ellipse cx="230" cy="' + y + '" rx="140" ry="42" fill="none" stroke="#fff" stroke-width="9"/>';
        var w = Math.round(3 + l.fine * 9);
        for (var j = 1; j < w; j++) { var x = -132 + 264 * j / w, q = Math.sqrt(1 - Math.pow(x / 136, 2)) * 39; out += '<path d="M' + (230 + x) + ' ' + (y - q) + 'V' + (y + q) + '" stroke="#bfdbfe" stroke-width="1.500"/>'; }
        out += bugs(l.stop, 230, y - 3, l.tone === 'warn' ? WARN : GOOD);
      } else out += '<ellipse cx="230" cy="' + y + '" rx="160" ry="46" fill="#0f172a" opacity=".55"/>' + bugs(d.floor, 230, y, BAD);
    }
    return '<svg viewBox="0 0 ' + W + ' ' + H + '" width="100%" height="100%" aria-hidden="true">' + out + '</svg>';
  }

  function merge(T, parts) {
    var pos = [], nor = [];
    parts.forEach(function (g) {
      g = g.index ? g.toNonIndexed() : g;
      var p = g.attributes.position.array, n = g.attributes.normal.array;
      for (var i = 0; i < p.length; i++) { pos.push(p[i]); nor.push(n[i]); }
    });
    var o = new T.BufferGeometry();
    o.setAttribute('position', new T.Float32BufferAttribute(pos, 3)); o.setAttribute('normal', new T.Float32BufferAttribute(nor, 3));
    return o;
  }

  QX.sieve = function (el, json) {
    var data = typeof json === 'string' ? JSON.parse(json) : json, scene = null;
    var pic = document.createElement('div'); pic.className = 'nd-still'; el.appendChild(pic);
    var tags = document.createElement('div'); tags.className = 'qx-tags'; tags.setAttribute('aria-hidden', 'true'); el.appendChild(tags);
    function label() {
      tags.innerHTML = '';
      data.layers.concat([{ name: data.floorName, stop: data.floor, floor: true }]).forEach(function (l) {
        var t = document.createElement('span'), b = document.createElement('b');
        t.className = 'qx-tag' + (l.floor ? ' qx-tag-bad' : l.tone === 'warn' ? ' qx-tag-warn' : ''); b.textContent = l.stop; t.appendChild(b); t.appendChild(document.createTextNode(l.name));
        tags.appendChild(t);
      });
    }
    function flat() { pic.innerHTML = still(data); label(); }
    flat();
    var rowsN = data.layers.length;
    function levelY(i) { return 2.55 - i * 1.72; }
    var h = window.ND ? window.ND.stage(el, { fov: 30, camera: [0, 6.3, 13.4], look: [0, -0.25, 0], build: function (ctx) {
      var T = ctx.THREE, S = ctx.scene, R = 2.25, floorY = levelY(rowsN);
      S.add(new T.HemisphereLight(0xffffff, 0x3b5fc4, 1.5));
      var key = new T.DirectionalLight(0xffffff, 2.2); key.position.set(-4, 9, 6); S.add(key);
      var rim = new T.DirectionalLight(0x8fe9ff, 0.9); rim.position.set(6, 3, -6); S.add(rim);
      function mat(c, o) { return new T.MeshStandardMaterial(Object.assign({ color: c, roughness: 0.55, metalness: 0.02 }, o || {})); }
      var root = new T.Group(); S.add(root);
      // the frames: a bent hoop with a soft rounded lip, three posts, the floor
      var prof = [[2.28, -0.16], [2.42, -0.16], [2.47, -0.11], [2.47, 0.13], [2.42, 0.18], [2.33, 0.18], [2.28, 0.13], [2.28, -0.16]].map(function (p) { return new T.Vector2(p[0], p[1]); });
      var hoop = new T.LatheGeometry(prof, 72), stripe = new T.CylinderGeometry(2.478, 2.478, 0.07, 72, 1, true), white = mat('#ffffff', { side: T.DoubleSide }), cy = mat('#06b6d4', { side: T.DoubleSide });
      var nets = [], blobTex = (function () {
        var c = document.createElement('canvas'); c.width = c.height = 128; var g = c.getContext('2d'), q = g.createRadialGradient(64, 64, 6, 64, 64, 64);
        q.addColorStop(0, 'rgba(8,15,35,.55)'); q.addColorStop(0.7, 'rgba(8,15,35,.28)'); q.addColorStop(1, 'rgba(8,15,35,0)'); g.fillStyle = q; g.fillRect(0, 0, 128, 128); return new T.CanvasTexture(c);
      })();
      var wire = new T.CylinderGeometry(0.02, 0.02, 1, 6), WM = 64, dummy = new T.Object3D();
      for (var i = 0; i < rowsN; i++) {
        var g = new T.Group(); g.position.y = levelY(i);
        g.add(new T.Mesh(hoop, white)); var st = new T.Mesh(stripe, cy); g.add(st);
        var w = new T.InstancedMesh(wire, mat('#dbeafe', { roughness: 0.35 }), WM); w.frustumCulled = false; g.add(w); root.add(g); nets.push(w);
      }
      var post = mat('#0f172a');
      [0.5, 2.62, 4.72].forEach(function (t) {
        var len = levelY(0) - floorY + 0.3, p = new T.Mesh(new T.CylinderGeometry(0.055, 0.055, len, 14), post);
        p.position.set(Math.cos(t) * 2.53, floorY + len / 2, Math.sin(t) * 2.53); root.add(p);
        var k = new T.Mesh(new T.SphereGeometry(0.12, 18, 14), cy); k.position.set(Math.cos(t) * 2.53, floorY + len, Math.sin(t) * 2.53); root.add(k);
      });
      var disc = new T.Mesh(new T.CylinderGeometry(2.95, 3.02, 0.16, 80), mat('#0f172a', { roughness: 0.75 })); disc.position.y = floorY - 0.18; root.add(disc);
      var band = new T.Mesh(new T.TorusGeometry(2.95, 0.035, 10, 90), mat('#e23b3b')); band.rotation.x = Math.PI / 2; band.position.y = floorY - 0.1; root.add(band);
      var blob = new T.Mesh(new T.PlaneGeometry(9.4, 9.4), new T.MeshBasicMaterial({ map: blobTex, transparent: true, depthWrite: false })); blob.rotation.x = -Math.PI / 2; blob.position.y = floorY - 0.28; root.add(blob);
      // one beetle: a coloured shell, dark parts, and a white tick that appears when it is caught
      var shell = new T.SphereGeometry(0.2, 20, 14); shell.scale(0.86, 0.62, 1.12); shell.translate(0, 0.13, 0);
      var bits = [], head = new T.SphereGeometry(0.095, 14, 10); head.translate(0, 0.1, 0.235); bits.push(head);
      [-1, 1].forEach(function (s) {
        [-0.13, 0, 0.13].forEach(function (z, i) {
          var leg = new T.CylinderGeometry(0.013, 0.011, 0.2, 5); leg.rotateZ(s * 1.13); leg.rotateY(-s * (i - 1) * 0.5); leg.translate(s * 0.215, 0.07, z * 1.15); bits.push(leg);
        });
        var an = new T.CylinderGeometry(0.009, 0.009, 0.15, 5); an.rotateX(1.05); an.rotateY(s * 0.45); an.translate(s * 0.06, 0.16, 0.34); bits.push(an);
      });
      var seam = new T.BoxGeometry(0.012, 0.01, 0.4); seam.translate(0, 0.252, -0.02);
      var t1 = new T.BoxGeometry(0.036, 0.016, 0.085); t1.rotateY(0.8); t1.translate(-0.052, 0.264, 0.02);
      var t2 = new T.BoxGeometry(0.036, 0.016, 0.17); t2.rotateY(-0.7); t2.translate(0.03, 0.264, -0.008);
      var N = 44, body = new T.InstancedMesh(shell, mat('#ffffff', { roughness: 0.38 }), N), dark = new T.InstancedMesh(merge(T, bits), mat('#0b1220'), N),
        line = new T.InstancedMesh(seam, mat('#0b1220'), N), tick = new T.InstancedMesh(merge(T, [t1, t2]), new T.MeshBasicMaterial({ color: '#ffffff' }), N);
      [body, dark, line, tick].forEach(function (m) { m.frustumCulled = false; root.add(m); });
      var bug = [], red = new T.Color(BAD), green = new T.Color(GOOD), warn = new T.Color(WARN), c = new T.Color(), drop = 0;
      for (var b = 0; b < N; b++) bug.push({ on: false, x: 0, z: 0, y: 0, to: 0, wait: 0, v: 0, turn: b * 1.7, end: red, lvl: 0, col: new T.Color(BAD) });
      function weave() {
        nets.forEach(function (w, i) {
          var fine = data.layers[i].fine, n = fine <= 0.01 ? 0 : Math.round(3 + fine * 23), k = 0;
          for (var a = 0; a < 2; a++) for (var j = 0; j < n; j++) {
            var p = -R + 2 * R * (j + 1) / (n + 1), len = 2 * Math.sqrt(R * R * 1.03 - p * p);
            dummy.position.set(a ? 0 : p, a ? 0.016 : 0, a ? p : 0); dummy.rotation.set(a ? 0 : Math.PI / 2, 0, a ? Math.PI / 2 : 0); dummy.scale.set(1, len, 1); dummy.updateMatrix(); w.setMatrixAt(k++, dummy.matrix);
          }
          w.count = k; w.instanceMatrix.needsUpdate = true;
        });
      }
      function deal(rest) {            // give every beetle its landing place; rest = no falling, just lie there
        var stops = []; data.layers.forEach(function (l, i) { for (var k = 0; k < l.stop; k++) stops.push([i, k, l.stop, l.tone]); });
        for (var f = 0; f < data.floor; f++) stops.push([rowsN, f, data.floor, 'bad']);
        stops.sort(function (p, q) { return ((p[0] * 7 + p[1] * 13) % 11) - ((q[0] * 7 + q[1] * 13) % 11); });
        bug.forEach(function (o, i) {
          var s = stops[i]; o.on = !!s; if (!s) return;
          var p = spot(s[1], s[2], s[0] === rowsN ? 2.45 : 2.0); o.x = p[0]; o.z = p[1]; o.lvl = s[0]; o.to = levelY(s[0]) + (s[0] === rowsN ? -0.1 : 0.03);
          o.end = s[3] === 'bad' ? red : s[3] === 'warn' ? warn : green; o.v = 0; o.wait = rest ? 0 : i * 0.045; o.y = rest ? o.to : 4.9; o.col.copy(rest ? o.end : red);
        });
      }
      function place(dt, t) {
        bug.forEach(function (o, i) {
          var s = 0;
          if (o.on) {
            if (o.wait > 0) o.wait -= dt;
            else if (o.y > o.to) { o.v += 15 * dt; o.y = Math.max(o.to, o.y - o.v * dt); }
            else o.col.lerp(o.end, Math.min(1, dt * 7));
            s = o.wait > 0 ? 0 : 1;
          }
          var here = o.on && o.y <= o.to;
          dummy.position.set(o.x, o.y, o.z); dummy.rotation.set(0, o.turn + (here && !ctx.still ? Math.sin(t * 0.7 + i) * 0.16 : 0), 0); dummy.scale.setScalar(Math.max(s * 1.12, 0.0001)); dummy.updateMatrix();
          body.setMatrixAt(i, dummy.matrix); dark.setMatrixAt(i, dummy.matrix); line.setMatrixAt(i, dummy.matrix); body.setColorAt(i, c.copy(o.col));
          if (!(here && o.end === green)) { dummy.scale.setScalar(0.0001); dummy.updateMatrix(); }
          tick.setMatrixAt(i, dummy.matrix);
        });
        [body, dark, line, tick].forEach(function (m) { m.instanceMatrix.needsUpdate = true; }); body.instanceColor.needsUpdate = true;
      }
      function tagsAt(w, hh) {
        var wide = w > 520, v = new T.Vector3();
        // a wide stage leaves room for the labels on the right; a narrow one puts the nets left of centre
        ctx.camera.position.set(0, 6.3, wide ? 13.4 : 13.4 * Math.max(1, 1.02 * hh / w)); ctx.camera.lookAt(0, -0.25, 0); root.position.x = wide ? -0.9 : -0.55; ctx.camera.updateMatrixWorld(); root.updateMatrixWorld();
        Array.prototype.forEach.call(tags.children, function (t, i) {
          v.set(root.position.x + (i === rowsN ? 2.95 : 2.5), levelY(i), 0.4).project(ctx.camera);
          t.style.left = Math.min(w - t.offsetWidth - 6, (v.x + 1) / 2 * w + (wide ? 16 : 2)) + 'px'; t.style.top = (1 - v.y) / 2 * hh + 'px';
        });
      }
      weave(); deal(ctx.still); place(0.016, 0);
      scene = { set: function () {
        weave(); deal(ctx.still); place(0.016, 0); tagsAt(el.clientWidth, el.clientHeight);
        if (ctx.still) h.redraw();
      } };
      return { frame: function (t, dt) { place(dt, t); root.rotation.y = ctx.still ? 0.3 : 0.3 + Math.sin(t * 0.22) * 0.1; }, resize: tagsAt };
    } }) : null;
    return {
      set: function (j) { data = typeof j === 'string' ? JSON.parse(j) : j; flat(); if (scene) scene.set(); },
      stop: function () { if (h) h.dispose(); scene = null; el.innerHTML = ''; }
    };
  };
})();
