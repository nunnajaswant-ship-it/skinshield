"""E1 - extract multi-layer and patch-token features for the sealed split.

One pass over the images produces every feature block the review said is worth
having, because the expensive part (the ViT forward) is shared:

    cls12_proj  512-d   the current baseline feature (post projection)
    cls6        768-d   block 6 CLS, pre-projection
    cls9        768-d   block 9 CLS
    pmean       768-d   mean of the 196 patch tokens at block 12
    pstd        768-d   std of the same patch tokens
    txt         512-d   text embedding of the caption with the diagnosis removed

Runs on CPU. Measured on the project workstation: roughly 0.10-0.15 s/image
forward-only, so 80k images is 2-3 hours. Resumable: it saves every --chunk
images and skips finished blocks on restart.

Run from E:\\SkinShield:
    python e1_extract.py --manifest E:\\SkinShield\\manifest.csv \
        --split E:\\SkinShield\\e0\\split_sealed.csv \
        --image-root E:\\SkinShield\\images \
        --out E:\\SkinShield\\e1
"""
import argparse
import json
import os
import re
import sys
import time

import numpy as np
import pandas as pd
import torch
from PIL import Image
from tqdm import tqdm

MODEL_ID = "redlessone/DermLIP_ViT-B-16"
BLOCKS = (6, 9, 12)


def build_index(root):
    """basename -> full path, one walk. Filenames are unique in this corpus."""
    idx = {}
    for dirpath, _, files in os.walk(root):
        for f in files:
            idx[f] = os.path.join(dirpath, f)
    return idx


def deleak(caption, class_name, parent_name):
    """Remove the diagnosis from the caption, the same idea as the earlier de-leak."""
    s = str(caption)
    low = s.lower()
    for term in (class_name, parent_name):
        if not term:
            continue
        t = str(term).lower().replace("_", " ")
        low = low.replace(t, "lesion")
    low = re.sub(r"(diagnosed as|diagnosis of|this is a?( clinical)?( skin)? (image|photo) of)\s*[^.,;]*",
                 " ", low)
    low = re.sub(r"\s+", " ", low).strip()
    return low if low else "skin lesion"


