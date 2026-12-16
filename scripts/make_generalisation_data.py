"""Write the data for the interactive generalisation figure.

Reads the cross-validation results of Bruin et al. (2020), Translational
Psychiatry (https://doi.org/10.1038/s41398-020-01013-y; code:
https://github.com/WillemB2104/Bruin-2020-TP) and writes
assets/data/generalisation-folds.json, which assets/js/generalisation-plot.js
draws.

Nine classifiers come from `performance_metrics.npz` files written by
run_between_site_clf.py: `metrics` has shape (classifier, metric, outer fold)
in the order of CLF_LABELS. The neural network's fold AUCs come from a text
file with one list per CV scheme (AUC_FOLDS.txt). The figure uses the
combined sample (OCD vs controls, all ages, N = 3,857):

    python scripts/make_generalisation_data.py \
        --fixed   SJR6VNZ.NPZ    # site-stratified, 10 folds of fixed size
        --varying S9AZ5VX.NPZ    # site-stratified, folds sized like the sites
        --loso    LAHPK40.NPZ    # leave one site out
        --nn      AUC_FOLDS.txt

The classifier means match Supplementary Table S2. Which classifiers were
above chance (Mann-Whitney U on the AUC, Bonferroni-corrected for 10
classifiers x 3 schemes) is taken from the asterisks in Table S2: with fixed
fold sizes all except PCA + SVM, PCA + LR and NN; otherwise none.

Needs: pip install numpy
"""
import argparse
import ast
import json
import re
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "assets" / "data" / "generalisation-folds.json"

CLASSIFIERS = [  # (id, label as in the paper's Figure 1, full name); CLF_LABELS order, then NN
    ("svm", "SVM", "Linear SVM"), ("pca_svm", "PCA + SVM", "PCA + linear SVM"),
    ("rbf_svm", "RBF-SVM", "RBF SVM"), ("pca_rbf_svm", "PCA + RBF-SVM", "PCA + RBF SVM"),
    ("log", "LR", "Logistic regression"), ("pca_log", "PCA + LR", "PCA + logistic regression"),
    ("xgboost", "XGB", "XGBoost"), ("brfc", "RFC", "Random forest"),
    ("gpc", "GPC", "Gaussian process"), ("nn", "NN", "Neural network"),
]
SCHEMES = [  # (id, label, block name in the NN text file)
    ("fixed", "Site-stratified, fixed fold size", "StratifiedKFoldByGroups"),
    ("varying", "Site-stratified, varying fold size", "StratifiedKFoldMixedSizes"),
    ("loso", "Leave one site out", "LeaveOneGroupOut"),
]
SIGNIFICANT_FIXED = {"svm", "rbf_svm", "pca_rbf_svm", "log", "xgboost", "brfc", "gpc"}  # Table S2


def npz_aucs(path):
    z = np.load(path)
    labels = [str(l) for l in z["metrics_labels"]]
    auc = z["metrics"][:, labels.index("AUC"), :]
    if auc.shape[0] != 9:
        raise SystemExit(f"{path}: expected 9 classifiers, found {auc.shape[0]}")
    return auc


def nn_aucs(path):
    """Fold AUCs of the combined sample (age_group: None) from the NN text file."""
    text = Path(path).read_text()
    block = next(b for b in re.split(r"(?=y_label:)", text) if "age_group: None" in b)
    out = {}
    for sid, _, name in SCHEMES:
        m = re.search(name + r"\s*\n(\[.*?\])", block, re.S)
        out[sid] = ast.literal_eval(m.group(1))
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for sid, _, _ in SCHEMES:
        ap.add_argument(f"--{sid}", required=True)
    ap.add_argument("--nn", required=True)
    ap.add_argument("--out", default=str(OUT))
    args = ap.parse_args()
    nn = nn_aucs(args.nn)
    data = {
        "source": "Bruin et al. (2020), Translational Psychiatry, doi:10.1038/s41398-020-01013-y",
        "sample": "OCD vs controls, combined sample, N = 3,857",
        "classifiers": [{"id": c, "short": s, "label": l} for c, s, l in CLASSIFIERS],
        "schemes": [{"id": sid, "label": label} for sid, label, _ in SCHEMES],
        "auc": {}, "significant": {},
    }
    for sid, _, _ in SCHEMES:
        auc = npz_aucs(getattr(args, sid))
        data["auc"][sid] = [np.round(row, 4).tolist() for row in auc] + [np.round(nn[sid], 4).tolist()]
        data["significant"][sid] = [sid == "fixed" and c in SIGNIFICANT_FIXED for c, _, _ in CLASSIFIERS]
    Path(args.out).write_text(json.dumps(data, separators=(",", ":")))
    print("wrote", args.out)
