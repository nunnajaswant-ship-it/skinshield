"""E5 - reconnaissance of a newly downloaded dataset.

Authors organise datasets in wildly different ways (flat folders, class folders,
a CSV with relative paths, nested hierarchy folders, Excel). This prints what
the dataset actually is, so the loader can be written once and correctly.

    python e5_inspect_dataset.py --path E:\\SkinShield\\datasets\\DermaCon-IN

Read-only. Safe to run on anything.
"""
import argparse
import os

import pandas as pd

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp", ".tif", ".tiff")


def human(n):
    for u in ("B", "KB", "MB", "GB"):
        if n < 1024:
            return "%.1f%s" % (n, u)
        n /= 1024.0
    return "%.1fTB" % n


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--path", required=True)
    ap.add_argument("--top-csv", type=int, default=3)
    args = ap.parse_args()

    root = args.path
    if not os.path.isdir(root):
        raise SystemExit("not a directory: " + root)

    print("=" * 70)
    print("DATASET:", root)
    print("=" * 70)

    # ---- 1. directory tree, two levels, with file counts
    total_files = 0
    total_bytes = 0
    img_files = 0
    for dirpath, dirs, files in os.walk(root):
        total_files += len(files)
        for f in files:
            try:
                total_bytes += os.path.getsize(os.path.join(dirpath, f))
            except OSError:
                pass
            if f.lower().endswith(IMG_EXT):
                img_files += 1
    print("[size] files %d  (images %d)  total %s" % (total_files, img_files, human(total_bytes)))

    print("\n[tree] top two levels:")
    for name in sorted(os.listdir(root))[:40]:
        p = os.path.join(root, name)
        if os.path.isdir(p):
            n = sum(len(fs) for _, _, fs in os.walk(p))
            print("  %-40s %7d files" % (name + "/", n))
        else:
            print("  %-40s %7s" % (name, human(os.path.getsize(p))))

    # ---- 2. tabular files
    tables = []
    for dirpath, dirs, files in os.walk(root):
        for f in files:
            if f.lower().endswith((".csv", ".tsv", ".xlsx", ".json")):
                tables.append(os.path.join(dirpath, f))
    print("\n[table] %d tabular files found" % len(tables))
    for t in sorted(tables, key=lambda p: -os.path.getsize(p))[:args.top_csv]:
        print("\n  ---", os.path.relpath(t, root), "(%s)" % human(os.path.getsize(t)))
        try:
            if t.endswith(".xlsx"):
                print("   (xlsx - open manually)")
                continue
            if t.endswith(".json"):
                print("   (json - inspect manually)")
                continue
            sep = "\t" if t.endswith(".tsv") else ","
            df = pd.read_csv(t, nrows=5, sep=sep, low_memory=False)
            print("   columns (%d): %s" % (len(df.columns), list(df.columns)))
            print(df.head(2).to_string()[:900])
            full = pd.read_csv(t, sep=sep, low_memory=False, usecols=None)
            print("   rows:", len(full))
            for cand in ("label", "class", "condition", "diagnosis", "disease", "dx",
                         "diagnosis_name", "disease_name", "category", "fitzpatrick", "fst",
                         "monk", "skin_tone", "file", "filename", "image", "image_path", "path"):
                if cand in [c.lower() for c in full.columns]:
                    col = [c for c in full.columns if c.lower() == cand][0]
                    if cand in ("label", "class", "condition", "diagnosis", "disease", "dx",
                                "diagnosis_name", "disease_name", "category"):
                        vc = full[col].value_counts()
                        print("   %-14s distinct %-5d top: %s" % (col, len(vc),
                              ", ".join("%s=%d" % (k, v) for k, v in vc.head(6).items())))
                    elif cand in ("fitzpatrick", "fst", "monk", "skin_tone"):
                        print("   %-14s distribution: %s" % (col, dict(full[col].value_counts().head(8))))
        except Exception as e:
            print("   could not parse:", str(e)[:160])

    # ---- 3. image layout: where are they, how deep, sample names
    print("\n[images] a few directories containing images:")
    shown = 0
    for dirpath, dirs, files in os.walk(root):
        imgs = [f for f in files if f.lower().endswith(IMG_EXT)]
        if imgs:
            print("  %-60s %5d images  e.g. %s" % (os.path.relpath(dirpath, root), len(imgs), imgs[0][:40]))
            shown += 1
            if shown >= 12:
                print("  ...")
                break


if __name__ == "__main__":
    main()
