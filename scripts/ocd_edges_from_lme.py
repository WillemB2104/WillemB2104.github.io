"""Turn an LME_results.csv from the ENIGMA-OCD connectome study into labelled region pairs.

Each row of LME_results.csv (from 2_run_univariate_analyses_with_lme4.ipynb in
https://github.com/WillemB2104/Bruin-2023-MP) is one feature, i_feature, of the
ROI-to-ROI connectivity matrix: the lower triangle (np.tril, k=-1) of the
318 x 318 matrix whose regions are listed, in matrix order, in
scripts/data/bruin2023_roi_order.tsv. This script attaches the two regions
and their networks to every feature, keeps the significant ones, and writes
the CSV that plot_ocd_chord.py --edges reads.

    python scripts/ocd_edges_from_lme.py path/to/LME_results.csv

The default threshold is the one the paper's circle plots use:
FDR-corrected p < 0.05 / 24 (notebook 2: qFDR = 0.05 / N_comparisons, 12 * 2).

Needs: pip install numpy pandas
"""
import argparse
from pathlib import Path

import numpy as np
import pandas as pd

ORDER = Path(__file__).resolve().parent / "data" / "bruin2023_roi_order.tsv"
OUT = Path(__file__).resolve().parent / "data" / "ocd_fc_significant_pairs.csv"


def label_pairs(lme_path, order_path=ORDER):
    regions = pd.read_csv(order_path, sep="\t", comment="#")
    n = len(regions)
    lme = pd.read_csv(lme_path)
    if len(lme) != n * (n - 1) // 2:
        raise SystemExit(f"{lme_path} has {len(lme)} rows; a {n}-region matrix has {n * (n - 1) // 2} pairs")
    if not (lme.i_feature.values == np.arange(len(lme))).all():
        raise SystemExit("i_feature should run 0, 1, 2, ... in order")
    row, col = np.tril_indices(n, k=-1)      # the order notebook 2 unravels the matrix in
    return lme.assign(roi_a=regions.roi.values[row], roi_b=regions.roi.values[col],
                      network_a=regions.network.values[row], network_b=regions.network.values[col])


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("lme_results", help="LME_results.csv for ROI-to-ROI FC")
    ap.add_argument("--q", type=float, default=0.05 / 24, help="FDR threshold (default 0.05 / 24)")
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    pairs = label_pairs(args.lme_results)
    sig = pairs[pairs.p_FDR_corrected < args.q]
    cols = ["i_feature", "roi_a", "roi_b", "network_a", "network_b", "d", "t_value", "p_value",
            "p_FDR_corrected", "n_Diagnosis_1", "n_Diagnosis_0", "N_groups"]
    sig[cols].to_csv(args.out, index=False)
    print(f"{len(sig)} of {len(pairs)} pairs below FDR {args.q:.5f} "
          f"({int((sig.d < 0).sum())} lower in OCD, {int((sig.d > 0).sum())} higher); wrote {args.out}")
