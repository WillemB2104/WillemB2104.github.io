// Interactive figure of cross-validated AUCs, Bruin et al. (2020),
// Translational Psychiatry: ten classifiers, each tested three ways, one dot
// per test fold. Attributes on .gen-plot:
//   data-layout  "boxes" (default): box plots side by side per classifier, as in
//                the paper's Figure 1, with every fold drawn over them as a dot;
//                "clouds": the same with a half-violin beside each box;
//                "rows": one row per classifier, AUC running across.
//                Below NARROW pixels the figure always uses "rows", so it fits a phone.
//   data-hide    ids of tests to hide at first, e.g. "varying"; a click on the
//                legend shows them.
// Data: assets/data/generalisation-folds.json (scripts/make_generalisation_data.py).

const D3_URL = "https://cdn.jsdelivr.net/npm/d3@7.9.0/+esm";
const COLOUR = { fixed: "#e9e2c3", varying: "#3fd0c9", loso: "#f0a848" };
const TEXT = "#d7dee8", MUTED = "#8a97ab", HAIR = "#2b3446", SLATE = "#151a24";
const REDUCE = window.matchMedia("(prefers-reduced-motion: reduce)").matches;
const DOMAIN = [0.05, 0.85];
const TICKS = [0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.7, 0.8];
const NARROW = 620;   // narrower than this, draw one row per classifier

