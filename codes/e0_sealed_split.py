"""E0 - build a sealed, cluster-grouped test split for SkinShield stage 2.

Problem it fixes: the current split (train_test_split without groups) puts video
frames and same-source images from the same lesion on both sides of the split.
Curie's recon measured 16.7% of test rows with a near-identical sibling in train.

This script:
  1. rebuilds the same 50-class subset (top-50 non-infectious by count, cap 2000)
  2. derives a cluster key per row: source + video stem (video frames share one)
  3. splits 80/20 on CLUSTERS, stratified by class, so no cluster straddles
  4. writes split_sealed.csv, the test id list, and its sha256
  5. prints the straddle count for the OLD split vs the NEW one, plus per-class test counts

Run on the college PC:
    python e0_sealed_split.py --manifest E:\\SkinShield\\manifest.csv --out E:\\SkinShield\\e0

Nothing is overwritten. Existing files are untouched; new files go in --out.
"""
import argparse
import hashlib
import json
import os
import re
import sys

import numpy as np
import pandas as pd


def pick_class_column(df):
    for c in ("condition", "disease_label", "hierarchical_disease_label", "label"):
        if c in df.columns:
            return c
    raise SystemExit("no class column found; columns are: " + ", ".join(df.columns))


def video_stem(filename):
    """Frames from one video share a stem: name_frame_<n>_<m>.jpg -> name."""
    base = os.path.basename(str(filename))
    stem = os.path.splitext(base)[0]
    stem = re.sub(r"_frame_\d+.*$", "", stem)
    stem = re.sub(r"[-_](copy|edited|final)$", "", stem, flags=re.I)
    return stem


def build(df, class_col, cap, top_k):
    d = df.copy()
    d[class_col] = d[class_col].astype(str)
    # drop the "no definitive diagnosis" bucket if present
    d = d[~d[class_col].str.lower().str.contains("no definitive diagnosis", na=False)]
    counts = d[class_col].value_counts()
    classes = list(counts.head(top_k).index)
    d = d[d[class_col].isin(classes)]
    # deterministic cap per class: random sample, not file order
    d = (d.sample(frac=1.0, random_state=42)
           .groupby(class_col, group_keys=False)
           .head(cap)
           .sort_index())
    src = d["source"].astype(str) if "source" in d.columns else pd.Series(["na"] * len(d), index=d.index)
    d["cluster"] = src + "|" + d["filename"].map(video_stem)
    return d.reset_index(drop=True)


def grouped_split(d, class_col, test_frac, seed):
    """Split CLUSTERS (not rows), stratified by the majority class of each cluster.

    Greedy per class: walk a random order of that class's clusters and take them
    into test until the target row count is reached, then stop. This undershoots
    by at most one cluster instead of overshooting, and no cluster can straddle.
    """
    rng = np.random.RandomState(seed)
    sizes = d.groupby("cluster").size()
    maj = (d.groupby(["cluster", class_col]).size().reset_index(name="n")
             .sort_values("n").drop_duplicates("cluster", keep="last")
             .set_index("cluster")[class_col])
    assign = {c: "train" for c in sizes.index}

    for cls in d[class_col].unique():
        clusters = np.array(maj.index[maj == cls].astype(str), dtype=object)
        if clusters.size == 0:
            continue
        rng.shuffle(clusters)
        target = int(round(d.loc[d[class_col] == cls].shape[0] * test_frac))
        running = 0
        for c in clusters:
            if running >= target:
                break
            assign[c] = "test"
            running += int(sizes.get(c, 0))

    d = d.copy()
    d["split"] = d["cluster"].map(assign).fillna("train")
    return d


def straddle_count(d):
    """Rows in test whose cluster also appears in train."""
    tr = set(d.loc[d.split == "train", "cluster"])
    te = d.loc[d.split == "test", "cluster"]
    return int(te.isin(tr).sum())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True)
    ap.add_argument("--out", default="e0")
    ap.add_argument("--cap", type=int, default=2000)
    ap.add_argument("--top-k", type=int, default=50)
    ap.add_argument("--test-frac", type=float, default=0.2)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--old-split-csv", default="", help="optional: csv with filename,split to compare")
    args = ap.parse_args()

    if not os.path.exists(args.manifest):
        sys.exit("manifest not found: " + args.manifest)
    os.makedirs(args.out, exist_ok=True)

    print("[e0] reading", args.manifest)
    df = pd.read_csv(args.manifest, low_memory=False)
    print("[e0] rows in manifest:", len(df))
    class_col = pick_class_column(df)
    print("[e0] class column:", class_col)

    d = build(df, class_col, args.cap, args.top_k)
    print("[e0] stage-2 subset:", len(d), "rows,", d[class_col].nunique(), "classes")
    print("[e0] clusters:", d["cluster"].nunique())

    # what the OLD ungrouped split would look like, for comparison
    rng = np.random.RandomState(args.seed)
    old = d.copy()
    old["split"] = "train"
    for cls, grp in old.groupby(class_col):
        idx = np.array(grp.index.to_numpy(), copy=True)
        rng.shuffle(idx)
        n_test = int(round(len(idx) * args.test_frac))
        old.loc[idx[:n_test], "split"] = "test"
    old_straddle = straddle_count(old)

    new = grouped_split(d, class_col, args.test_frac, args.seed)
    new_straddle = straddle_count(new)

    print()
    print("=" * 66)
    print("rows in test        old %d   new %d" % ((old.split == "test").sum(), (new.split == "test").sum()))
    print("straddling rows     old %d   new %d" % (old_straddle, new_straddle))
    print("straddle share      old %.1f%%  new %.1f%%" % (100 * old_straddle / max(1, (old.split == "test").sum()),
                                                         100 * new_straddle / max(1, (new.split == "test").sum())))
    print("=" * 66)
    print()

    per_class = (new[new.split == "test"].groupby(class_col).size()
                 .sort_values(ascending=False))
    print("[e0] test rows per class: min %d  median %d  max %d" %
          (per_class.min(), int(per_class.median()), per_class.max()))

    out_csv = os.path.join(args.out, "split_sealed.csv")
    keep = ["filename", class_col, "source", "cluster", "split"]
    keep = [c for c in keep if c in new.columns]
    new[keep].to_csv(out_csv, index=False)
    print("[e0] wrote", out_csv)

    test_ids = sorted(new.loc[new.split == "test", "filename"].astype(str).tolist())
    ids_path = os.path.join(args.out, "test_ids.txt")
    with open(ids_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(test_ids) + "\n")
    digest = hashlib.sha256("\n".join(test_ids).encode("utf-8")).hexdigest()
    meta = {
        "manifest": os.path.abspath(args.manifest),
        "class_column": class_col,
        "rows": int(len(new)),
        "classes": int(new[class_col].nunique()),
        "clusters": int(new["cluster"].nunique()),
        "test_rows": int((new.split == "test").sum()),
        "train_rows": int((new.split == "train").sum()),
        "straddle_rows_old": old_straddle,
        "straddle_rows_new": new_straddle,
        "test_ids_sha256": digest,
        "seed": args.seed,
        "cap_per_class": args.cap,
        "test_fraction": args.test_frac,
    }
    with open(os.path.join(args.out, "split_manifest.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)
    print("[e0] test id sha256:", digest)
    print("[e0] wrote", os.path.join(args.out, "split_manifest.json"))
    print()
    print("Next: re-score the frozen image features on THIS split (E0b) and compare with 0.4404.")


if __name__ == "__main__":
    main()
