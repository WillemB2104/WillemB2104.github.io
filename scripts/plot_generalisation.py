"""Draw the static generalisation figure, shown when the interactive one cannot load.

Writes assets/images/figures/fig-generalisation-ranges.png from
assets/data/generalisation-folds.json (made by make_generalisation_data.py):
for each of the ten classifiers of Bruin et al. (2020), Translational
Psychiatry, three box plots of the AUC across test folds, one per way of
testing, with every fold drawn as a dot, as in the paper's Figure 1.
Boxes span the quartiles, whiskers reach the furthest fold within 1.5 times
the interquartile range, and the line inside is the median. * marks a
classifier above chance after Bonferroni correction (Supplementary Table S2).
Colours match the interactive figure: cream, site-stratified folds of fixed
size; teal, site-stratified folds of varying size; amber, leave one site out.

    pip install matplotlib numpy
    python scripts/plot_generalisation.py
"""
import argparse
import json
from pathlib import Path

import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SRC = ROOT / "assets" / "data" / "generalisation-folds.json"
OUT = ROOT / "assets" / "images" / "figures" / "fig-generalisation-ranges.png"

COLOUR = {"fixed": "#e9e2c3", "varying": "#3fd0c9", "loso": "#f0a848"}
TEXT, MUTED, GRID = "#d7dee8", "#8a97ab", "#2b3446"
SAVE = dict(transparent=True, dpi=200, bbox_inches="tight", pad_inches=0.05)


def draw(data):
    plt.rcParams.update({"font.family": "sans-serif", "font.size": 9})
    rng = np.random.default_rng(2020)
    classifiers, schemes = data["classifiers"], data["schemes"]
    fig, ax = plt.subplots(figsize=(8.8, 4.2))
    fig.patch.set_alpha(0)
    ax.set_facecolor((0, 0, 0, 0))
    group, lane = 1.0, 0.27
    for si, s in enumerate(schemes):
        col = COLOUR[s["id"]]
        for ci, values in enumerate(data["auc"][s["id"]]):
            v = np.asarray(values)
            x = ci * group + (si - 1) * lane
            q1, med, q3 = np.percentile(v, [25, 50, 75])
            iqr = q3 - q1
            lo, hi = v[v >= q1 - 1.5 * iqr].min(), v[v <= q3 + 1.5 * iqr].max()
            ax.plot([x, x], [lo, hi], color=col, lw=0.9, zorder=2)
            ax.add_patch(plt.Rectangle((x - lane * 0.42, q1), lane * 0.84, q3 - q1, fc=col, alpha=0.22, ec="none", zorder=2))
            ax.add_patch(plt.Rectangle((x - lane * 0.42, q1), lane * 0.84, q3 - q1, fc="none", ec=col, lw=0.9, zorder=3))
            ax.plot([x - lane * 0.42, x + lane * 0.42], [med, med], color=TEXT, lw=1.4, zorder=4)
            ax.scatter(x + rng.uniform(-lane * 0.34, lane * 0.34, len(v)), v, s=4, color=col, alpha=0.8, lw=0, zorder=5)
            if data["significant"][s["id"]][ci]:
                ax.text(x, 0.835, "*", ha="center", va="center", fontsize=13, fontweight="bold", color=TEXT)
    ax.axhline(0.5, color=MUTED, lw=1, ls=(0, (4, 3)), zorder=1)
    ax.text(len(classifiers) - 0.5, 0.5, " chance", ha="left", va="center", fontsize=9, color=MUTED)
    ax.set_xlim(-0.55, len(classifiers) - 0.45)
    ax.set_ylim(0.05, 0.86)
    ax.set_xticks(range(len(classifiers)))
    ax.set_xticklabels([c["short"].replace(" + ", " +\n") for c in classifiers], color=TEXT, fontsize=9)
    ax.set_yticks(np.arange(0.1, 0.81, 0.1))
    ax.set_yticklabels([f"{t:.1f}" for t in np.arange(0.1, 0.81, 0.1)])
    ax.tick_params(axis="y", colors=MUTED, labelsize=9, length=0)
    ax.tick_params(axis="x", length=0, pad=6)
    ax.set_ylabel("AUC", color=MUTED, fontsize=10)
    for side in ax.spines:
        ax.spines[side].set_visible(False)
    ax.grid(axis="y", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    handles = [plt.Line2D([], [], ls="none", marker="o", ms=7, color=COLOUR[s["id"]]) for s in schemes]
    ax.legend(handles, [s["label"] for s in schemes], loc="lower left", bbox_to_anchor=(0, 1.0), ncol=3,
              frameon=False, fontsize=9, labelcolor=TEXT, handletextpad=0.3, columnspacing=1.6, borderaxespad=0.2)
    return fig


def main(src=SRC, out=OUT):
    fig = draw(json.loads(Path(src).read_text()))
    fig.savefig(out, **SAVE)
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--src", default=str(SRC))
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    main(a.src, a.out)
