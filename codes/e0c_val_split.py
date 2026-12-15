"""E0c - make a frozen three-way split (train / val / test) from the sealed split.

The sealed split (E0) already guarantees: all 50 classes in train and test, and
no source/video cluster on both sides. What it does not give is a declared
VALIDATION set; e1_train.py carves one on the fly. This script freezes it.

Rule: the test set is NEVER touched. Validation is taken only from the train
side, by cluster, stratified by class, so:
    - every class appears in train, val and test
    - no cluster spans any two splits
    - the test set is byte-identical to E0 (same filenames, same sha)

Usage:
    python e0c_val_split.py --split E:\\SkinShield\\e0\\split_sealed.csv \
        --out E:\\SkinShield\\e0\\split_3way.csv --val-frac 0.125
"""
import argparse
import hashlib
import os

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\e0\split_3way.csv")
    ap.add_argument("--val-frac", type=float, default=0.125, help="fraction of the TRAIN rows moved to val")
    ap.add_argument("--seed", type=int, default=7)
    args = ap.parse_args()

    d = pd.read_csv(args.split)
    need = {"filename", "condition", "cluster", "split"}
    if not need.issubset(d.columns):
        raise SystemExit("split csv needs columns: " + ", ".join(sorted(need)))

    rng = np.random.RandomState(args.seed)
    d["split3"] = d["split"].astype(str)
    train = d[d["split"] == "train"]
    sizes = train.groupby("cluster").size()
    maj = (train.groupby(["cluster", "condition"]).size().reset_index(name="n")
                .sort_values("n").drop_duplicates("cluster", keep="last")
                .set_index("cluster")["condition"])

    for cls in train["condition"].unique():
        clusters = np.array(maj.index[maj == cls].astype(str), dtype=object)
        rng.shuffle(clusters)
        target = int(round(train.loc[train["condition"] == cls].shape[0] * args.val_frac))
        running = 0
        for c in clusters:
            if running >= target:
                break
            if sizes.get(c, 0) > 400:          # never move a huge cluster; keeps counts sane
                continue
            d.loc[d["cluster"] == c, "split3"] = "val"
            running += int(sizes.get(c, 0))

    out = d[["filename", "condition", "source", "cluster"]].copy()
    out["split"] = d["split3"].values
    out.to_csv(args.out, index=False)

    t = out[out["split"] == "test"]
    v = out[out["split"] == "val"]
    tr = out[out["split"] == "train"]
    print("[e0c] train %d   val %d   test %d" % (len(tr), len(v), len(t)))
    for nm, df in (("train", tr), ("val", v), ("test", t)):
        c = df["condition"].value_counts()
        print("  %-5s classes present: %d/50   min %d  median %d  max %d" %
              (nm, len(c), c.min(), int(c.median()), c.max()))
    missing = sorted(set(out["condition"]) - set(v["condition"]))
    if missing:
        print("[e0c] WARNING classes with no val rows:", missing)

    # cluster disjointness check
    sets = {k: set(out.loc[out["split"] == k, "cluster"]) for k in ("train", "val", "test")}
    print("[e0c] cluster overlap  train&val %d  train&test %d  val&test %d" %
          (len(sets["train"] & sets["val"]), len(sets["train"] & sets["test"]),
           len(sets["val"] & sets["test"])))

    # the test set must be identical to the sealed one
    a = sorted(d.loc[d["split"] == "test", "filename"].astype(str))
    b = sorted(out.loc[out["split"] == "test", "filename"].astype(str))
    print("[e0c] test set unchanged:", a == b,
          "sha256", hashlib.sha256("\n".join(b).encode()).hexdigest()[:16])
    print("[e0c] wrote", args.out)


if __name__ == "__main__":
    main()
