"""E3 prep - resize the subset images once so training does not spend 90% of its
time decoding full-size JPEGs.

Writes <subset>/images_cache/<same basename>.jpg with the short side at --size.
Safe to rerun: existing cache files are skipped.

    python e3_precache.py --subset D:\\SkinShield\\e2_subset --size 256
"""
import argparse
import os
from multiprocessing import Pool

import pandas as pd
from PIL import Image

SIZE = 256


def work(job):
    src, dst, size = job
    if os.path.exists(dst):
        return 0
    try:
        im = Image.open(src).convert("RGB")
        w, h = im.size
        s = size / min(w, h)
        if s < 1:
            im = im.resize((max(1, int(round(w * s))), max(1, int(round(h * s)))), Image.BILINEAR)
        im.save(dst, "JPEG", quality=90)
        return 1
    except Exception:
        return 0


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default=r"D:\SkinShield\e2_subset")
    ap.add_argument("--size", type=int, default=256)
    ap.add_argument("--workers", type=int, default=8)
    args = ap.parse_args()

    df = pd.read_csv(os.path.join(args.subset, "subset.csv"))
    cache = os.path.join(args.subset, "images_cache")
    os.makedirs(cache, exist_ok=True)
    jobs = []
    for r in df["rel_path"]:
        rel = str(r).replace("/", os.sep)
        src = os.path.join(args.subset, rel)
        dst = os.path.join(cache, os.path.basename(rel))
        jobs.append((src, dst, args.size))
    print("[pre] images:", len(jobs), "->", cache)
    with Pool(args.workers) as p:
        made = sum(p.map(work, jobs, chunksize=64))
    print("[pre] resized", made, "images (rest already cached)")
    mb = sum(os.path.getsize(os.path.join(cache, f)) for f in os.listdir(cache)) / 1e6
    print("[pre] cache size %.0f MB" % mb)


if __name__ == "__main__":
    main()
