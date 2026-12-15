"""E8 - why do SK and melanoma fail on MILK while the rest transfers?

Uses the E6 cache (E:\\SkinShield\\e6\\milk_cls12.npy). No image work. Three blocks:

  (1) composition of our training rows for the 7 classes: raw label variants,
      source, and how often the caption mentions dermoscopy (domain proxy)
  (2) centroid cross-similarity: MILK class means vs our train class centroids
      (does MILK SK sit nearest to our SCC/BCC centroid?)
  (3) probe sweep: C and class weighting -> in-domain vs MILK balanced accuracy,
      SK recall, melanoma recall. Tests whether 0 SK predictions is just a
      regularisation / class-weight artefact.

    python e8_diagnose_failures.py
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
    m = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(m).values

    man = pd.read_csv(args.manifest, low_memory=False)
    cols = ["filename", "condition"]
    for c in ("source", "caption", "truncated_caption"):
        if c in man.columns:
            cols.append(c)
    meta = idx[["filename"]].merge(man[cols].drop_duplicates("filename"), on="filename", how="left")
    lab = [LV2.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep

    F = l2(np.load(os.path.join(args.out, "milk_cls12.npy")).astype(np.float32))
    od = pd.read_csv(os.path.join(args.out, "milk_order.csv"))
    present = sorted(od["ours"].unique())
    p2i = {c: i for i, c in enumerate(present)}
    y_m = np.array([p2i[c] for c in od["ours"]])

    tr7 = tr & np.isin(y2, present)
    te7 = te & np.isin(y2, present)
    ytr7 = np.array([p2i[c] for c in y2[tr7]])
    yte7 = np.array([p2i[c] for c in y2[te7]])

    capcol = "caption" if "caption" in meta.columns else (
        "truncated_caption" if "truncated_caption" in meta.columns else None)

    # ---- (1) composition of our training rows
    print("=" * 78)
    print("(1) OUR TRAINING ROWS FOR THE 7 CLASSES: label variants / source / dermoscopy-word share")
    print("=" * 78)
    comp = {}
    for c in present:
        msk = tr & (y2 == c)
        raw = meta.loc[msk, "condition"].astype(str).value_counts().head(4).to_dict()
        src = (meta.loc[msk, "source"].astype(str).value_counts().head(4).to_dict()
               if "source" in meta.columns else {})
        dw = (float(meta.loc[msk, capcol].astype(str).str.lower()
                    .str.contains("dermoscop").mean()) if capcol else None)
        comp[c] = {"n": int(msk.sum()), "raw": raw, "source": src, "dermoscopy_word_share": dw}
        print("\n%s  n=%d  dermoscopy-word=%.3f" % (c, int(msk.sum()), dw if dw is not None else -1))
        print("   raw labels :", raw)
        print("   sources    :", src)

    # ---- (2) centroid cross-similarity
    print("\n" + "=" * 78)
    print("(2) CENTROID CROSS-SIMILARITY: MILK class mean -> our train centroid (cosine)")
    print("=" * 78)
    Cours = np.stack([l2(X[tr & (y2 == c)].mean(0, keepdims=True))[0] for c in present])
    Cm = np.stack([l2(F[y_m == i].mean(0, keepdims=True))[0] for i in range(len(present))])
    S = Cm @ Cours.T
    df = pd.DataFrame(np.round(S, 2), index=["MILK:" + c for c in present],
                      columns=["ours:" + c for c in present])
    print(df.to_string())
    print("\nnearest our centroid for each MILK class:",
          {present[i]: present[int(S[i].argmax())] for i in range(len(present))})

    # ---- (3) probe sweep
    print("\n" + "=" * 78)
    print("(3) PROBE SWEEP (train on our 7-class rows, evaluate in-domain and MILK)")
    print("=" * 78)
    print("  %6s %10s | %8s | %8s %8s %8s | %6s %6s" %
          ("C", "class_wt", "ours_bal", "milk_acc", "milk_bal", "milk_f1", "SK_rec", "MEL_rec"))
    rows = []
    for cw in ("balanced", None):
        for C in (0.3, 1.0, 3.0, 10.0):
            clf = LogisticRegression(max_iter=3000, C=C, class_weight=cw)
            clf.fit(X[tr7], ytr7)
            po = clf.predict(X[te7])
            pm = clf.predict(F)
            ob = balanced_accuracy_score(yte7, po)
            ma = accuracy_score(y_m, pm)
            mb = balanced_accuracy_score(y_m, pm)
            mf = f1_score(y_m, pm, average="macro", zero_division=0)
            sk = float((pm[y_m == p2i["seborrheic keratosis"]] ==
                        p2i["seborrheic keratosis"]).mean())
            mel = float((pm[y_m == p2i["melanoma"]] == p2i["melanoma"]).mean())
            print("  %6.2f %10s | %8.4f | %8.4f %8.4f %8.4f | %6.3f %6.3f" %
                  (C, str(cw), ob, ma, mb, mf, sk, mel))
            rows.append({"C": C, "class_weight": str(cw), "ours_balanced": round(float(ob), 4),
                         "milk_acc": round(float(ma), 4), "milk_balanced": round(float(mb), 4),
                         "milk_macro_f1": round(float(mf), 4),
                         "milk_sk_recall": round(sk, 4), "milk_melanoma_recall": round(mel, 4)})

    json.dump({"composition": comp, "centroid_similarity": df.round(3).to_dict(),
               "sweep": rows}, open(os.path.join(args.out, "e8_results.json"), "w"), indent=2)
    print("\n[e8] wrote e8_results.json")


if __name__ == "__main__":
    main()