def save(path, arr):
    np.save(path, arr.astype(np.float16))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--image-root", default=r"E:\SkinShield\images;E:\imgs")
    ap.add_argument("--out", default=r"E:\SkinShield\e1")
    ap.add_argument("--batch", type=int, default=8)
    ap.add_argument("--chunk", type=int, default=2000)
    ap.add_argument("--limit", type=int, default=0, help="debug: stop after N images")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    print("[e1] loading split ...")
    split = pd.read_csv(args.split)
    need = set(split["filename"].astype(str))
    print("[e1] rows in sealed split:", len(need))

    print("[e1] reading manifest ...")
    man = pd.read_csv(args.manifest, low_memory=False)

    def parent_of(h):
        parts = [p.strip() for p in str(h).split(",") if p.strip()]
        return parts[-2] if len(parts) >= 2 else parts[-1]

    man["parent"] = man["hierarchical_disease_label"].map(parent_of)
    man = man[man["filename"].astype(str).isin(need)].copy()
    if "exists" in man.columns:
        before = len(man)
        truthy = man["exists"].astype(str).str.lower().isin(["true", "1", "yes"])
        man = man[truthy]
        print("[e1] filtered on exists: %d -> %d rows" % (before, len(man)))
    man = man.drop_duplicates("filename").reset_index(drop=True)
    print("[e1] manifest rows for this split:", len(man))

    print("[e1] resolving image paths ...")
    t0 = time.time()
    man["path"] = ""
    if "img_path" in man.columns:
        cand = man["img_path"].astype(str)
        ok = cand.head(50).map(os.path.exists)
        print("[e1] manifest has img_path; sample exists %d/50" % int(ok.sum()))
        if ok.mean() >= 0.98:
            man["path"] = cand
            print("[e1] using the manifest img_path column")
    if (man["path"] == "").all():
        index = {}
        for root in [r.strip() for r in args.image_root.split(";") if r.strip()]:
            if not os.path.isdir(root):
                print("[e1] WARNING image root not found:", root)
                continue
            part = build_index(root)
            print("[e1] files under %s: %d" % (root, len(part)))
            index.update(part)
        man["path"] = man["filename"].astype(str).map(lambda f: index.get(os.path.basename(f), ""))
    missing = int((man["path"] == "").sum())
    print("[e1] images resolved: %d   missing: %d" % (len(man) - missing, missing))
    if len(man) and missing / len(man) > 0.02:
        sys.exit("More than 2%% unresolved. Check --image-root before burning hours.")
    man = man[man["path"] != ""].reset_index(drop=True)
    if args.limit:
        man = man.head(args.limit).reset_index(drop=True)

    n = len(man)
    files = {k: os.path.join(args.out, k + ".npy") for k in
             ("cls12_proj", "cls6", "cls9", "pmean", "pstd", "txt")}
    done = 0
    prog = os.path.join(args.out, "progress.json")
    if os.path.exists(prog):
        done = json.load(open(prog)).get("done", 0)
        print("[e1] resuming at image", done)

    # preallocate
    alloc = {"cls12_proj": (n, 512), "cls6": (n, 768), "cls9": (n, 768),
             "pmean": (n, 768), "pstd": (n, 768), "txt": (n, 512)}
    if done == 0 or not all(os.path.exists(p) for p in files.values()):
        for k, shape in alloc.items():
            np.save(files[k], np.zeros(shape, dtype=np.float16))

    if done >= n:
        print("[e1] already complete")
        return

    print("[e1] loading model ...")
    import open_clip
    model, _, transform = open_clip.create_model_and_transforms("hf-hub:" + MODEL_ID)
    tokenizer = open_clip.get_tokenizer("hf-hub:" + MODEL_ID)
    model.eval()
    torch.set_num_threads(max(1, os.cpu_count() - 1))

    grabbed = {}

    def hook(i):
        def f(_m, _inp, out):
            grabbed[i] = out  # (tokens, batch, width)
        return f

    handles = [model.visual.transformer.resblocks[b - 1].register_forward_hook(hook(b)) for b in BLOCKS]

    paths = man["path"].tolist()
    caps = [deleak(man["caption"].iloc[i] if "caption" in man.columns else man["truncated_caption"].iloc[i],
                   man["condition"].iloc[i] if "condition" in man.columns else man["disease_label"].iloc[i],
                   man["parent"].iloc[i]) for i in range(n)]

    t0 = time.time()
    with torch.no_grad():
        for start in tqdm(range(done, n, args.batch), desc="images"):
            stop = min(start + args.batch, n)
            imgs = []
            for p in paths[start:stop]:
                try:
                    imgs.append(transform(Image.open(p).convert("RGB")))
                except Exception:
                    imgs.append(torch.zeros(3, 224, 224))
            batch = torch.stack(imgs)
            grabbed.clear()
            proj = model.encode_image(batch)           # runs the tower, fills grabbed
            c12 = proj.float().numpy()
            # hooks return (batch, tokens, width): CLS is token 0, patches are 1..
            g6 = grabbed[6].float().numpy()
            g9 = grabbed[9].float().numpy()
            g12 = grabbed[12].float().numpy()
            cls6 = g6[:, 0, :]
            cls9 = g9[:, 0, :]
            patches = g12[:, 1:, :]                    # (batch, 196, 768)
            pmean = patches.mean(axis=1)
            pstd = patches.std(axis=1)

            for key, val in (("cls12_proj", c12), ("cls6", cls6), ("cls9", cls9),
                             ("pmean", pmean), ("pstd", pstd)):
                arr = np.load(files[key], mmap_mode="r+")
                arr[start:stop] = val.astype(np.float16)
                del arr

            toks = tokenizer(caps[start:stop])
            txt = model.encode_text(toks).float().numpy()
            arr = np.load(files["txt"], mmap_mode="r+")
            arr[start:stop] = txt.astype(np.float16)
            del arr

            if stop % args.chunk < args.batch or stop == n:
                json.dump({"done": stop, "n": n}, open(prog, "w"))
                rate = (stop - done) / max(1e-9, time.time() - t0)
                print("  saved %d/%d  (%.1f img/s, eta %.1f h)" %
                      (stop, n, rate, (n - stop) / max(rate, 1e-9) / 3600))

    for h in handles:
        h.remove()
    json.dump({"done": n, "n": n}, open(prog, "w"))
    man[["filename", "path"]].to_csv(os.path.join(args.out, "index.csv"), index=False)
    print("[e1] done in %.1f min" % ((time.time() - t0) / 60))


if __name__ == "__main__":
    main()
