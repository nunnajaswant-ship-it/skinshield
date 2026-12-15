"""E9 - test the SK hypothesis on cached features: does our SK class fail because
52% of it is 'irritated seborrheic keratosis (from "sk/isk")'?

E8 showed:
  - our SK train rows = 1,453 'seborrheic keratoses' + 1,555 irritated SK
  - MILK SK centroid is nearer our BCC/SCC centroid (0.89) than our SK centroid (0.81)
  - SK recall stays 0.000 at every C and class weighting

Protocol: same sealed split, same DermLIP features, same cached MILK features.
Variants (probe trained on our rows only, scored on MILK clinical close-ups):
  A  baseline: SK = all 3,008 rows (1,453 clean + 1,555 irritated)
  B  SK = clean rows only, irritated rows dropped from training
  C  8-class: clean SK and irritated SK are separate classes; MILK SK maps to clean SK
  D  B with C=10

    python e9_sk_probe_test.py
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


ISK = 'irritated seborrheic keratosis (from "sk/isk")'
SK = "seborrheic keratosis"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\e6")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    raw = meta["condition"].astype(str).values
    lab = [LV2.map_label(c) for c in raw]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep

    F = l2(np.load(os.path.join(args.out, "milk_cls12.npy")).astype(np.float32))
    od = pd.read_csv(os.path.join(args.out, "milk_order.csv"))
    present = sorted(od["ours"].unique())
    p2i = {c: i for i, c in enumerate(present)}
    sk_i = p2i[SK]
    mel_i = p2i["melanoma"]
    y_m = np.array([p2i[c] for c in od["ours"]])

    tr7 = tr & np.isin(y2, present)
    te7 = te & np.isin(y2, present)
    yte = np.array([p2i[c] for c in y2[te7]])
    isk = raw == ISK

    print("[e9] our 7-class train rows %d (SK clean %d, SK irritated %d)" %
          (int(tr7.sum()), int((tr7 & (y2 == SK) & ~isk).sum()), int((tr7 & (y2 == SK) & isk).sum())))

    def run(tag, mask, ylab, classes, C=3.0, cw="balanced"):
        clf = LogisticRegression(max_iter=3000, C=C, class_weight=cw)
        clf.fit(X[mask], ylab)
        po = clf.predict(X[te7])
        pm = clf.predict(F)
        ob = balanced_accuracy_score(yte, po)
        ma = accuracy_score(y_m, pm)
        mb = balanced_accuracy_score(y_m, pm)
        mf = f1_score(y_m, pm, average="macro", labels=list(range(len(present))), zero_division=0)
        sk_rec = float((pm[y_m == sk_i] == sk_i).mean())
        mel_rec = float((pm[y_m == mel_i] == mel_i).mean())
        sk_pred = int((pm == sk_i).sum())
        print("  %-46s n=%5d | in_dom_bal %.4f | MILK acc %.4f bal %.4f f1 %.4f | SK_rec %.3f (SK pred %4d) | MEL_rec %.3f" %
              (tag, int(mask.sum()), ob, ma, mb, mf, sk_rec, sk_pred, mel_rec))
        pred_counts = {present[i]: int((pm == i).sum()) for i in range(len(present))}
        extra = {int(i): int((pm == i).sum()) for i in clf.classes_ if i >= len(present)}
        if extra:
            pred_counts["other_class_ids"] = extra
        return {"n_train": int(mask.sum()), "in_domain_balanced": round(float(ob), 4),
                "milk_acc": round(float(ma), 4), "milk_balanced": round(float(mb), 4),
                "milk_macro_f1": round(float(mf), 4), "sk_recall": round(sk_rec, 4),
                "sk_pred_n": sk_pred, "melanoma_recall": round(mel_rec, 4),
                "milk_pred_counts": pred_counts}

    ytr7 = np.array([p2i[c] for c in y2[tr7]])
    out = {}

    print("\nvariants (same features, same MILK test set):")
    out["A_baseline"] = run("A baseline SK=all 3,008", tr7, ytr7, present, C=3.0)

    mB = tr7 & ~isk
    yB = np.array([p2i[c] for c in y2[mB]])
    out["B_clean_sk_only"] = run("B drop irritated SK from training", mB, yB, present, C=3.0)

    # C: 8 classes - irritated SK becomes its own class id 7
    mC = tr7
    yC = ytr7.copy()
    yC[isk[tr7]] = len(present)
    c8 = list(present) + ["irritated seborrheic keratosis"]
    out["C_8class_isk_separate"] = run("C 8-class: irritated SK separate", mC, yC, c8, C=3.0)

    out["D_clean_sk_C10"] = run("D B with C=10", mB, yB, present, C=10.0)

    json.dump(out, open(os.path.join(args.out, "e9_results.json"), "w"), indent=2)
    print("\n[e9] wrote e9_results.json")


if __name__ == "__main__":
    main()
