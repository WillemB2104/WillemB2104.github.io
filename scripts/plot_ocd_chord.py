"""Draw the OCD connectivity chord diagram for the landing page.

Writes assets/images/figures/fig-ocd-network-chord.png: brain networks around
a circle, bands joining networks whose resting-state connectivity differed
between people with OCD and controls (Bruin et al., 2023, Molecular
Psychiatry). Blue = lower in OCD, orange = higher. Below the circle, the Yeo
17-network atlas on the brain's surface, in the same colours as the ring.

The ring has two levels, as in the paper's figure: Yeo's 17 networks (the
coloured segments, labelled A, B, C) grouped under their broad network (the
names outside), plus subcortex and cerebellum.

Two modes:

1. No arguments: draws the network pairs the paper's Results text reports.
   These are named at the level of broad networks, so each band attaches to
   the whole broad network (the line just inside the ring), not to one of its
   subnetworks. Every band has the same width: it marks that a difference was
   reported, not its size. This is what the site shows now.

       python scripts/plot_ocd_chord.py

2. With the study's results: one line per significant pair of regions, as in
   the paper's figure. Each region has its own place on its subnetwork's
   segment, in the order of the connectivity matrix
   (scripts/data/bruin2023_roi_order.tsv); blue = lower in OCD, orange = higher.

       python scripts/ocd_edges_from_lme.py path/to/LME_results.csv
       python scripts/plot_ocd_chord.py --edges scripts/data/ocd_fc_significant_pairs.csv

   The CSV needs roi_a, roi_b and d (Cohen's d, negative = lower in OCD), and
   may give network_a and network_b; ocd_edges_from_lme.py writes all five.
   Without network columns, Schaefer labels such as 17Networks_LH_SomMotA_1
   are mapped to their network automatically, Buckner and other cerebellar
   labels to Cerebellum, and anything else to Subcortex, unless you add it to
   EXTRA_LABELS below.

Needs: pip install pycirclize nilearn matplotlib numpy pandas
(nilearn downloads the Schaefer 2018 atlas once, about 5 MB; the fsaverage5
surface it maps it onto comes with nilearn.)
"""
import argparse
from collections import Counter, namedtuple
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.collections import PolyCollection
from matplotlib.colors import to_rgb
from pycirclize import Circos

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "images" / "figures" / "fig-ocd-network-chord.png"

# Broad networks around the circle, each with its Yeo-17 subnetworks in order.
# Visual A and B are Schaefer's VisCent and VisPeri.
BROAD = [
    ("Visual", ["VisCent", "VisPeri"]),
    ("Sensorimotor", ["SomMotA", "SomMotB"]),
    ("Dorsal\nattention", ["DorsAttnA", "DorsAttnB"]),
    ("Salience /\nventral attn", ["SalVentAttnA", "SalVentAttnB"]),
    ("Limbic", ["LimbicA", "LimbicB"]),
    ("Control", ["ContA", "ContB", "ContC"]),
    ("Default", ["DefaultA", "DefaultB", "DefaultC"]),
    ("Temporo-\nparietal", ["TempPar"]),
    ("Subcortex", ["Subcortex"]),
    ("Cerebellum", ["Cerebellum"]),
]
LETTER = {"VisCent": "A", "VisPeri": "B"}          # the rest end in their letter
SIZE = {"Temporo-\nparietal": 70, "Cerebellum": 42}  # arc length; the others 100
EXTRA_LABELS = {}   # e.g. {"Left-Hippocampus": "Subcortex"} for labels that are not Schaefer's

# Yeo et al. (2011) 17-network colour table, as in the Schaefer atlas.
YEO17 = {"VisCent": "#781286", "VisPeri": "#ff0000", "SomMotA": "#4682b4", "SomMotB": "#2acca4",
         "DorsAttnA": "#4a9b3c", "DorsAttnB": "#00760e", "SalVentAttnA": "#c43afa",
         "SalVentAttnB": "#ff98d5", "LimbicA": "#dcf8a4", "LimbicB": "#7a8732",
         "ContA": "#e69422", "ContB": "#87324a", "ContC": "#778cb0", "DefaultA": "#ffff00",
         "DefaultB": "#cd3e4e", "DefaultC": "#000082", "TempPar": "#0c30ff",
         "Subcortex": "#8a97ab", "Cerebellum": "#5b6577"}

