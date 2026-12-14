"""E1 - extract multi-layer and patch-token features on the sealed split.

Why: the current cache holds one 512-d CLS vector per image, so every probe is
limited to what that single vector contains. Layers 6 and 9 and the patch tokens
are already computed inside the forward pass and were thrown away.

This writes, for every row in the sealed split:
    cls12  [N,512]   the current baseline
    cls9   [N,512]
    cls6   [N,512]
    pmean  [N,512]   mean over the 196 patch tokens at the last layer
    pstd   [N,512]   std over the patch tokens (texture heterogeneity)
    y      [N]       fine class index (0..49)
    ycoarse[N]       aetiology superclass index, parsed from the hierarchy
    meta.json        class names, coarse names, row order, counts

Rows are taken from e0/split_sealed.csv, so there is no re-splitting and no chance
of drift. The script is resumable: it appends every --save-every images.

Run on the college PC:
    python e1_extract_features.py --split E:\\SkinShield\\e0\\split_sealed.csv ^
        --images E:\\SkinShield\\images --out E:\\SkinShield\\e1

Smoke test first (20 images, proves paths and shapes):
    python e1_extract_features.py ... --limit 20 --out E:\\SkinShield\\e1_smoke
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import torch
from PIL import Image


def build_model(model_id, device):
    import open_clip
    model, _, transform = open_clip.create_model_and_transforms("hf-hub:" + model_id)
    model = model.eval().to(device)
    return model, transform


class MultiLayerExtractor(torch.nn.Module):
    """Runs the vision tower and captures intermediate CLS + patch tokens."""

    def __init__(self, model, layers=(6, 9, 12)):
        super().__init__()
        self.model = model
        self.visual = model.visual
        self.layers = tuple(layers)
        self.buf = {}
        self.handles = []
        blocks = self.visual.transformer.resblocks
        for idx in self.layers:
            if idx < len(blocks):
                self.handles.append(blocks[idx - 1].register_forward_hook(self._hook(idx)))

    def _hook(self, idx):
        def fn(_module, _inputs, output):
            # output: [tokens, batch, width]
            x = output
            self.buf[idx] = x.permute(1, 0, 2).detach()  # [B, T, W]
        return fn

    def close(self):
        for h in self.handles:
            h.remove()

    @torch.no_grad()
    def forward(self, images):
        self.buf = {}
        _ = self.visual(images)
        out = {}
        for idx in self.layers:
            x = self.buf.get(idx)
            if x is None:
                continue
            x = x.float()
            cls = x[:, 0, :]
            patches = x[:, 1:, :]
            out["cls%d" % idx] = cls
            if idx == max(self.layers):
                out["pmean"] = patches.mean(dim=1)
                out["pstd"] = patches.std(dim=1)
        return out


def coarse_of(hier):
    """'Infectious, Fungal, Tinea Corporis' -> 'Infectious'."""
    s = str(hier)
    return s.split(",")[0].strip() if "," in s else "other"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--split", required=True, help="e0/split_sealed.csv")
    ap.add_argument("--images", required=True, help="root folder holding the images")
    ap.add_argument("--manifest", default="", help="optional, for hierarchical labels")
    ap.add_argument("--out", required=True)
    ap.add_argument("--model", default="redlessone/DermLIP_ViT-B-16")
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--batch", type=int, default=16)
    ap.add_argument("--limit", type=int, default=0, help="smoke test on N images")
    ap.add_argument("--save-every", type=int, default=2000)
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)
    d = pd.read_csv(args.split)
    if args.limit:
        d = d.head(args.limit).copy()
    print("[e1] rows:", len(d))

    hier = None
    if args.manifest and os.path.exists(args.manifest):
        mf = pd.read_csv(args.manifest, usecols=["filename", "hierarchical_disease_label"], low_memory=False)
        hier = dict(zip(mf["filename"].astype(str), mf["hierarchical_disease_label"].astype(str)))
        print("[e1] hierarchy labels loaded:", len(hier))

    classes = sorted(d["condition"].astype(str).unique())
    c2i = {c: i for i, c in enumerate(classes)}
    y = d["condition"].astype(str).map(c2i).values

    coarse_names = sorted({coarse_of(hier.get(f, "")) for f in d["filename"].astype(str)}) if hier else ["all"]
    k2i = {c: i for i, c in enumerate(coarse_names)}
    yc = np.array([k2i[coarse_of(hier.get(f, ""))] if hier else 0 for f in d["filename"].astype(str)])
    print("[e1] fine classes:", len(classes), " coarse classes:", coarse_names)

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("[e1] device:", device)
    model, transform = build_model(args.model, device)
    ex = MultiLayerExtractor(model, layers=(6, 9, 12))

    n = len(d)
    feats = {k: np.zeros((n, 512), dtype=np.float32) for k in ("cls12", "cls9", "cls6", "pmean", "pstd")}
    ok = np.zeros(n, dtype=bool)
    missing = []

    t0 = time.time()
    for start in range(0, n, args.batch):
        chunk = d.iloc[start:start + args.batch]
        imgs, idxs = [], []
        for j, row in enumerate(chunk.itertuples(index=False)):
            rel = str(getattr(row, "filename"))
            p = os.path.join(args.images, rel)
            if not os.path.exists(p):
                missing.append(rel)
                continue
            try:
                imgs.append(transform(Image.open(p).convert("RGB")))
                idxs.append(start + j)
            except Exception:
                missing.append(rel)
        if not imgs:
            continue
        batch = torch.stack(imgs).to(device)
        out = ex(batch)
        for k in feats:
            if k in out:
                v = out[k].detach().cpu().numpy()
                feats[k][idxs] = v
        ok[idxs] = True
        if start and start % (args.save_every * args.batch if args.save_every else 100000) == 0:
            for k, v in feats.items():
                np.save(os.path.join(args.out, k + ".npy"), v[:start + len(chunk)])
            print("[e1] checkpoint at", start, "elapsed %.0fs" % (time.time() - t0), flush=True)

    ex.close()

    for k, v in feats.items():
        np.save(os.path.join(args.out, k + ".npy"), v)
    np.save(os.path.join(args.out, "y.npy"), y)
    np.save(os.path.join(args.out, "ycoarse.npy"), yc)
    np.save(os.path.join(args.out, "ok.npy"), ok)
    d[["filename", "condition", "split", "cluster"]].to_csv(os.path.join(args.out, "rows.csv"), index=False)

    meta = {
        "model": args.model,
        "img_size": args.img_size,
        "rows": int(n),
        "decoded": int(ok.sum()),
        "missing_or_undecodable": int((~ok).sum()),
        "classes": classes,
        "coarse_classes": coarse_names,
        "seconds": round(time.time() - t0, 1),
    }
    with open(os.path.join(args.out, "meta.json"), "w", encoding="utf-8") as f:
        json.dump(meta, f, indent=2)

    print()
    print("[e1] decoded %d / %d  (%.1f%%)" % (ok.sum(), n, 100.0 * ok.sum() / max(1, n)))
    print("[e1] elapsed %.0fs  -> %.1f img/s" % (time.time() - t0, n / max(1.0, time.time() - t0)))
    print("[e1] wrote features to", os.path.abspath(args.out))
    if missing[:5]:
        print("[e1] example missing paths:", missing[:5])
        print("[e1] check that --images + the filename column resolves, e.g.",
              os.path.join(args.images, missing[0]))


if __name__ == "__main__":
    main()
