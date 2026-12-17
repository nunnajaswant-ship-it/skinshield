"""E37 - download PAD-UFES-20 (HuggingFace parquet mirror) and build a flat copy + recon.

Source: huggingface.co/datasets/chehablab/PAD-UFES-20 (CC BY 4.0; derived from Mendeley
Data 10.17632/zr7vgbcyr2.1; Pacheco et al., Data in Brief 2020). 8 parquet shards
(~3.6 GB), 2,298 rows: one row per image, columns image_id, image, patient_id,
lesion_id, diagnostic, label, age, gender, ..., itch, grew, hurt, changed, bleed,
elevation, biopsed (22 clinical features).

Steps:
  1. download the 8 shards to <out>/parquet_cache (skips existing)
  2. write images/<image_id>.png and padufes_meta.csv
  3. print the recon (classes, patients/lesions, symptom fields, Fitzpatrick/region,
     missingness, image count)

    pip install -U pyarrow
    python e37_padufes_get.py
"""
import argparse
import os

import pandas as pd


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default=r"E:\SkinShield\datasets\PAD-UFES-20")
    ap.add_argument("--repo", default="chehablab/PAD-UFES-20")
    args = ap.parse_args()
    out = args.out
    cache = os.path.join(out, "parquet_cache")
    img_dir = os.path.join(out, "images")
    os.makedirs(cache, exist_ok=True)
    os.makedirs(img_dir, exist_ok=True)

    meta_csv = os.path.join(out, "padufes_meta.csv")
    if os.path.exists(meta_csv):
        print("[e37] meta already built:", meta_csv)
        md = pd.read_csv(meta_csv, low_memory=False)
    else:
        try:
            import pyarrow.parquet as pq
        except Exception:
            raise SystemExit("pyarrow missing - run: pip install -U pyarrow")
        from huggingface_hub import hf_hub_download

        shards = []
        for i in range(8):
            fn = "data/train-%05d-of-00008.parquet" % i
            p = hf_hub_download(repo_id=args.repo, filename=fn, repo_type="dataset",
                                local_dir=cache)
            shards.append(p)
            print("[e37] shard %d ready: %.1f MB" % (i, os.path.getsize(p) / 1e6), flush=True)

        rows = []
        for k, p in enumerate(shards):
            pf = pq.ParquetFile(p)
            for batch in pf.iter_batches(batch_size=64):
                d = batch.to_pydict()
                n = len(d["image_id"])
                for j in range(n):
                    img = d["image"][j]
                    b = img.get("bytes") if isinstance(img, dict) else img
                    if b is None:
                        continue
                    iid = str(d["image_id"][j])
                    with open(os.path.join(img_dir, iid + ".png"), "wb") as f:
                        f.write(b)
                    row = {c: d[c][j] for c in d.keys() if c != "image"}
                    row["image_file"] = iid + ".png"
                    rows.append(row)
            print("[e37] read shard %d -> total rows %d" % (k, len(rows)), flush=True)
        md = pd.DataFrame(rows)
        md.to_csv(meta_csv, index=False)
        print("[e37] wrote", meta_csv)

    print("\n[e37] rows %d  columns %d" % (len(md), md.shape[1]))
    print("[e37] columns:", list(md.columns))
    for c in ("diagnostic", "label", "biopsed", "gender", "fitspatrick"):
        if c in md.columns:
            print("  %s: %s" % (c, md[c].value_counts(dropna=False).head(12).to_dict()))
    if "patient_id" in md.columns:
        print("  patients:", md["patient_id"].nunique())
    if "lesion_id" in md.columns:
        print("  lesions:", md["lesion_id"].nunique())
    print("\n  symptom fields (value counts):")
    for c in ("itch", "grew", "hurt", "changed", "bleed", "elevation"):
        if c in md.columns:
            print("    %-10s %s" % (c, md[c].value_counts(dropna=False).head(6).to_dict()))
    for c in ("region", "age", "diameter_1", "diameter_2"):
        if c in md.columns:
            print("  %s top: %s" % (c, md[c].astype(str).value_counts().head(8).to_dict()))
    print("\n  missing fraction per column (top 15):")
    print(md.isna().mean().sort_values(ascending=False).head(15).round(3).to_string())
    imgs = os.listdir(img_dir) if os.path.isdir(img_dir) else []
    print("\n  images on disk:", len(imgs))
    print("[e37] done")


if __name__ == "__main__":
    main()