# The pairs the paper's Results text reports, by broad network (lower unless
# marked higher).
REPORTED = [
    ("Sensorimotor", "Sensorimotor", "lower"),     # the one network-level effect (d = -0.18)
    ("Default", "Default", "lower"),               # precuneus/PCC with dorsomedial PFC
    ("Control", "Control", "lower"),               # around the posterior cingulate
    ("Default", "Control", "lower"),               # precuneus with posterior cingulate
    ("Salience /\nventral attn", "Sensorimotor", "lower"),            # left insula
    ("Salience /\nventral attn", "Salience /\nventral attn", "lower"),
    ("Subcortex", "Sensorimotor", "lower"),        # hippocampus
    ("Subcortex", "Dorsal\nattention", "lower"),   # hippocampus
    ("Subcortex", "Temporo-\nparietal", "lower"),  # hippocampus
    ("Subcortex", "Subcortex", "lower"),           # right thalamus with right caudate
    ("Subcortex", "Sensorimotor", "higher"),       # thalamus with sensorimotor cortex
    # right medial PFC with extrastriate cortex: in the paper's figure this band
    # runs from SalVentAttnB to VisCent
    ("Salience /\nventral attn", "Visual", "higher"),
]

TEXT, MUTED, LOWER, HIGHER = "#d7dee8", "#8a97ab", "#6f9beb", "#f0a848"
MEDIAL_WALL, SLATE = "#2e3646", "#151a24"
SUB_OF = {s: b for b, subs in BROAD for s in subs}
BROAD_NAMES = [b for b, _ in BROAD]


def network_of(label):
    """The Yeo-17 subnetwork (or Subcortex / Cerebellum) of a region label."""
    if label in EXTRA_LABELS:
        return EXTRA_LABELS[label]
    parts = label.split("_")
    if label.startswith("17Networks_") and len(parts) > 2 and parts[2] in SUB_OF:
        return parts[2]
    low = label.lower()
    return "Cerebellum" if ("cereb" in low or "buckner" in low) else "Subcortex"


ROI_ORDER = Path(__file__).resolve().parent / "data" / "bruin2023_roi_order.tsv"
RENAME = {"Sub-Cortical": "Subcortex"}       # the study's network names, where they differ
Pair = namedtuple("Pair", "roi_a roi_b sub_a sub_b sign")


def pairs_from_csv(path):
    """One Pair per significant region pair in the CSV."""
    import pandas as pd
    df = pd.read_csv(path)
    has_nets = {"network_a", "network_b"} <= set(df.columns)
    pairs = []
    for row in df.itertuples(index=False):
        a, b = str(row.roi_a), str(row.roi_b)
        na = RENAME.get(row.network_a, row.network_a) if has_nets else network_of(a)
        nb = RENAME.get(row.network_b, row.network_b) if has_nets else network_of(b)
        pairs.append(Pair(a, b, na, nb, "lower" if row.d < 0 else "higher"))
    return pairs


def region_places(pairs, spans):
    """(sector, centre, slot width) of every region: an equal share of its subnetwork's segment."""
    regions = {}
    if ROI_ORDER.exists():
        import pandas as pd
        order = pd.read_csv(ROI_ORDER, sep="\t", comment="#")
        for r, n in zip(order.roi, order.network):
            regions.setdefault(RENAME.get(n, n), []).append(r)
    for p in pairs:
        for r, sub in ((p.roi_a, p.sub_a), (p.roi_b, p.sub_b)):
            if r not in regions.setdefault(sub, []):
                regions[sub].append(r)
    places = {}
    for sub, rs in regions.items():
        broad, lo, hi = spans[sub]
        step = (hi - lo) / len(rs)
        for k, r in enumerate(rs):
            places[r] = (broad, lo + (k + 0.5) * step, step)
    return places


def subnetwork_spans(parcel_counts):
    """Each subnetwork's (broad sector, start, end) along the ring, by parcel count."""
    spans = {}
    for broad, subs in BROAD:
        size = SIZE.get(broad, 100)
        total = sum(parcel_counts.get(s, 1) for s in subs)
        x = 0.0
        for s in subs:
            w = size * parcel_counts.get(s, 1) / total
            spans[s] = (broad, x, x + w)
            x += w
    return spans


