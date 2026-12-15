"""E1 - top-k accuracy of the IMAGE-ONLY model on the sealed split.

Fits the same probe as variant A (cls12, C=3.0, class-balanced) and reports
top-1, top-3 and top-5 accuracy of the ranked list the device would show.

    python e1_topk.py --feat E:\\SkinShield\\e1 --split E:\\SkinShield\\e0\\split_sealed.csv \
        --manifest E:\\SkinShield\\manifest.csv
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--C", type=float, default=3.0)
    ap.add_argument("--variant", default="cls12_proj")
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
    y_str = meta[cls_col].astype(str).values
    classes = sorted(set(y_str))
    c2i = {c: i for i, c in enumerate(classes)}
    y = np.array([c2i[c] for c in y_str])

    X = l2(np.load(os.path.join(args.feat, args.variant + ".npy")).astype(np.float32)[:n])
    tr, te = split == "train", split == "test"
    print("[topk] train %d  test %d  classes %d  feature %s" % (tr.sum(), te.sum(), len(classes), args.variant))

    clf = LogisticRegression(max_iter=3000, C=args.C, class_weight="balanced")
    clf.fit(X[tr], y[tr])
    prob = clf.predict_proba(X[te])
    order = np.argsort(-prob, axis=1)
    yt = y[te]

    res = {}
    for k in (1, 2, 3, 5, 10):
        hit = np.array([yt[i] in order[i, :k] for i in range(len(yt))])
        res["top%d" % k] = round(float(hit.mean()), 4)
        if k in (1, 3, 5):
            # class-balanced (macro) version: average per-class hit rate
            per = [hit[yt == c].mean() for c in range(len(classes)) if (yt == c).sum()]
            res["top%d_macro" % k] = round(float(np.mean(per)), 4)

    print("\n================ IMAGE-ONLY, sealed test, %d classes ================" % len(classes))
    print(" top-1 accuracy      %.4f   (macro %.4f)" % (res["top1"], res["top1_macro"]))
    print(" top-3 accuracy      %.4f   (macro %.4f)" % (res["top3"], res["top3_macro"]))
    print(" top-5 accuracy      %.4f   (macro %.4f)" % (res["top5"], res["top5_macro"]))
    print(" top-10 accuracy     %.4f" % res["top10"])
    print(" random: top-1 %.4f  top-3 %.4f  top-5 %.4f" %
          (1.0 / len(classes), 3.0 / len(classes), 5.0 / len(classes)))
    print("=====================================================================")

    rows = []
    for i, c in enumerate(classes):
        msk = yt == i
        if msk.sum():
            in5 = np.array([i in order[j, :5] for j in np.where(msk)[0]])
            in1 = order[np.where(msk)[0], 0] == i
            rows.append({"condition": c, "test_n": int(msk.sum()),
                         "top1_recall": round(float(in1.mean()), 4),
                         "top5_recall": round(float(in5.mean()), 4)})
    pd.DataFrame(rows).sort_values("top5_recall").to_csv(os.path.join(args.feat, "per_class_topk.csv"), index=False)
    json.dump(res, open(os.path.join(args.feat, "topk_results.json"), "w"), indent=2)
    print("\n[e1] wrote topk_results.json and per_class_topk.csv (sorted worst first)")
    worst = pd.DataFrame(rows).sort_values("top5_recall").head(5)
    print("\nworst five classes by top-5 recall:")
    print(worst.to_string(index=False))


if __name__ == "__main__":
    main()
