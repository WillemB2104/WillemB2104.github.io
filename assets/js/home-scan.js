/* ---------------------------------------------------------------------------
   Landing page: the scan hero and the trajectory illustration.

   Loaded only on the landing page (see _includes/footer/custom.html, which
   adds it when the page sets `hero_scan`).

   1. The hero shows my own T1 scan (assets/data/brain-axial.json, made from
      assets/data/brain.nii.gz by scripts/make_brain_slices.py). It builds up
      line by line, then travels slowly up and down through 25 axial slices
      while a crosshair tours the brain. Pointing at the scan takes over the
      crosshair and holds the slice; both resume 2.5 s after the pointer
      stops. A small sagittal locator marks where the slice sits.
   2. Strand one carries an illustration of a normative model: points travel
      along individual trajectories through a band of centile curves; one
      leaves the band and turns amber. It is an illustration, not data.

   Both stop for visitors whose system asks for reduced motion (they get a
   still frame), and every [data-anim-toggle] button pauses and resumes both.
   The page works without JavaScript: the canvases are then simply empty.
--------------------------------------------------------------------------- */
(function () {
  "use strict";

  var TEAL = [63, 208, 201], AMBER = [240, 168, 72];
  var reduce = window.matchMedia && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
  var paused = false;

  function rgba(c, a) { return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function decode(b64) {
    var s = atob(b64), a = new Uint8Array(s.length);
    for (var i = 0; i < s.length; i++) a[i] = s.charCodeAt(i);
    return a;
  }

  // ---- 1. Scan hero ---------------------------------------------------------
  function ScanHero(root) {
    this.root = root;
    this.canvas = root.querySelector(".hero-scan__canvas");
    this.loc = root.querySelector(".hero-scan__locator");
    this.chX = root.querySelector(".hero-scan__ch-x");
    this.chY = root.querySelector(".hero-scan__ch-y");
    this.vox = root.querySelector(".hero-scan__vox");
    this.c = 22; this.r = 42; this.idx = 0;
    this.userUntil = 0; this.sw = 0; this.tau = 0;
    var self = this;
    fetch(root.getAttribute("data-scan")).then(function (r) { return r.json(); }).then(function (j) {
      self.load(j);
    }).catch(function () { root.classList.add("hero-scan--nodata"); });
    this.canvas.addEventListener("pointermove", function (e) {
      var b = self.canvas.getBoundingClientRect();
      var c = Math.floor((e.clientX - b.left) / b.width * self.C);
      var r = Math.floor((e.clientY - b.top) / b.height * self.R);
      self.userUntil = performance.now() + 2500;
      self.moveTo(Math.max(0, Math.min(self.C - 1, c)), Math.max(0, Math.min(self.R - 1, r)));
    });
  }
  ScanHero.prototype.load = function (j) {
    this.C = j.cols; this.R = j.rows; this.n = j.n;
    this.stack = decode(j.data);
    this.idx = this.start = j.start;
    this.sag = { rows: j.sag.rows, cols: j.sag.cols, rowsAt: j.sag.slice_rows, px: decode(j.sag.data) };
    this.canvas.width = this.C; this.canvas.height = this.R;
    this.loc.width = this.sag.cols; this.loc.height = this.sag.rows;
    this.t0 = performance.now();
    this.moveTo(this.c, this.r);
    this.drawLoc();
    if (reduce) this.draw(this.R);
    this.ready = true;
  };
  ScanHero.prototype.draw = function (k) {
    var ctx = this.canvas.getContext("2d"); if (!ctx) return;
    var C = this.C, R = this.R, n = C * R, off = this.idx * n, kr = Math.floor(k);
    var img = ctx.createImageData(C, R), d = img.data, src = this.stack;
    for (var r = 0; r < R; r++) for (var c = 0; c < C; c++) {
      var i = r * C + c, o = i * 4, v;
      if (k >= R || r < kr) { v = src[off + i]; d[o] = v; d[o + 1] = v; d[o + 2] = v; }
      else if (r === kr) { d[o] = TEAL[0]; d[o + 1] = TEAL[1]; d[o + 2] = TEAL[2]; }
      else { d[o] = 0; d[o + 1] = 0; d[o + 2] = 0; }
      d[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  };
  ScanHero.prototype.drawLoc = function () {
    var ctx = this.loc.getContext("2d"); if (!ctx) return;
    var s = this.sag, img = ctx.createImageData(s.cols, s.rows), d = img.data, line = s.rowsAt[this.idx];
    for (var r = 0; r < s.rows; r++) for (var c = 0; c < s.cols; c++) {
      var i = r * s.cols + c, o = i * 4, v = Math.round(s.px[i] * 0.7), on = r === line;
      d[o] = on ? TEAL[0] : v; d[o + 1] = on ? TEAL[1] : v; d[o + 2] = on ? TEAL[2] : v; d[o + 3] = 255;
    }
    ctx.putImageData(img, 0, 0);
  };
  ScanHero.prototype.moveTo = function (c, r) {
    this.c = c; this.r = r;
    var C = this.C || 69, R = this.R || 87;
    this.chX.style.left = ((c + 0.5) / C * 100).toFixed(3) + "%";
    this.chY.style.top = ((r + 0.5) / R * 100).toFixed(3) + "%";
    this.vox.style.left = (c / C * 100).toFixed(3) + "%";
    this.vox.style.top = (r / R * 100).toFixed(3) + "%";
    this.vox.style.width = (100 / C).toFixed(4) + "%";
    this.vox.style.height = (100 / R).toFixed(4) + "%";
  };
  ScanHero.prototype.tick = function (now, dt) {
    if (!this.ready || reduce) return;
    var age = (now - this.t0) / 1000, BUILD = 1.8;
    if (age < BUILD) { this.draw(age / BUILD * this.R); return; }
    if (!this.built) { this.draw(this.R); this.built = true; }
    if (paused || now < this.userUntil) return;
    var half = (this.n - 1) / 2;
    this.sw += dt;
    var i = Math.round(this.start + half * Math.sin(2 * Math.PI * this.sw / 20));
    i = Math.max(0, Math.min(this.n - 1, i));
    if (i !== this.idx) { this.idx = i; this.draw(this.R); this.drawLoc(); }
    this.tau += dt;
    var c = Math.round(this.C / 2 + this.C * 0.29 * Math.sin(0.42 * this.tau));
    var r = Math.round(this.R / 2 + this.R * 0.3 * Math.sin(0.31 * this.tau + 1.1));
    if (c !== this.c || r !== this.r) this.moveTo(c, r);
  };

  // ---- 2. Trajectory illustration -------------------------------------------
  function Trajectories(canvas) {
    this.canvas = canvas; this.t = 0; this.visible = true;
    var self = this;
    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (e) { self.visible = e[0].isIntersecting; }).observe(canvas);
    }
  }
  Trajectories.prototype.draw = function (time, still) {
    var el = this.canvas, ctx = el.getContext("2d"); if (!ctx) return;
    var W = 1200, H = 440, dpr = Math.min(2, window.devicePixelRatio || 1);
    if (el.width !== W * dpr) { el.width = W * dpr; el.height = H * dpr; }
    ctx.setTransform(dpr, 0, 0, dpr, 0, 0); ctx.clearRect(0, 0, W, H);
    // text and dots sized for the width the canvas is shown at
    var k = W / Math.max(240, el.clientWidth || W), fs = Math.round(13 * k), dot = Math.max(1, Math.min(2.2, k * 0.75));
    var L = 4, Rt = W - (fs * 3 + 14), T = fs + 22, B = H - (fs + 24);
    function mean(t) { return 0.3 * (1 - Math.exp(-3.4 * t)) - 0.08 * t * t; }
    function spread(t) { return 0.07 + 0.14 * Math.pow(t, 0.9); }
    function X(t) { return L + t * (Rt - L); }
    function Y(v) { return B - (v + 0.09) / 0.66 * (B - T); }
    function band(kk, a) {
      ctx.beginPath();
      for (var i = 0; i <= 100; i++) { var t = i / 100; ctx.lineTo(X(t), Y(mean(t) + kk * spread(t))); }
      for (i = 100; i >= 0; i--) { t = i / 100; ctx.lineTo(X(t), Y(mean(t) - kk * spread(t))); }
      ctx.closePath(); ctx.fillStyle = rgba(TEAL, a); ctx.fill();
    }
    function curve(kk, w, a, dash) {
      ctx.beginPath(); for (var i = 0; i <= 100; i++) { var t = i / 100; ctx.lineTo(X(t), Y(mean(t) + kk * spread(t))); }
      ctx.setLineDash(dash || []); ctx.lineWidth = w; ctx.strokeStyle = rgba(TEAL, a); ctx.stroke(); ctx.setLineDash([]);
    }
    band(1, 0.06); band(0.41, 0.06);
    curve(1, 1, 0.3); curve(0.41, 1, 0.18); curve(-0.41, 1, 0.18); curve(-1, 1, 0.3); curve(0, 1.5, 0.55, [6, 5]);
    ctx.font = fs + 'px "Atkinson Hyperlegible", sans-serif'; ctx.fillStyle = "#8a97ab"; ctx.textBaseline = "middle";
    ctx.fillText("95th", Rt + 12, Y(mean(1) + spread(1))); ctx.fillText("50th", Rt + 12, Y(mean(1))); ctx.fillText("5th", Rt + 12, Y(mean(1) - spread(1)));
    ctx.strokeStyle = "#2b3446"; ctx.lineWidth = 1; ctx.beginPath(); ctx.moveTo(L, B + 12); ctx.lineTo(Rt, B + 12); ctx.stroke();
    ctx.textBaseline = "alphabetic"; ctx.fillText("Brain measure", L, fs + 2);
    ctx.textAlign = "right"; ctx.fillText("Age", Rt, H - 4); ctx.textAlign = "left";
    var P = [
      { z0: -0.9, a: 0.25, f: 1.3, ph: 0.2, off: 0.0 }, { z0: 0.6, a: 0.3, f: 0.9, ph: 1.7, off: 0.17 },
      { z0: -0.2, a: 0.35, f: 1.6, ph: 3.1, off: 0.34 }, { z0: 1.0, a: 0.2, f: 1.1, ph: 0.9, off: 0.51 },
      { z0: -1.2, a: 0.2, f: 0.7, ph: 2.4, off: 0.68 }, { dev: true, off: 0.84 }
    ];
    function zOf(p, t) { return p.dev ? 0.05 + 2.5 * Math.pow(t, 1.7) : p.z0 + p.a * Math.sin(2 * Math.PI * p.f * t + p.ph); }
    function vOf(p, t) { return mean(t) + zOf(p, t) / 1.645 * spread(t); }
    function col(p, t) { return Math.abs(zOf(p, t)) > 1.645 ? AMBER : TEAL; }
    var PERIOD = 12, SCANS = [0.12, 0.3, 0.48, 0.66, 0.84];
    P.forEach(function (p) {
      for (var i = 0; i < 100; i++) {
        var t0 = i / 100, t1 = (i + 1) / 100;
        ctx.beginPath(); ctx.moveTo(X(t0), Y(vOf(p, t0))); ctx.lineTo(X(t1), Y(vOf(p, t1)));
        ctx.lineWidth = 1.25; ctx.strokeStyle = rgba(col(p, t1), still ? 0.5 : 0.16); ctx.stroke();
      }
      var t = still ? 1 : ((time / PERIOD) + p.off) % 1;
      SCANS.forEach(function (s) {
        if (s > t) return;
        var a = still ? 0.9 : 0.9 * Math.exp(-((t - s) * PERIOD) / 5);
        ctx.beginPath(); ctx.arc(X(s), Y(vOf(p, s)), 4.5 * dot, 0, 6.283); ctx.fillStyle = rgba(col(p, s), a); ctx.fill();
      });
      if (still) return;
      var ts = Math.max(0, t - 0.08);
      for (var j = 0; j < 12; j++) {
        var a0 = ts + (t - ts) * j / 12, b0 = ts + (t - ts) * (j + 1) / 12;
        ctx.beginPath(); ctx.moveTo(X(a0), Y(vOf(p, a0))); ctx.lineTo(X(b0), Y(vOf(p, b0)));
        ctx.lineWidth = 2.5 * dot; ctx.strokeStyle = rgba(col(p, b0), 0.1 + 0.9 * (j + 1) / 12); ctx.stroke();
      }
      ctx.beginPath(); ctx.arc(X(t), Y(vOf(p, t)), 12 * dot, 0, 6.283); ctx.fillStyle = rgba(col(p, t), 0.16); ctx.fill();
      ctx.beginPath(); ctx.arc(X(t), Y(vOf(p, t)), 6 * dot, 0, 6.283); ctx.fillStyle = rgba(col(p, t), 1); ctx.fill();
    });
  };

  // ---- wiring ---------------------------------------------------------------
  function start() {
    var heroEl = document.querySelector(".hero-scan[data-scan]");
    var trajEl = document.querySelector(".home-traj");
    var hero = heroEl ? new ScanHero(heroEl) : null;
    var traj = trajEl ? new Trajectories(trajEl) : null;

    var buttons = document.querySelectorAll("[data-anim-toggle]");
    function label() {
      for (var i = 0; i < buttons.length; i++) buttons[i].textContent = paused ? "Play animations" : "Pause animations";
    }
    for (var i = 0; i < buttons.length; i++) {
      if (reduce) { buttons[i].hidden = true; continue; }
      buttons[i].addEventListener("click", function () { paused = !paused; label(); });
    }
    label();

    if (traj) traj.draw(0, reduce);
    if (document.fonts && document.fonts.ready && traj) document.fonts.ready.then(function () { traj.draw(traj.t, reduce); });
    if (reduce) return;

    var last = null;
    function frame(now) {
      requestAnimationFrame(frame);
      if (document.hidden) { last = now; return; }
      var dt = last === null ? 0 : Math.min(0.05, (now - last) / 1000); last = now;
      if (hero) hero.tick(now, dt);
      if (traj && traj.visible && !paused) { traj.t += dt; traj.draw(traj.t, false); }
    }
    requestAnimationFrame(frame);
  }

  if (document.readyState === "loading") document.addEventListener("DOMContentLoaded", start);
  else start();
})();
