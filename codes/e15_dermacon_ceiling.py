"""E15 - DermaCon-IN ceiling: can the DermLIP features separate the 20 shared
classes when the probe is trained on DermaCon-IN itself?

Uses the cached features from E14 (E:\\SkinShield\\dermacon\\dermacon_cls12.npy).
No image work.

Views:
  (1) 5-fold StratifiedGroupKFold by Subject_ID on all shared classes
  (2) official split: train on split == train, test on split == test
  (3) tone breakdown of the OOF predictions
  (4) side-by-side reference to the Derm1M-trained probe from E14

    python e15_dermacon_ceiling.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def mets(y, pred, K):
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
            "balanced": round(float(balanced_accuracy_score(y, pred)), 4),
            "macro_f1": round(float(f1_score(y, pred, average="macro",
                                             labels=list(range(K)), zero_division=0)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DermaCon-IN")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--min-n", type=int, default=15)
    ap.add_argument("--folds", type=int, default=5)
    args = ap.parse_args()

    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    F = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    if "Subject_ID" not in mp.columns:
        # e13 did not carry Subject_ID; take it from the raw metadata (Image_name -> Subject_ID)
        import glob
        hits = (glob.glob(os.path.join(args.root, "METADATA", "Skin_Metadata*.csv")) or
                glob.glob(os.path.join(args.root, "Skin_Metadata*.csv")))
        if not hits:
            raise SystemExit("Subject_ID not in dermacon_v2.csv and raw metadata not found under " + args.root)
        raw = pd.read_csv(hits[0], usecols=["Image_name", "Subject_ID"], low_memory=False)
        mp = mp.merge(raw.drop_duplicates("Image_name"), on="Image_name", how="left")
        print("[e15] Subject_ID read from", os.path.basename(hits[0]))
    cols = ["Image_name", "Subject_ID", "Fitzpatrick", "Monk_skin_tone", "split", "Disease_label"]
    d = od.merge(mp[cols].drop_duplicates("Image_name"), on="Image_name", how="left")
    if d["Subject_ID"].isna().any():
        print("[e15] WARNING: %d rows have no Subject_ID (grouped as their own)" % int(d["Subject_ID"].isna().sum()))
        d["Subject_ID"] = d["Subject_ID"].fillna("NA_" + d["Image_name"].astype(str))
    assert len(d) == len(F), "order/features length mismatch"
    vc = d["v2"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    keep = d["v2"].isin(shared).values
    d = d[keep].reset_index(drop=True)
    F = F[keep]
    K = len(shared)
    p2i = {c: i for i, c in enumerate(shared)}
    y = np.array([p2i[c] for c in d["v2"]])
    groups = d["Subject_ID"].astype(str).values
    print("[e15] rows %d  classes %d  subjects %d" % (len(d), K, len(set(groups))))
    print("[e15] subjects with >1 image: %d" % int((pd.Series(groups).value_counts() > 1).sum()))

    out = {"shared": shared, "n": int(len(d))}

    # ---- (1) 5-fold subject-grouped CV
    skf = StratifiedGroupKFold(n_splits=args.folds, shuffle=True, random_state=42)
    oof = np.full(len(y), -1, dtype=int)
    fold = []
    for k, (a, b) in enumerate(skf.split(F, y, groups)):
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(F[a], y[a])
        oof[b] = clf.predict(F[b])
        mm = mets(y[b], oof[b], K)
        fold.append(mm)
        print("  fold %d: n=%d acc %.4f balanced %.4f macro-F1 %.4f" % (
            k + 1, mm["n"], mm["acc"], mm["balanced"], mm["macro_f1"]))
    fs = np.array([[f["acc"], f["balanced"], f["macro_f1"]] for f in fold])
    out["group_cv"] = mets(y, oof, K)
    out["group_cv"].update({"fold_acc_mean": round(float(fs[:, 0].mean()), 4),
                            "fold_balanced_mean": round(float(fs[:, 1].mean()), 4),
                            "fold_macro_f1_mean": round(float(fs[:, 2].mean()), 4)})
    print("\n(1) DERMACON-TRAINED 5-FOLD SUBJECT-GROUPED OOF:")
    print("  n=%d acc %.4f balanced %.4f macro-F1 %.4f   (fold means: %.4f / %.4f / %.4f)" % (
        out["group_cv"]["n"], out["group_cv"]["acc"], out["group_cv"]["balanced"],
        out["group_cv"]["macro_f1"], fs[:, 0].mean(), fs[:, 1].mean(), fs[:, 2].mean()))

    cm = confusion_matrix(y, oof, labels=list(range(K)))
    rows = {}
    print("\n  per-class recall (OOF) and top wrong:")
    for c, i in p2i.items():
        msk = y == i
        rec = float((oof[msk] == i).mean()) if msk.sum() else float("nan")
        wrong = cm[i].copy()
        wrong[i] = 0
        tops = ["%s:%d" % (shared[j], int(wrong[j])) for j in np.argsort(-wrong)[:3] if wrong[j] > 0]
        rows[c] = {"n": int(msk.sum()), "recall": round(rec, 4), "top_wrong": "; ".join(tops)}
        print("  %-30s %5d %7.3f   %s" % (c, int(msk.sum()), rec, "; ".join(tops)))
    out["per_class_oof"] = rows

    # ---- (2) official split
    trm = d["split"].astype(str).eq("train").values
    tem = d["split"].astype(str).eq("test").values
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(F[trm], y[trm])
    pt = clf.predict(F[tem])
    out["official_split"] = mets(y[tem], pt, K)
    print("\n(2) OFFICIAL SPLIT (train %d -> test %d): acc %.4f balanced %.4f macro-F1 %.4f" % (
        int(trm.sum()), int(tem.sum()), out["official_split"]["acc"],
        out["official_split"]["balanced"], out["official_split"]["macro_f1"]))

    # ---- (3) tone breakdown (OOF)
    print("\n(3) TONE BREAKDOWN OF OOF PREDICTIONS:")
    tt = {}
    for col in ("Fitzpatrick", "Monk_skin_tone"):
        for g in sorted(d[col].astype(str).unique()):
            msk = (d[col].astype(str) == g).values
            if msk.sum() == 0:
                continue
            tt["%s=%s" % (col, g)] = mets(y[msk], oof[msk], K)
            print("  %-22s n=%4d acc %.4f balanced %.4f macro-F1 %.4f" % (
                col + "=" + g, tt["%s=%s" % (col, g)]["n"], tt["%s=%s" % (col, g)]["acc"],
                tt["%s=%s" % (col, g)]["balanced"], tt["%s=%s" % (col, g)]["macro_f1"]))
    out["tone_oof"] = tt

    # ---- (4) reference to E14
    p14 = os.path.join(args.out, "e14_results.json")
    if os.path.exists(p14):
        e = json.load(open(p14))
        m = e.get("dermacon", {})
        print("\n(4) REFERENCE - Derm1M-trained probe on this set (E14): acc %.4f balanced %.4f macro-F1 %.4f" % (
            m.get("acc", float("nan")), m.get("balanced", float("nan")), m.get("macro_f1", float("nan"))))

    json.dump(out, open(os.path.join(args.out, "e15_results.json"), "w"), indent=2)
    print("\n[e15] wrote e15_results.json")


if __name__ == "__main__":
    main()
