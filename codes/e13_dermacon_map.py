"""E13 - apply the DermaCon-IN -> v2 label mapping and write one row per image.

    python e13_dermacon_map.py --root E:\\SkinShield\\datasets\\DermaCon-IN

Writes E:\\SkinShield\\dermacon\\dermacon_v2.csv with columns:
Image_name, v2, Disease_label, Main_class, Sub_class, Fitzpatrick, Monk_skin_tone,
Sex, Age, split (official train/test).
"""
import argparse
import glob
import os

import pandas as pd

import dermacon_labels as DL


def find_one(root, patterns):
    for pat in patterns:
        hits = glob.glob(os.path.join(root, "METADATA", pat)) or glob.glob(os.path.join(root, pat))
        if hits:
            return hits[0]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DermaCon-IN")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    mp = find_one(args.root, ["Skin_Metadata*.csv"])
    if not mp:
        raise SystemExit("Skin_Metadata csv not found")
    md = pd.read_csv(mp, low_memory=False)
    print("[e13] metadata rows", len(md), "from", os.path.basename(mp))

    md["v2"] = md["Disease_label"].map(DL.map_label)

    # official split
    md["split"] = ""
    for sname, tag in (("train_split*.csv", "train"), ("test_split*.csv", "test")):
        sp = find_one(args.root, [sname])
        if sp:
            sd = pd.read_csv(sp, low_memory=False)
            key = "Image_name" if "Image_name" in sd.columns else sd.columns[0]
            names = set(sd[key].astype(str))
            md.loc[md["Image_name"].astype(str).isin(names), "split"] = tag
            print("[e13] %s: %d rows" % (tag, len(names)))

    cols = [c for c in ["Image_name", "Subject_ID", "v2", "Disease_label", "Main_class", "Sub_class",
                        "Fitzpatrick", "Monk_skin_tone", "Sex", "Age", "split"] if c in md.columns]
    out = md[cols].copy()
    out.to_csv(os.path.join(args.out, "dermacon_v2.csv"), index=False)

    mapped = out[out["v2"].notna()]
    print("[e13] mapped: %d / %d (%.1f%%)  across %d v2 classes" % (
        len(mapped), len(out), 100.0 * len(mapped) / len(out), mapped["v2"].nunique()))
    vc = mapped["v2"].value_counts()
    print("\n[e13] mapped rows per v2 class:")
    print(vc.to_string())

    # label strings that never matched a mapping key (catches typos in our dict)
    inv = out["Disease_label"].astype(str)
    used = inv.map(DL.normalize).isin(set(DL.RAW_TO_V2.keys()))
    unused_keys = sorted(set(DL.RAW_TO_V2.keys()) - set(inv.map(DL.normalize)))
    if unused_keys:
        print("\n[e13] WARNING: map keys that matched no DermaCon label:", unused_keys)

    print("\n[e13] top unmapped Disease_label (n):")
    print(out.loc[out["v2"].isna(), "Disease_label"].astype(str).value_counts().head(25).to_string())

    print("\n[e13] mapped rows by official split:")
    print(mapped["split"].value_counts().to_string())
    print("\n[e13] mapped rows by Fitzpatrick:")
    print(mapped["Fitzpatrick"].value_counts().to_string())
    print("\n[e13] wrote", os.path.join(args.out, "dermacon_v2.csv"))


if __name__ == "__main__":
    main()