def draw_ribbons(circos, pairs, spans, size=lambda n: n):
    """One ribbon per pair of subnetworks; its width grows with size(number of region pairs in it)."""
    counts = Counter()
    for p in pairs:
        a, b = sorted([p.sub_a, p.sub_b], key=lambda x: (spans[x][0], spans[x][1]))
        counts[(a, b, p.sign)] += 1
    ends = {}                                   # subnetwork -> [(ribbon, partner)]
    for key in counts:
        a, b, _ = key
        ends.setdefault(a, []).append((key, b))
        ends.setdefault(b, []).append((key, a))
    gap, min_w = 0.4, 0.6
    # one scale for all ribbons, so that the busiest subnetwork just fits its segment
    scale = min((0.92 * (spans[sub][2] - spans[sub][1]) - len(e) * (gap + min_w)) /
                sum(size(counts[k]) for k, _ in e) for sub, e in ends.items())
    order = [b for b, _ in BROAD]
    ring_pos = {sub: (order.index(spans[sub][0]), spans[sub][1]) for sub in spans}
    place = {}
    for sub, e in ends.items():
        # ends sorted by where their partner sits on the ring, so ribbons cross less
        e.sort(key=lambda x: (ring_pos[x[1]], x[0][2]))
        widths = [min_w + scale * size(counts[k]) for k, _ in e]
        _, lo, hi = spans[sub]
        x = (lo + hi) / 2 - (sum(widths) + gap * (len(e) - 1)) / 2
        for (k, _), w in zip(e, widths):
            place.setdefault(k, []).append((spans[sub][0], x, x + w))
            x += w + gap
    for key in sorted(counts, key=lambda k: (k[2] == "higher", -counts[k])):
        higher = key[2] == "higher"
        col = HIGHER if higher else LOWER
        ends_k = place[key] if len(place[key]) == 2 else place[key] * 2
        circos.link(ends_k[0], ends_k[1], r1=91.2, r2=91.2, color=col,
                    alpha=0.9 if higher else 0.55, ec=col, lw=0.3, height_ratio=0.5)
    return counts


def draw_chord(ax, pairs, spans, ribbons=False):
    by_region = bool(pairs) and isinstance(pairs[0], Pair)
    if not by_region:
        # Reported pairs: each band end sits on its broad network, centred on
        # it, with the ends on one network side by side.
        foot = 11
        need = Counter()
        for p in pairs:
            need[p[0]] += foot + 3
            need[p[1]] += foot + 3
        cursor = {name: SIZE.get(name, 100) / 2 - (need[name] - 3) / 2 for name in need}

        def slot(name, w):
            start = cursor[name]
            cursor[name] += w + 3
            return name, start, start + w

    circos = Circos({b: SIZE.get(b, 100) for b in BROAD_NAMES}, space=3.2, start=-90, end=270)
    for sec in circos.sectors:
        subs = dict(BROAD)[sec.name]
        ring = sec.add_track((92, 100))
        for s in subs:
            _, lo, hi = spans[s]
            ring.rect(lo, hi, fc=YEO17[s], ec=SLATE, lw=0.8)
            if len(subs) > 1:
                ring.text(LETTER.get(s, s[-1]), x=(lo + hi) / 2, r=105.5, size=10.5, color=MUTED,
                          adjust_rotation=False, ha="center", va="center")
        if not by_region:
            # the broad network as a whole: a line just inside its segments
            sec.add_track((89.6, 90.2)).axis(fc=MUTED, ec="none", alpha=0.7)
        # names stay upright, anchored on their side of the ring
        deg = sum(sec.deg_lim) / 2
        side = deg % 360
        ha = "left" if 12 < side < 168 else "right" if 192 < side < 348 else "center"
        va = "bottom" if side <= 35 or side >= 325 else "top" if 145 <= side <= 215 else "center"
        circos.text(sec.name, r=113, deg=deg, size=11.5, color=TEXT, ha=ha, va=va,
                    multialignment="center" if ha == "center" else ha, linespacing=1.05)
    if by_region and ribbons:
        draw_ribbons(circos, pairs, spans)
    elif by_region:
        places = region_places(pairs, spans)

        def end(r, w):
            sector, centre, step = places[r]
            w = min(w, 0.9 * step)
            return sector, centre - w / 2, centre + w / 2
        for p in sorted(pairs, key=lambda q: q.sign == "higher"):   # orange on top
            higher = p.sign == "higher"
            col = HIGHER if higher else LOWER
            w = 1.5 if higher else 0.9
            circos.link(end(p.roi_a, w), end(p.roi_b, w), r1=91.2, r2=91.2, color=col,
                        alpha=0.95 if higher else 0.4, ec=col, lw=0.2, height_ratio=0.5)
    else:
        for p in sorted(pairs, key=lambda q: q[2] == "higher"):   # orange on top
            a, b, sign = p
            col = HIGHER if sign == "higher" else LOWER
            circos.link(slot(a, foot), slot(b, foot), r1=88.5, r2=88.5, color=col,
                        alpha=0.85 if sign == "higher" else 0.55, ec=col, lw=0.5, height_ratio=0.5)
    circos.plotfig(ax=ax)


# ---- the atlas on the brain's surface -------------------------------------

