"""E1L - label surgery: does a cleaner 50-class taxonomy raise macro-F1?

The 50 classes from Derm1M are not 50 diseases:
  - onychomycosis is a FUNGAL INFECTION sitting in the non-contagious list
  - allergic contact dermatitis / contact dermatitis / dermatitis / eczema are one family
  - seborrheic keratoses and irritated SK are one family
  - bullous disease and bullous pemphigoid are one family
  - proliferations, systemic disease, cyst, vascular, ulcer, nail disease, keratosis
    are buckets, not diagnoses

This script re-labels the sealed split into a cleaner taxonomy, retrains the same
image-only probe on cls12, and reports macro-F1 against a FAIR baseline: the
restricted original labels on the SAME retained rows.

    python e1_labelmap.py --feat E:\\SkinShield\\e1 --split E:\\SkinShield\\e0\\split_3way.csv \
        --manifest E:\\SkinShield\\manifest.csv
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


DROP = {
    "proliferations", "systemic disease", "cyst", "vascular", "ulcer",
    "nail disease", "keratosis", "onychomycosis",
}

MERGE = {
    "allergic contact dermatitis": "dermatitis / eczema",
    "contact dermatitis": "dermatitis / eczema",
    "dermatitis": "dermatitis / eczema",
    "eczema": "dermatitis / eczema",
    "seborrheic keratoses": "seborrheic keratosis",
    'irritated seborrheic keratosis (from "sk/isk")': "seborrheic keratosis",
    "bullous pemphigoid": "bullous disease",
}


def mapped(c):
    if c in DROP:
        return None
    return MERGE.get(c, c)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_3way.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--C", type=float, default=3.0)
    args = ap.parse_args()

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    spl = pd.read_csv(args.split)
    m = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(m).values

    man = pd.read_csv(args.manifest, low_memory=False)
    cls_col = "condition" if "condition" in man.columns else "disease_label"
    meta = man[["filename", cls_col]].drop_duplicates("filename")
    meta = idx[["filename"]].merge(meta, on="filename", how="left")
    orig = meta[cls_col].astype(str).values

    keep = np.array([mapped(c) is not None for c in orig])
    print("[e1l] rows kept %d of %d (dropped %d)" % (keep.sum(), len(orig), (~keep).sum()))

    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])[keep]
    y_orig = orig[keep]
    y_new = np.array([mapped(c) for c in y_orig])
    sp = split[keep]

    tr, te = sp == "train", sp == "test"
    print("[e1l] train %d  test %d" % (tr.sum(), te.sum()))

    def fit_eval(labels, tag):
        classes = sorted(set(labels))
        c2i = {c: i for i, c in enumerate(classes)}
        y = np.array([c2i[c] for c in labels])
        clf = LogisticRegression(max_iter=3000, C=args.C, class_weight="balanced", n_jobs=-1)
        clf.fit(X[tr], y[tr])
        pred = clf.predict(X[te])
        acc = accuracy_score(y[te], pred)
        bal = balanced_accuracy_score(y[te], pred)
        f1 = f1_score(y[te], pred, average="macro", zero_division=0)
        print("  %-34s classes %2d  acc %.4f  bal %.4f  macro-F1 %.4f" % (tag, len(classes), acc, bal, f1))
        return {"classes": len(classes), "acc": round(float(acc), 4),
                "balanced": round(float(bal), 4), "macro_f1": round(float(f1), 4)}

    print("\n[e1l] same rows, same probe, only the label set changes:")
    base = fit_eval(y_orig, "original labels (restricted rows)")
    new = fit_eval(y_new, "cleaned / merged labels")
    print("\n[e1l] delta macro-F1: %+.4f" % (new["macro_f1"] - base["macro_f1"]))
    print("[e1l] classes: %d -> %d" % (base["classes"], new["classes"]))

    json.dump({"baseline_restricted": base, "cleaned": new,
               "delta_macro_f1": round(new["macro_f1"] - base["macro_f1"], 4),
               "dropped_classes": sorted(DROP), "merged": MERGE},
              open(os.path.join(args.feat, "labelmap_results.json"), "w"), indent=2)
    print("[e1l] wrote labelmap_results.json")


if __name__ == "__main__":
    main()