// seeded generator, so the jitter is the same on every redraw
function mulberry32(seed) {
  return function () {
    seed |= 0; seed = (seed + 0x6d2b79f5) | 0;
    let t = Math.imul(seed ^ (seed >>> 15), 1 | seed);
    t = (t + Math.imul(t ^ (t >>> 7), 61 | t)) ^ t;
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

function quantile(sorted, p) {
  const i = (sorted.length - 1) * p, lo = Math.floor(i), hi = Math.ceil(i);
  return sorted[lo] + (sorted[hi] - sorted[lo]) * (i - lo);
}

// box-plot numbers, a smoothed density (Silverman bandwidth) and the dots of one test
function summarise(values, rand) {
  const sorted = [...values].sort((a, b) => a - b), n = sorted.length;
  const mean = sorted.reduce((a, b) => a + b, 0) / n;
  const sd = Math.sqrt(sorted.reduce((a, b) => a + (b - mean) ** 2, 0) / (n - 1));
  const q1 = quantile(sorted, 0.25), q3 = quantile(sorted, 0.75), iqr = q3 - q1;
  const bw = 0.9 * Math.min(sd, (iqr || sd) / 1.34) * Math.pow(n, -0.2) || 0.02;
  const from = Math.max(DOMAIN[0], sorted[0] - 2 * bw), to = Math.min(DOMAIN[1], sorted[n - 1] + 2 * bw);
  const density = [];
  for (let i = 0; i <= 60; i++) {
    const v0 = from + (i / 60) * (to - from);
    let d = 0;
    for (const v of sorted) d += Math.exp(-0.5 * ((v0 - v) / bw) ** 2);
    density.push([v0, d]);
  }
  const peak = Math.max(...density.map((d) => d[1]));
  density.forEach((d) => { d[1] /= peak; });
  return {
    n, mean, q1, q3, median: quantile(sorted, 0.5),
    lo: sorted.find((v) => v >= q1 - 1.5 * iqr), hi: [...sorted].reverse().find((v) => v <= q3 + 1.5 * iqr),
    max: sorted[n - 1], density,
    dots: values.map((auc, fi) => ({ auc, fi, j: rand(), delay: rand() })),
  };
}

function setup(d3, root, data) {
  const wide = root.dataset.layout || "boxes";
  const layoutFor = (w) => (w < NARROW ? "rows" : wide);
  const chart = root.querySelector(".gen-plot__chart");
  const legend = root.querySelector(".gen-plot__picker");
  const tip = root.querySelector(".gen-plot__tip");
  const rand = mulberry32(2020);
  const schemes = data.schemes, clfs = data.classifiers;
  const cells = schemes.map((s) => data.auc[s.id].map((v) => summarise(v, rand)));
  const hideIds = (root.dataset.hide || "").split(/[\s,]+/).filter(Boolean);
  const hidden = new Set(schemes.map((s, i) => (hideIds.includes(s.id) ? i : -1)).filter((i) => i >= 0));
  if (hidden.size === schemes.length) hidden.clear();
  let played = REDUCE, lastWidth = 0;

  // legend: one button per test, which also hides or shows it
  schemes.forEach((s, si) => {
    const b = document.createElement("button");
    b.type = "button"; b.setAttribute("aria-pressed", String(!hidden.has(si)));
    b.innerHTML = `<span class="gen-plot__swatch" style="background:${COLOUR[s.id]}"></span>`;
    b.append(s.label);
    b.addEventListener("click", () => {
      if (!hidden.has(si) && hidden.size === schemes.length - 1) return;   // keep one
      hidden.has(si) ? hidden.delete(si) : hidden.add(si);
      b.setAttribute("aria-pressed", String(!hidden.has(si)));
      draw("final");
    });
    legend.appendChild(b);
  });
  const note = document.createElement("p");
  note.className = "gen-plot__note";
  note.textContent = "Each dot is one test fold. * marks an AUC above chance after Bonferroni correction. Point at or tap a dot to read it, and click a test above to show or hide it.";
  legend.appendChild(note);

  // mode: "final" draws everything in place, "pre" draws the frame and leaves
  // the data out until the plot scrolls into view, "animate" runs from pre to final
  function draw(mode) {
    chart.innerHTML = "";
    const layout = layoutFor(chart.clientWidth);
    const vis = schemes.map((_, i) => i).filter((i) => !hidden.has(i));
    const g = layout === "rows" ? frameRows(vis) : frameGrouped(vis, layout === "clouds");
    const { svg, W, H, items } = g;
    const animate = mode === "animate", pre = mode === "pre";

    items.forEach((it) => {
      const col = COLOUR[schemes[it.si].id];
      const cloud = it.cloudPath
        ? svg.append("path").attr("fill", col).attr("fill-opacity", 0.3).attr("stroke", col)
            .attr("stroke-width", 1).attr("d", it.cloudPath(pre || animate ? 0 : 1))
        : null;
      const box = svg.append("g").attr("opacity", pre || animate ? 0 : 1);
      box.append("line").attr("stroke", col).attr("stroke-width", 1.2)
        .attr("x1", it.whisker[0]).attr("y1", it.whisker[1]).attr("x2", it.whisker[2]).attr("y2", it.whisker[3]);
      box.append("rect").attr("x", it.box.x).attr("y", it.box.y).attr("width", it.box.w).attr("height", it.box.h)
        .attr("fill", col).attr("fill-opacity", layout === "boxes" ? 0.22 : 0.35).attr("stroke", col).attr("rx", 1.5);
      box.append("line").attr("stroke", TEXT).attr("stroke-width", 1.8)
        .attr("x1", it.med[0]).attr("y1", it.med[1]).attr("x2", it.med[2]).attr("y2", it.med[3]);
      if (it.star) {
        box.append("text").attr("x", it.star[0]).attr("y", it.star[1]).attr("text-anchor", it.star[2] || "middle")
          .attr("fill", TEXT).attr("font-size", 15).attr("font-weight", 700).text("*");
      }
      const dots = svg.append("g").selectAll("circle").data(it.dots).join("circle")
        .attr("r", it.r).attr("fill", col).attr("cx", (d) => d.px)
        .attr("cy", (d) => (pre || animate ? it.fallFrom : d.py)).attr("opacity", pre || animate ? 0 : 0.78);
      if (animate) {
        const t0 = it.order * 22;
        if (cloud) cloud.transition().delay(t0).duration(800).ease(d3.easeCubicOut)
          .attrTween("d", () => (t) => it.cloudPath(t));
        box.transition().delay(t0 + 250).duration(450).attr("opacity", 1);
        dots.transition().delay((d) => t0 + 300 + d.delay * 900).duration(520).ease(d3.easeQuadIn)
          .attr("cy", (d) => d.py).attr("opacity", 0.78);
      }
    });

    // tooltip: the dot nearest the pointer
    const all = items.flatMap((it) => it.dots.map((d) => ({ d, it })));
    const delaunay = d3.Delaunay.from(all, (a) => a.d.px, (a) => a.d.py);
    const nearest = (ev) => {
      const [mx, my] = d3.pointer(ev);
      const a = all[delaunay.find(mx, my)];
      return a && Math.hypot(a.d.px - mx, a.d.py - my) < 12 ? a : null;
    };
    const show = (ev) => {
      const a = nearest(ev);
      if (!a || (pre && !played)) { tip.hidden = true; return; }
      const c = clfs[a.it.ci], s = schemes[a.it.si];
      const name = W < NARROW ? c.short : c.label;
      tip.textContent = `${name}, ${s.label.toLowerCase()}, fold ${a.d.fi + 1} of ${a.it.n}: AUC ${a.d.auc.toFixed(2)}`;
      tip.hidden = false;
      const sb = svg.node().getBoundingClientRect(), rb = root.getBoundingClientRect();
      const half = tip.offsetWidth / 2 + 2;
      tip.style.left = `${Math.min(Math.max(a.d.px * sb.width / W + sb.left - rb.left, half), rb.width - half)}px`;
      tip.style.top = `${a.d.py * sb.height / H + sb.top - rb.top}px`;
    };
    svg.on("pointermove", show).on("pointerdown", show)
      .on("pointerleave", (ev) => { if (ev.pointerType !== "touch") tip.hidden = true; });
  }

  // ten classifiers side by side, three tests per classifier, AUC up the side
  function frameGrouped(vis, clouds) {
    const W = Math.max(NARROW, chart.clientWidth), H = 440, M = { l: 44, r: 56, t: 30, b: 56 };
    const svg = d3.select(chart).append("svg").attr("viewBox", `0 0 ${W} ${H}`)
      .attr("width", W).attr("height", H).attr("aria-hidden", "true");
    const y = d3.scaleLinear().domain(DOMAIN).range([H - M.b, M.t]);
    const gx = d3.scaleBand().domain(d3.range(clfs.length)).range([M.l, W - M.r]).paddingInner(0.22).paddingOuter(0.04);
    const lx = d3.scaleBand().domain(vis).range([0, gx.bandwidth()]).paddingInner(0.1);
    svg.append("g").selectAll("line").data(TICKS).join("line").attr("x1", M.l).attr("x2", W - M.r)
      .attr("y1", (t) => y(t)).attr("y2", (t) => y(t)).attr("stroke", HAIR);
    svg.append("g").selectAll("text").data(TICKS).join("text").attr("x", M.l - 8).attr("y", (t) => y(t) + 4)
      .attr("text-anchor", "end").attr("fill", MUTED).attr("font-size", 12).text((t) => t.toFixed(1));
    svg.append("line").attr("x1", M.l).attr("x2", W - M.r).attr("y1", y(0.5)).attr("y2", y(0.5))
      .attr("stroke", MUTED).attr("stroke-dasharray", "5 4").attr("stroke-width", 1.2);
    svg.append("text").attr("x", W - M.r + 6).attr("y", y(0.5) + 4)
      .attr("fill", MUTED).attr("font-size", 12).text("chance");
    svg.append("text").attr("transform", `translate(13,${(M.t + H - M.b) / 2}) rotate(-90)`)
      .attr("text-anchor", "middle").attr("fill", MUTED).attr("font-size", 13).text("AUC");
    clfs.forEach((c, ci) => {
      const t = svg.append("text").attr("x", gx(ci) + gx.bandwidth() / 2).attr("y", H - M.b + 20)
        .attr("text-anchor", "middle").attr("fill", TEXT).attr("font-size", 12);
      const parts = c.short.split(" + ");
      if (parts.length === 1) t.text(c.short);
      else { t.append("tspan").attr("x", gx(ci) + gx.bandwidth() / 2).text(parts[0] + " +");
             t.append("tspan").attr("x", gx(ci) + gx.bandwidth() / 2).attr("dy", 14).text(parts[1]); }
    });
    const items = [];
    clfs.forEach((_, ci) => vis.forEach((si) => {
      const c = cells[si][ci], x0 = gx(ci) + lx(si), lw = lx.bandwidth();
      const boxX = clouds ? x0 + lw * 0.42 : x0 + lw * 0.08, boxW = clouds ? lw * 0.2 : lw * 0.84;
      const mid = boxX + boxW / 2;
      const rain = clouds ? [x0 + lw * 0.68, x0 + lw * 0.98] : [x0 + lw * 0.16, x0 + lw * 0.84];
      const cloudRight = x0 + lw * 0.38, cloudW = lw * 0.38;
      items.push({
        si, ci, n: c.n, order: ci * 3 + si, r: clouds ? 1.7 : 1.9, fallFrom: M.t - 24,
        cloudPath: clouds ? (k) => d3.area().curve(d3.curveBasis).y((d) => y(d[0]))
          .x0(cloudRight).x1((d) => cloudRight - k * d[1] * cloudW)(c.density) : null,
        whisker: [mid, y(c.lo), mid, y(c.hi)],
        box: { x: boxX, y: y(c.q3), w: boxW, h: Math.max(1, y(c.q1) - y(c.q3)) },
        med: [boxX, y(c.median), boxX + boxW, y(c.median)],
        star: data.significant[schemes[si].id][ci] ? [mid, M.t - 8] : null,
        dots: c.dots.map((d) => ({ ...d, px: rain[0] + d.j * (rain[1] - rain[0]), py: y(d.auc) })),
      });
    }));
    return { svg, W, H, items };
  }

  // one row per classifier, a thin raincloud per test, AUC across the page
  function frameRows(vis) {
    const W = Math.max(300, chart.clientWidth), narrow = W < 520;
    const L = narrow ? 92 : 132, M = { r: 14, t: 8, b: 50 }, laneH = 26, gap = 12;
    const rowH = vis.length * laneH + gap, H = M.t + clfs.length * rowH + M.b;
    const svg = d3.select(chart).append("svg").attr("viewBox", `0 0 ${W} ${H}`)
      .attr("width", W).attr("height", H).attr("aria-hidden", "true");
    const x = d3.scaleLinear().domain(DOMAIN).range([L, W - M.r]);
    const bottom = H - M.b + 4;
    svg.append("g").selectAll("line").data(TICKS).join("line").attr("x1", (t) => x(t)).attr("x2", (t) => x(t))
      .attr("y1", M.t).attr("y2", bottom).attr("stroke", HAIR);
    svg.append("line").attr("x1", x(0.5)).attr("x2", x(0.5)).attr("y1", M.t).attr("y2", bottom)
      .attr("stroke", MUTED).attr("stroke-dasharray", "5 4").attr("stroke-width", 1.2);
    svg.append("g").selectAll("text").data(TICKS).join("text").attr("x", (t) => x(t)).attr("y", bottom + 16)
      .attr("text-anchor", "middle").attr("fill", MUTED).attr("font-size", 12).text((t) => t.toFixed(1));
    svg.append("text").attr("x", (L + W - M.r) / 2).attr("y", bottom + 38).attr("text-anchor", "middle")
      .attr("fill", MUTED).attr("font-size", 13).text("AUC (0.5 is chance)");
    const items = [];
    clfs.forEach((cl, ci) => {
      const y0 = M.t + ci * rowH;
      svg.append("text").attr("x", 0).attr("y", y0 + (vis.length * laneH) / 2 + 4)
        .attr("fill", TEXT).attr("font-size", narrow ? 12 : 13).attr("font-weight", 700).text(narrow ? cl.short : cl.label);
      if (ci) svg.append("line").attr("x1", 0).attr("x2", W - M.r).attr("y1", y0 - gap / 2).attr("y2", y0 - gap / 2)
        .attr("stroke", HAIR);
      vis.forEach((si, k) => {
        const c = cells[si][ci], base = y0 + k * laneH + 10;
        items.push({
          si, ci, n: c.n, order: ci * 3 + k, r: 1.6, fallFrom: base - 16,
          cloudPath: (kk) => d3.area().curve(d3.curveBasis).x((d) => x(d[0]))
            .y0(base - 1).y1((d) => base - 1 - kk * d[1] * 8)(c.density),
          whisker: [x(c.lo), base + 2.5, x(c.hi), base + 2.5],
          box: { x: x(c.q1), y: base, w: Math.max(1, x(c.q3) - x(c.q1)), h: 5 },
          med: [x(c.median), base, x(c.median), base + 5],
          star: data.significant[schemes[si].id][ci] ? [x(c.max) + 7, base + 9, "start"] : null,
          dots: c.dots.map((d) => ({ ...d, px: x(d.auc), py: base + 8 + d.j * 6 })),
        });
      });
    });
    return { svg, W, H, items };
  }

  draw(played ? "final" : "pre");
  lastWidth = chart.clientWidth;
  if (!played) {
    const io = new IntersectionObserver((entries) => {
      if (entries.some((e) => e.isIntersecting) && !played) { played = true; io.disconnect(); draw("animate"); }
    }, { threshold: 0.3 });
    io.observe(chart);
  }
  new ResizeObserver(() => {
    const w = chart.clientWidth;
    if (Math.abs(w - lastWidth) < 2) return;
    lastWidth = w; draw(played ? "final" : "pre");
  }).observe(chart);
}

async function init() {
  const roots = document.querySelectorAll(".gen-plot");
  if (!roots.length) return;
  let d3;
  try {
    d3 = await import(D3_URL);
  } catch (e) {
    roots.forEach((r) => r.classList.add("gen-plot--failed"));
    return;
  }
  const cache = {};
  for (const root of roots) {
    try {
      const src = root.dataset.src;
      cache[src] = cache[src] || (await (await fetch(src)).json());
      root.classList.add("gen-plot--ready");
      setup(d3, root, cache[src]);
    } catch (e) {
      root.classList.add("gen-plot--failed");
    }
  }
}

init();
