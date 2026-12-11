"""Draw the generalisation figure for the landing page.

Writes assets/images/figures/fig-generalisation-ranges.png: for each way of
testing the OCD classifiers in Bruin et al. (2020), Translational Psychiatry,
a bar spanning the lowest to highest mean AUC across the ten algorithms, as
printed in the paper's Results. Teal: tested on the same sites the models were
built on; amber: tested on sites the model never saw (leave-one-site-out). Dashed line: chance.

The bars span the ten algorithms' means; they are not confidence intervals and
do not show the spread across folds. With the per-algorithm values from the
paper's Table S2 in a CSV (columns: scheme, algorithm, auc), pass --table to
draw one dot per algorithm on each row instead of a bar.

    pip install matplotlib pandas
    python scripts/plot_generalisation.py
    python scripts/plot_generalisation.py --table results/table_s2.csv
"""
import argparse
from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "images" / "figures" / "fig-generalisation-ranges.png"

# (row label, scheme key, lowest mean AUC, highest mean AUC), from the Results.
ROWS = [
    ("Tested on the same sites,\nequal folds", "fixed", 0.57, 0.62),
    ("Tested on the same sites,\nvarying folds", "varying", 0.56, 0.62),
    ("Tested on sites\nthe model never saw", "loso", 0.51, 0.54),
]
TEAL, AMBER, MUTED, GRID, TEXT = "#3fd0c9", "#f0a848", "#8a97ab", "#2b3446", "#d7dee8"


def main(table=None, out=OUT):
    per_algo = None
    if table:
        import pandas as pd
        per_algo = pd.read_csv(table)
    fig, ax = plt.subplots(figsize=(6.4, 2.7))
    fig.patch.set_alpha(0)
    ax.set_facecolor((0, 0, 0, 0))
    for i, (label, key, lo, hi) in enumerate(ROWS):
        y = len(ROWS) - 1 - i
        col = AMBER if key == "loso" else TEAL
        if per_algo is not None:
            vals = per_algo.loc[per_algo["scheme"] == key, "auc"].to_numpy()
            ax.scatter(vals, [y] * len(vals), s=42, color=col, alpha=0.9, zorder=3)
            lo, hi = vals.min(), vals.max()
        else:
            ax.add_patch(FancyBboxPatch((lo, y - 0.16), hi - lo, 0.32, boxstyle="round,pad=0,rounding_size=0.012",
                                        fc=col, ec="none", alpha=0.9, mutation_aspect=8))
        # a patch of page colour behind each value, so the chance line passes behind it
        label_bg = dict(fc="#151a24", ec="none", pad=1.5)
        ax.text(lo - 0.004, y, f"{lo:.2f}", ha="right", va="center", fontsize=10, color=col, bbox=label_bg, zorder=4)
        ax.text(hi + 0.004, y, f"{hi:.2f}", ha="left", va="center", fontsize=10, color=col, bbox=label_bg, zorder=4)
    ax.axvline(0.5, color=MUTED, lw=1, ls=(0, (4, 4)))
    ax.text(0.5, len(ROWS) - 0.35, "chance", ha="center", va="bottom", fontsize=9, color=MUTED)
    ax.set_yticks(range(len(ROWS)))
    ax.set_yticklabels([r[0] for r in ROWS][::-1], color=TEXT, fontsize=10)
    ax.set_xlim(0.45, 0.70)
    ax.set_ylim(-0.6, len(ROWS) - 0.2)
    ax.set_xticks([0.45, 0.5, 0.55, 0.6, 0.65, 0.7])
    ax.tick_params(axis="x", colors=MUTED, labelsize=9)
    ax.tick_params(axis="y", length=0)
    ax.set_xlabel("Accuracy (AUC) of telling OCD from controls", color=MUTED, fontsize=10)
    for side in ("top", "right", "left"):
        ax.spines[side].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.grid(axis="x", color=GRID, lw=0.6)
    ax.set_axisbelow(True)
    fig.savefig(out, transparent=True, dpi=300, bbox_inches="tight")
    plt.close(fig)
    print("wrote", out)


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--table", help="CSV with columns scheme (fixed, varying, loso), algorithm, auc")
    ap.add_argument("--out", default=str(OUT))
    a = ap.parse_args()
    main(a.table, a.out)