def surface_labels():
    """Yeo-17 subnetwork of every fsaverage5 vertex, from the Schaefer 400 atlas."""
    from nilearn import datasets, surface
    sch = datasets.fetch_atlas_schaefer_2018(n_rois=400, yeo_networks=17, resolution_mm=1, verbose=0)
    names = [l.decode() if isinstance(l, bytes) else str(l) for l in sch.labels]
    names = [n for n in names if n != "Background"]
    nets = np.array([""] + [n.split("_")[2] for n in names], dtype=object)
    counts = Counter(nets[1:])
    fs = datasets.fetch_surf_fsaverage(mesh="fsaverage5")
    hemis = {}
    for h in ("left", "right"):
        lab = surface.vol_to_surf(sch.maps, fs[f"pial_{h}"], inner_mesh=fs[f"white_{h}"],
                                  interpolation="nearest_most_frequent").astype(int)
        coords, faces = surface.load_surf_mesh(fs[f"infl_{h}"])
        lab = fill_small_holes(lab, np.asarray(faces))
        sulc = np.asarray(surface.load_surf_data(fs[f"sulc_{h}"]))
        hemis[h] = (np.asarray(coords), np.asarray(faces), nets[lab], sulc)
    return hemis, counts


def fill_small_holes(lab, faces, max_size=150):
    """Give unlabelled patches of cortex their neighbours' label; keep the medial wall."""
    n = len(lab)
    nbrs = [set() for _ in range(n)]
    for a, b, c in faces:
        nbrs[a] |= {b, c}; nbrs[b] |= {a, c}; nbrs[c] |= {a, b}
    seen = np.zeros(n, bool)
    for v in np.flatnonzero(lab == 0):
        if seen[v]:
            continue
        comp, stack = [], [v]
        seen[v] = True
        while stack:
            u = stack.pop(); comp.append(u)
            for w in nbrs[u]:
                if lab[w] == 0 and not seen[w]:
                    seen[w] = True; stack.append(w)
        if len(comp) <= max_size:
            todo = set(comp)
            while todo:
                for u in list(todo):
                    votes = Counter(lab[w] for w in nbrs[u] if lab[w] != 0)
                    if votes:
                        lab[u] = votes.most_common(1)[0][0]; todo.discard(u)
    return lab


def draw_brain(ax, hemi, view, hemis):
    coords, faces, nets, sulc = hemis[hemi]
    toward_x = -1 if (hemi == "left") == (view == "lateral") else 1   # camera side
    tri = coords[faces]
    normal = np.cross(tri[:, 1] - tri[:, 0], tri[:, 2] - tri[:, 0])
    normal /= np.linalg.norm(normal, axis=1, keepdims=True)
    light = np.array([toward_x, 0.25, 0.45]); light /= np.linalg.norm(light)
    shade = 0.45 + 0.55 * np.clip(normal @ light, 0, 1)
    face_net = [Counter(nets[f]).most_common(1)[0][0] for f in faces]
    base = np.array([to_rgb(YEO17[n]) if n else to_rgb(MEDIAL_WALL) for n in face_net])
    deep = np.clip(sulc[faces].mean(1) / np.abs(sulc).max(), 0, 1)
    rgb = np.clip(base * (shade * (1 - 0.22 * deep))[:, None], 0, 1)
    sx = tri[..., 1] * toward_x             # front of the brain to the left when the camera is on the left
    sy = tri[..., 2]
    order = np.argsort(tri[..., 0].mean(1) * toward_x)   # far faces first
    ax.add_collection(PolyCollection(np.stack([sx, sy], -1)[order], facecolors=rgb[order],
                                     edgecolors=rgb[order], linewidths=0.15))
    ax.set_xlim(sx.min() - 2, sx.max() + 2); ax.set_ylim(sy.min() - 2, sy.max() + 2)
    ax.set_aspect("equal"); ax.axis("off")


def build_figure(pairs, ribbons=False):
    hemis, counts = surface_labels()
    spans = subnetwork_spans(counts)
    # The ring sits in the top part, with room around it for its labels; the
    # four surface views sit in a row underneath.
    fig = plt.figure(figsize=(5.6, 7.0))
    ax = fig.add_axes([0.17, 0.343, 0.66, 0.528], projection="polar")
    draw_chord(ax, pairs, spans, ribbons)
    for i, (h, v) in enumerate([("left", "lateral"), ("left", "medial"),
                                ("right", "medial"), ("right", "lateral")]):
        draw_brain(fig.add_axes([0.02 + i * 0.245, 0.057, 0.225, 0.136]), h, v, hemis)
    fig.text(0.5, 0.206, "Yeo's 17 networks on the cortex, left and right hemispheres",
             ha="center", va="bottom", fontsize=10, color=MUTED)
    fig.patch.set_alpha(0)
    return fig


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--edges", help="CSV of significant region pairs: roi_a, roi_b, d")
    ap.add_argument("--ribbons", action="store_true",
                    help="with --edges: one ribbon per pair of subnetworks, its width the number of region pairs")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    fig = build_figure(pairs_from_csv(args.edges) if args.edges else REPORTED, ribbons=args.ribbons)
    fig.savefig(args.out, transparent=True, dpi=300, bbox_inches="tight", pad_inches=0.04)
    plt.close(fig)
    print("wrote", args.out)
