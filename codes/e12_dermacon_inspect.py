"""E12 - verify the DermaCon-IN extraction and inventory its labels.

Run after extracting DATASET_0.zip and DATASET_1.zip into ...\\DermaCon-IN\\DATASET:
    python e12_dermacon_inspect.py --root E:\\SkinShield\\datasets\\DermaCon-IN

Read-only. Prints: image count and locations, metadata/image match, split sizes and
patient overlap, class/tone/quality distributions, and the full Disease_label list.
Writes label_inventory.csv to --out.
"""
import argparse
import glob
import os

import pandas as pd

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def find_meta(root, stems):
    for d in (os.path.join(root, "METADATA"), root):
        for stem in stems:
            hits = glob.glob(os.path.join(d, stem))
            if hits:
                return hits[0]
    return None


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DermaCon-IN")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    # ---- images
    img = {}
    dup = 0
    for dirpath, dirs, files in os.walk(args.root):
        for f in files:
            if f.lower().endswith(IMG_EXT):
                p = os.path.join(dirpath, f)
                if f in img:
                    dup += 1
                img[f] = p
    dirs_with_imgs = {}
    for p in img.values():
        d = os.path.relpath(os.path.dirname(p), args.root)
        dirs_with_imgs[d] = dirs_with_imgs.get(d, 0) + 1
    print("[e12] image files: %d  (duplicate basenames: %d)" % (len(img), dup))
    for d, n in sorted(dirs_with_imgs.items(), key=lambda x: -x[1])[:8]:
        print("   %-60s %6d" % (d, n))

    # ---- metadata
    mp = find_meta(args.root, ["Skin_Metadata-1.csv", "Skin_Metadata.csv", "*Skin_Metadata*.csv"])
    if not mp:
        raise SystemExit("Skin_Metadata csv not found under " + args.root)
    md = pd.read_csv(mp, low_memory=False)
    print("\n[e12] metadata: %s  rows %d  cols %d" % (os.path.basename(mp), len(md), len(md.columns)))
    print("   columns:", list(md.columns))
    name_col = "Image_name" if "Image_name" in md.columns else md.columns[0]
    md["_has"] = md[name_col].astype(str).map(lambda x: x in img)
    print("   unique %s: %d   missing on disk: %d" % (name_col, md[name_col].nunique(), int((~md["_has"]).sum())))
    if (~md["_has"]).sum():
        print("   missing examples:", md.loc[~md["_has"], name_col].astype(str).head(5).tolist())
    print("   unique Subject_ID:", md["Subject_ID"].nunique() if "Subject_ID" in md.columns else "n/a")

    # ---- official splits
    for sname in ("train_split", "test_split"):
        sp = find_meta(args.root, [sname + "-1.csv", sname + ".csv", "*" + sname + "*.csv"])
        if not sp:
            print("[e12] %s: not found" % sname)
            continue
        sd = pd.read_csv(sp, low_memory=False)
        key = "Image_name" if "Image_name" in sd.columns else sd.columns[0]
        print("[e12] %s: %s  rows %d  cols %d  unique images %d" % (
            sname, os.path.basename(sp), len(sd), len(sd.columns), sd[key].nunique()))
        if "Subject_ID" in sd.columns:
            print("   subjects: %d" % sd["Subject_ID"].nunique())
    sp_tr = find_meta(args.root, ["train_split-1.csv", "train_split.csv", "*train_split*.csv"])
    sp_te = find_meta(args.root, ["test_split-1.csv", "test_split.csv", "*test_split*.csv"])
    if sp_tr and sp_te:
        a = pd.read_csv(sp_tr, low_memory=False)
        b = pd.read_csv(sp_te, low_memory=False)
        ka = "Subject_ID" if "Subject_ID" in a.columns else None
        kb = "Subject_ID" if "Subject_ID" in b.columns else None
        if ka and kb:
            ov = set(a[ka].astype(str)) & set(b[kb].astype(str))
            print("   subject overlap train/test: %d" % len(ov))
        else:
            kc = "Image_name"
            print("   image overlap train/test: %d" % len(set(a[kc].astype(str)) & set(b[kc].astype(str))))

    # ---- distributions
    for col in ("Main_class", "Sub_class", "Fitzpatrick", "Monk_skin_tone", "Gradability", "Quality", "Confidence", "Sex"):
        if col in md.columns:
            vc = md[col].astype(str).value_counts()
            print("\n[e12] %s  (distinct %d):" % (col, vc.size))
            if col == "Sub_class":
                print(vc.head(40).to_string())
            elif col == "Quality":
                print(vc.head(8).to_string())
            else:
                print(vc.head(30).to_string())

    # ---- full Disease_label inventory
    if "Disease_label" in md.columns:
        vc = md["Disease_label"].astype(str).value_counts()
        print("\n[e12] Disease_label distinct: %d" % vc.size)
        print("   " + " | ".join("%s:%d" % (k, v) for k, v in vc.items()))
        vc.rename_axis("Disease_label").reset_index(name="n").to_csv(
            os.path.join(args.out, "label_inventory.csv"), index=False)

    print("\n[e12] wrote label_inventory.csv in", args.out)


if __name__ == "__main__":
    main()
