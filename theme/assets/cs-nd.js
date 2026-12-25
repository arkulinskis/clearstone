/* cs-nd.js: the readiness arch. One stone per checklist in scope, laid in milestone order from the ground up (left, right,
   left, right ... the keystone last).
     signed off    dressed limestone with a blue seal, set flush
     in progress   grey stone pushed in only as far as its items are ticked, inside the outline of its full size
     not started   just the outline: a gap you can see
   A timber frame holds the arch up until every stone is signed off, as on a real building site.

   CSArch.mount(host, stones, opts) -> { sign(n), set(stones), count(), dispose() }
     stones  [{code, title, milestone, pct, signed, by, href, done, applicable}] in milestone order
     opts    { label: element that shows the stone under the pointer, onpick(stone), enter: true = lay the newest stones }
   The still picture (SVG, same layout) is drawn at once and stays when WebGL is missing; the page always has the same
   links as a normal list. Uses ND.stage (nd-stage.js). */
(function () {
  if (window.CSArch) return;
  var RI = 2.3, RO = 3.55, DEPTH = 1.5, GAP = 0.035, COURSE = 0.52;

  /* ---- layout: polygons in the arch's front plane, y up, ground at 0 */
  function layout(n) {
    var out = [], y0 = 0, rest = n;
    if (n % 2 === 0) {   // an even count starts with the threshold stone across the opening
      out.push({ kind: 'sill', p: [[-RO - 0.35, 0], [RO + 0.35, 0], [RO + 0.35, 0.42], [-RO - 0.35, 0.42]] });
      y0 = 0.42; rest--;
    }
    var side = (rest - 1) / 2, v = Math.max(0, Math.min(8, Math.round(side * 0.55))), courses = side - v;
    var spring = y0 + courses * COURSE, step = Math.PI / (2 * v + 1);
    function ring(i, up) {   // i-th voussoir counted from the right springing
      var a = i * step, b = (i + 1) * step, pts = [], k, t, cuts = 4;
      for (k = 0; k <= cuts; k++) { t = a + (b - a) * k / cuts; pts.push([(RO + (up || 0)) * Math.cos(t), spring + (RO + (up || 0)) * Math.sin(t)]); }
      for (k = cuts; k >= 0; k--) { t = a + (b - a) * k / cuts; pts.push([RI * Math.cos(t), spring + RI * Math.sin(t)]); }
      return pts;
    }
    for (var s = 0; s < side; s++) {
      [-1, 1].forEach(function (d) {
        if (s < courses) {
          var y = y0 + s * COURSE, a = d * RI, b = d * RO, l = Math.min(a, b), r = Math.max(a, b);
          out.push({ kind: 'pier', p: [[l, y], [r, y], [r, y + COURSE], [l, y + COURSE]] });
        } else {
          var i = s - courses;
          out.push({ kind: 'ring', p: ring(d > 0 ? i : 2 * v - i) });
        }
      });
    }
    out.push({ kind: 'key', p: ring(v, 0.26) });
    return { stones: out, spring: spring, top: spring + RO + 0.26 };
  }
  function mid(p) { var x = 0, y = 0; p.forEach(function (q) { x += q[0]; y += q[1]; }); return [x / p.length, y / p.length]; }
  function inset(p, g) {   // shrink towards the middle by about g, to leave the joints
    var c = mid(p);
    return p.map(function (q) { var dx = q[0] - c[0], dy = q[1] - c[1], l = Math.hypot(dx, dy) || 1; return [q[0] - dx / l * g * 1.3, q[1] - dy / l * g * 1.3]; });
  }
  function kind(s) { return s.signed ? 'signed' : s.pct > 0 ? 'part' : 'open'; }

  /* ---- the still picture */
  function still(stones) {
    var L = layout(stones.length), W = 9, H = L.top + 0.9, out = '';
    function path(p) { return 'M' + p.map(function (q) { return (q[0] + W / 2).toFixed(2) + ' ' + (H - 0.35 - q[1]).toFixed(2); }).join('L') + 'Z'; }
    L.stones.forEach(function (g, i) { out += '<path class="ar-' + kind(stones[i]) + '" d="' + path(inset(g.p, GAP)) + '"/>'; });
    return '<svg viewBox="0 0 ' + W + ' ' + H.toFixed(2) + '" aria-hidden="true" focusable="false"><path class="ar-ground" d="M0 ' + (H - 0.33).toFixed(2) + 'H' + W + '"/>' + out + '</svg>';
  }

  /* ---- painted textures (small, made once per mount) */
  function noise(T, base, amount, w, h, grain) {
    var c = document.createElement('canvas'); c.width = w; c.height = h;
    var x = c.getContext('2d'), i, seed = 7;
    function rnd() { seed = (seed * 16807) % 2147483647; return seed / 2147483647; }
    x.fillStyle = base; x.fillRect(0, 0, w, h);
    for (i = 0; i < amount; i++) {
      var v = rnd();
      x.fillStyle = v > 0.5 ? 'rgba(255,255,255,' + (0.05 + rnd() * 0.10) + ')' : 'rgba(40,36,30,' + (0.03 + rnd() * 0.09) + ')';
      if (grain) x.fillRect(rnd() * w, rnd() * h, 24 + rnd() * 90, 1); else { var r = 0.5 + rnd() * 1.8; x.fillRect(rnd() * w, rnd() * h, r, r); }
    }
    var t = new T.CanvasTexture(c); t.wrapS = t.wrapT = T.RepeatWrapping; t.colorSpace = T.SRGBColorSpace; return t;
  }
  function seal(T) {   // the approver's seal: a ring and a tick
    var c = document.createElement('canvas'); c.width = c.height = 128;
    var x = c.getContext('2d'); x.fillStyle = '#1d4ed8'; x.beginPath(); x.arc(64, 64, 62, 0, 7); x.fill();
    x.strokeStyle = '#fff'; x.lineWidth = 5; x.beginPath(); x.arc(64, 64, 49, 0, 7); x.stroke();
    x.lineWidth = 12; x.lineCap = x.lineJoin = 'round'; x.beginPath(); x.moveTo(41, 66); x.lineTo(57, 82); x.lineTo(88, 46); x.stroke();
    var t = new T.CanvasTexture(c); t.colorSpace = T.SRGBColorSpace; t.anisotropy = 4; return t;
  }

  function dark() {
    var t = document.documentElement.getAttribute('data-theme');
    return t === 'dark' || (t !== 'light' && matchMedia('(prefers-color-scheme: dark)').matches);
  }
  function ease(t) { t = Math.min(1, Math.max(0, t)); return 1 - Math.pow(1 - t, 3); }

  function mount(host, stones, opts) {
    opts = opts || {};
    stones = (stones || []).map(function (s) { return Object.assign({}, s); });
    if (!host || !stones.length) return null;
    var box = host.querySelector('.nd-still');
    if (!box) { box = document.createElement('div'); box.className = 'nd-still'; host.appendChild(box); }
    box.innerHTML = still(stones);
    var world = null, hover = -1;
    if (opts.idle && matchMedia('(pointer: coarse)').matches) opts.idle = opts.idle.replace('Point at', 'Tap');

    function say(i) {
      if (!opts.label) return;
      var s = stones[i];
      opts.label.textContent = s ? s.code + ' ' + s.title + ': ' + (s.signed ? 'signed off' + (s.by ? ' by ' + s.by : '') :
        s.pct > 0 ? s.pct + '% ticked, waiting for sign-off' : 'not started') : opts.idle || '';
    }
    say(-1);

    var stage = window.ND && ND.stage(host, { fov: 30, camera: [4.6, 4.6, 19], look: [0, 3.6, 0], build: function (ctx) {
      var T = ctx.THREE, scene = ctx.scene, L = layout(stones.length), root = new T.Group(), parts = [], mats = {}, i;
      ctx.renderer.shadowMap.enabled = !ctx.small; ctx.renderer.shadowMap.type = T.PCFSoftShadowMap;
      scene.add(root);
      var grit = noise(T, '#ffffff', 5200, 256, 256), wood = noise(T, '#ffffff', 900, 256, 256, true);
      grit.repeat.set(0.45, 0.45); wood.repeat.set(0.4, 0.8);
      mats.signed = [0, 1, 2].map(function () { return new T.MeshStandardMaterial({ map: grit, roughness: 0.88 }); });
      mats.part = new T.MeshStandardMaterial({ map: grit, roughness: 0.96 });
      mats.wood = new T.MeshStandardMaterial({ map: wood, roughness: 0.82 });
      mats.ground = new T.MeshStandardMaterial({ map: grit, roughness: 1 });
      mats.line = new T.LineBasicMaterial({ transparent: true });
      mats.void = new T.MeshBasicMaterial({ transparent: true, depthWrite: false, side: T.DoubleSide });
      mats.seal = new T.MeshStandardMaterial({ map: seal(T), roughness: 0.45, transparent: true });
      mats.lift = new T.LineBasicMaterial({});

      /* light: warm key from the upper left, cool fill, a rim from behind */
      var sky = new T.HemisphereLight(0xffffff, 0x8a8f99, 0.9), key = new T.DirectionalLight(0xfff1dc, 2.5),
        fill = new T.DirectionalLight(0xcfe0ff, 0.7), rim = new T.DirectionalLight(0xffffff, 0.9);
      key.position.set(-7, 12, 11); fill.position.set(9, 4, 8); rim.position.set(3, 9, -10);
      if (!ctx.small) {
        key.castShadow = true; key.shadow.mapSize.set(1024, 1024); key.shadow.bias = -0.0006; key.shadow.normalBias = 0.03; key.shadow.radius = 5;
        var sc = key.shadow.camera; sc.left = -8; sc.right = 8; sc.top = 10; sc.bottom = -6; sc.far = 40;
      }
      scene.add(sky, key, fill, rim);

      /* the site: a low paved slab and a soft contact shadow */
      var slabShape = new T.Shape(); var sw = RO + 1.25, sd = 1.75, rr = 0.35;
      slabShape.moveTo(-sw + rr, -sd); slabShape.lineTo(sw - rr, -sd); slabShape.quadraticCurveTo(sw, -sd, sw, -sd + rr);
      slabShape.lineTo(sw, sd - rr); slabShape.quadraticCurveTo(sw, sd, sw - rr, sd); slabShape.lineTo(-sw + rr, sd);
      slabShape.quadraticCurveTo(-sw, sd, -sw, sd - rr); slabShape.lineTo(-sw, -sd + rr); slabShape.quadraticCurveTo(-sw, -sd, -sw + rr, -sd);
      var slab = new T.Mesh(new T.ExtrudeGeometry(slabShape, { depth: 0.2, bevelEnabled: true, bevelSize: 0.05, bevelThickness: 0.05, bevelSegments: 2 }), mats.ground);
      slab.rotation.x = -Math.PI / 2; slab.position.y = -0.26; slab.receiveShadow = true; root.add(slab);
      var bc = document.createElement('canvas'); bc.width = bc.height = 128; var bx = bc.getContext('2d'), bg = bx.createRadialGradient(64, 64, 8, 64, 64, 64);
      bg.addColorStop(0, 'rgba(10,16,28,.55)'); bg.addColorStop(1, 'rgba(10,16,28,0)'); bx.fillStyle = bg; bx.fillRect(0, 0, 128, 128);
      var blob = new T.Mesh(new T.PlaneGeometry(sw * 2.45, sd * 3.2), new T.MeshBasicMaterial({ map: new T.CanvasTexture(bc), transparent: true, depthWrite: false }));
      blob.rotation.x = -Math.PI / 2; blob.position.y = -0.32; root.add(blob);

      /* the timber centering under the ring: two ribs, boards across, posts, a tie beam and wedges */
      var frame = new T.Group(), rIn = RI - 0.42, rOut = RI - 0.13, half = Math.PI;
      function rib(z) {
        var s = new T.Shape(); s.absarc(0, 0, rOut, 0, half, false); s.absarc(0, 0, rIn, half, 0, true);
        var m = new T.Mesh(new T.ExtrudeGeometry(s, { depth: 0.12, bevelEnabled: true, bevelSize: 0.02, bevelThickness: 0.02, bevelSegments: 1, curveSegments: 22 }), mats.wood);
        m.position.set(0, L.spring, z); m.castShadow = true; frame.add(m);
      }
      rib(0.46); rib(-0.58);
      var boards = new T.InstancedMesh(new T.BoxGeometry(0.3, 0.07, 1.36), mats.wood, 17), o = new T.Object3D();
      for (i = 0; i < 17; i++) { var a = half * (i + 0.5) / 17; o.position.set((RI - 0.09) * Math.cos(a), L.spring + (RI - 0.09) * Math.sin(a), 0); o.rotation.z = a - Math.PI / 2; o.updateMatrix(); boards.setMatrixAt(i, o.matrix); }
      boards.castShadow = true; frame.add(boards);
      function beam(w, h, d, x, y, z, rz) { var m = new T.Mesh(new T.BoxGeometry(w, h, d), mats.wood); m.position.set(x, y, z); m.rotation.z = rz || 0; m.castShadow = m.receiveShadow = true; frame.add(m); }
      var postH = Math.max(0.2, L.spring - 0.2);
      beam(2 * RI - 0.3, 0.2, 1.2, 0, L.spring - 0.1, 0);
      [-1, 1].forEach(function (d) { [0.45, -0.45].forEach(function (z) { beam(0.2, postH, 0.2, d * (RI - 0.42), postH / 2, z); }); beam(0.14, rIn, 0.12, d * rIn * 0.36, L.spring + rIn * 0.36, 0.5, -d * Math.PI / 4); });
      beam(0.16, rIn, 0.12, 0, L.spring + rIn / 2, 0.5);
      root.add(frame);

      /* the stones */
      function shapeOf(p) { var s = new T.Shape(); p.forEach(function (q, k) { if (k) s.lineTo(q[0], q[1]); else s.moveTo(q[0], q[1]); }); s.closePath(); return s; }
      function build(i) {
        var g = L.stones[i], s = stones[i], c = mid(g.p), loc = g.p.map(function (q) { return [q[0] - c[0], q[1] - c[1]]; });
        var part = parts[i] = parts[i] || { group: new T.Group(), born: 0 }, st = kind(s), G = part.group;
        while (G.children.length) { var ch = G.children[0]; G.remove(ch); if (ch.geometry) ch.geometry.dispose(); }
        G.position.set(c[0], c[1], 0); part.home = c; part.state = st;
        var sill = g.kind === 'sill', deep = DEPTH * (g.kind === 'key' ? 1.14 : sill ? 1.35 : 1);
        if (st !== 'signed') {   // the outline of the finished stone
          var full = new T.ExtrudeGeometry(shapeOf(inset(loc, GAP)), { depth: deep, bevelEnabled: false });
          full.translate(0, 0, -deep / 2);
          G.add(new T.LineSegments(new T.EdgesGeometry(full, 20), mats.line));
          var pane = new T.Mesh(full, mats.void); pane.userData.i = i; G.add(pane);
        }
        if (st !== 'open') {
          var d = st === 'signed' ? deep : Math.max(0.16, deep * Math.min(1, s.pct / 100) * 0.94), b = 0.045;
          var geo = new T.ExtrudeGeometry(shapeOf(inset(loc, GAP + b)), { depth: d - 2 * b, bevelEnabled: true, bevelSize: b, bevelThickness: b, bevelSegments: 2, curveSegments: 4 });
          geo.translate(0, 0, -deep / 2 + b);
          var m = new T.Mesh(geo, st === 'signed' ? mats.signed[(i * 7) % 3] : mats.part);
          m.castShadow = m.receiveShadow = true; m.userData.i = i; G.add(m);
          if (st === 'signed') {
            var r = 0.135, face = new T.Mesh(new T.CircleGeometry(r, 28), mats.seal); face.position.set(0, 0, deep / 2 + 0.006); G.add(face);
          }
        }
      }
      for (i = 0; i < stones.length; i++) { build(i); root.add(parts[i].group); }

      function paint() {
        var d = dark();
        ['#efe7d8', '#e6ddcb', '#f3ecdf'].forEach(function (c, k) { mats.signed[k].color.set(d ? ['#d9d1c1', '#cec5b3', '#e0d8c9'][k] : c); });
        mats.part.color.set(d ? '#8492ab' : '#b3bfd0'); mats.wood.color.set(d ? '#a9783f' : '#c08f55'); mats.ground.color.set(d ? '#39445a' : '#cfd6e0');
        mats.line.color.set(d ? '#8fb0ea' : '#5d7396'); mats.line.opacity = d ? 0.75 : 0.8;
        mats.void.color.set(d ? '#6ea1ff' : '#2563eb'); mats.void.opacity = d ? 0.07 : 0.05;
        sky.intensity = d ? 0.65 : 1.05; key.intensity = d ? 2.1 : 2.4; blob.material.opacity = d ? 0.9 : 0.55;
      }
      paint();
      var watch = new MutationObserver(function () { paint(); if (stage) stage.redraw(); });
      watch.observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });

      var t0 = 0, enter = opts.enter && !ctx.still, frameUp = 0, tilt = 0, want = 0;
      function whole() { return stones.every(function (s) { return s.signed; }); }
      frame.visible = !whole(); frameUp = frame.visible ? 1 : 0;

      /* pointer: the stone under it comes forward and is named */
      var ray = new T.Raycaster(), last = 0;
      function at(e) {
        var b = host.getBoundingClientRect();
        ray.setFromCamera(new T.Vector2((e.clientX - b.left) / b.width * 2 - 1, -(e.clientY - b.top) / b.height * 2 + 1), ctx.camera);
        var hits = ray.intersectObjects(parts.map(function (p) { return p.group; }), true).filter(function (h) { return h.object.userData.i != null; });
        return hits.length ? hits[0].object.userData.i : -1;
      }
      function move(e) {
        if (e.timeStamp - last < 40) return; last = e.timeStamp;
        var b = host.getBoundingClientRect(); want = ((e.clientX - b.left) / b.width - 0.5) * 0.34;
        var i = at(e); if (i !== hover) { hover = i; say(i); host.style.cursor = i >= 0 ? 'pointer' : ''; if (stage) stage.redraw(); }
      }
      function leave() { hover = -1; want = 0; say(-1); if (stage) stage.redraw(); }
      function click(e) {
        if (e.target.closest('a,button')) return;
        var i = at(e); if (i < 0) return;
        hover = i; say(i); if (opts.onpick) opts.onpick(stones[i]);
      }
      host.addEventListener('pointermove', move); host.addEventListener('pointerleave', leave); host.addEventListener('click', click);

      world = {
        rebuild: function (i, fresh) { build(i); if (fresh && !ctx.still) parts[i].drop = performance.now() / 1000; if (stage) stage.redraw(); }
      };
      return {
        frame: function (t, dt) {
          if (!t0) t0 = t;
          tilt += (want - tilt) * Math.min(1, dt * 4);
          root.rotation.y = ctx.still ? 0 : tilt + Math.sin((t - t0) * 0.35) * 0.05;
          var n = 0;
          parts.forEach(function (p, i) {
            var y = 0, z = hover === i ? 0.22 : 0;
            if (enter && p.state === 'signed') { var k = ease((t - t0 - 0.15 - n * 0.07) / 0.6); n++; y = (1 - k) * 3.2; p.group.visible = k > 0.001; }
            if (p.drop) { var q = ease((t - p.drop) / 0.7); y = Math.max(y, (1 - q) * 2.4); if (q >= 1) p.drop = 0; }
            p.lift = (p.lift || 0) + (z - (p.lift || 0)) * (ctx.still ? 1 : Math.min(1, dt * 12));
            p.group.position.set(p.home[0], p.home[1] + y, p.lift);
          });
          var goal = whole() ? 0 : 1; frameUp += (goal - frameUp) * (ctx.still ? 1 : Math.min(1, dt * 1.6));
          frame.position.y = -(1 - frameUp) * 0.6; frame.visible = frameUp > 0.03; frame.scale.setScalar(0.4 + 0.6 * frameUp);
        },
        resize: function (w, h) {   // fit the whole arch: by height on wide stages, by width on phones
          var cam = ctx.camera, tall = L.top + 1.0, wide = 2 * sw + 0.5, half = Math.tan(cam.fov * Math.PI / 360);
          var dist = Math.max(tall / 2 / half, wide / 2 / half / (w / h)) * 1.06 + 1.2, cy = L.top / 2 - 0.1, a = 0.27;
          cam.position.set(Math.sin(a) * dist, cy + dist * 0.10, Math.cos(a) * dist); cam.lookAt(0, cy, 0);
        },
        dispose: function () { watch.disconnect(); host.removeEventListener('pointermove', move); host.removeEventListener('pointerleave', leave); host.removeEventListener('click', click); }
      };
    } });

    return {
      set: function (next) { stones = next.map(function (s) { return Object.assign({}, s); }); return mount(host, stones, opts); },
      count: function () { return stones.filter(function (s) { return s.signed; }).length; },
      total: stones.length,
      /* sign off the next n stones (the landing page's example); returns the last one, or null when all are set */
      sign: function (n) {
        var hit = null;
        for (var i = 0; i < stones.length && n > 0; i++) if (!stones[i].signed) {
          stones[i].signed = true; stones[i].pct = 100; hit = stones[i]; n--; if (world) world.rebuild(i, true);
        }
        box.innerHTML = still(stones);
        return hit;
      },
      signCode: function (code) {   // set one named stone (right after a real sign-off)
        for (var i = 0; i < stones.length; i++) if (stones[i].code === code && !stones[i].signed) {
          stones[i].signed = true; stones[i].pct = 100; if (world) world.rebuild(i, true);
        }
        box.innerHTML = still(stones);
      },
      reset: function (fresh) { stones.forEach(function (s, i) { Object.assign(s, fresh[i]); if (world) world.rebuild(i, false); }); box.innerHTML = still(stones); },
      dispose: function () { if (stage) stage.dispose(); }
    };
  }
  window.CSArch = { mount: mount, layout: layout, still: still };
})();
