"""E2a - build a stratified image subset to carry to the GPU machine.

The bake-off compares several encoders on the SAME rows. Running them on all
79,852 images would need ~100 GB of transfer and hours of GPU time; a stratified
subset gives the ranking with far less.

Default: 250 train + 100 test images per class = 350 x 50 = 17,500 images.

    python e2_make_subset.py --manifest E:\\SkinShield\\manifest.csv \
        --split E:\\SkinShield\\e0\\split_sealed.csv \
        --out E:\\SkinShield\\e2_subset
"""
import argparse
import os
import shutil

import numpy as np
import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\e2_subset")
    ap.add_argument("--per-class-train", type=int, default=250)
    ap.add_argument("--per-class-test", type=int, default=100)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    os.makedirs(os.path.join(args.out, "images"), exist_ok=True)
    rng = np.random.RandomState(args.seed)

    man = pd.read_csv(args.manifest, low_memory=False)
    man["filename"] = man["filename"].astype(str)
    spl = pd.read_csv(args.split)
    spl["filename"] = spl["filename"].astype(str)
    cols = ["filename", "img_path"]
    if "condition" not in spl.columns:
        cols.append("condition")
    d = spl.merge(man[cols].drop_duplicates("filename"), on="filename", how="left")
    d["exists"] = d["img_path"].astype(str).map(os.path.exists)
    missing = int((~d["exists"]).sum())
    print("[e2a] split rows %d  with existing file %d  missing %d" % (len(d), d["exists"].sum(), missing))
    d = d[d["exists"]]

    picked = []
    for cls, grp in d.groupby("condition"):
        for split_name, n in (("train", args.per_class_train), ("test", args.per_class_test)):
            pool = grp[grp["split"] == split_name]
            take = pool.sample(n=min(n, len(pool)), random_state=args.seed)
            picked.append(take)
    sub = pd.concat(picked).reset_index(drop=True)
    print("[e2a] picked %d rows: %d train, %d test, %d classes" %
          (len(sub), (sub["split"] == "train").sum(), (sub["split"] == "test").sum(),
           sub["condition"].nunique()))

    rels = []
    for i, row in sub.iterrows():
        base = os.path.basename(str(row["img_path"]))
        dst = os.path.join(args.out, "images", "%06d_%s" % (i, base))
        shutil.copyfile(str(row["img_path"]), dst)
        rels.append(os.path.join("images", os.path.basename(dst)))
    sub["rel_path"] = rels
    sub[["filename", "rel_path", "condition", "split"]].to_csv(
        os.path.join(args.out, "subset.csv"), index=False)

    size_mb = sum(os.path.getsize(os.path.join(args.out, r)) for r in rels) / 1e6
    print("[e2a] wrote %s  (%.0f MB of images)" % (os.path.join(args.out, "subset.csv"), size_mb))
    print("[e2a] next: zip the folder, copy to the laptop, unzip as D:\\SkinShield\\e2_subset")


if __name__ == "__main__":
    main()
