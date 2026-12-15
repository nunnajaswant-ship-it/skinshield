"""E10 - does our SK training class match the clinical SK concept?

E9 ruled out the irritated-SK-contamination hypothesis (clean-only rows still give
SK recall 0 on MILK). Next check:

  1. our sealed test (7 classes): trained probe vs zero-shot text prototypes - is
     SK even predicted correctly in-domain by either?
  2. our SK training rows: how does the zero-shot text model classify them, and
     what do their captions say? (random sample)
  3. text-prototype distribution for MILK SK for comparison.

Uses cached cls12 features + MILK features; loads the DermLIP text encoder once.

    python e10_sk_text_check.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

TEMPLATES = [
    "{}",
    "a photo of {}",
    "a clinical photo of {}",
    "a close-up photo of {}",
    "a dermatology photo of {}",
    "a skin image of {}",
]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\e6")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    cols = ["filename", "condition"]
    for c in ("caption", "truncated_caption", "path", "source"):
        if c in man.columns:
            cols.append(c)
    meta = idx[["filename"]].merge(man[cols].drop_duplicates("filename"), on="filename", how="left")
    raw = meta["condition"].astype(str).values
    lab = [LV2.map_label(c) for c in raw]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep

    F = l2(np.load(os.path.join(args.out, "milk_cls12.npy")).astype(np.float32))
    od = pd.read_csv(os.path.join(args.out, "milk_order.csv"))
    present = sorted(od["ours"].unique())
    p2i = {c: i for i, c in enumerate(present)}
    sk_i = p2i["seborrheic keratosis"]
    y_m = np.array([p2i[c] for c in od["ours"]])

    tr7 = tr & np.isin(y2, present)
    te7 = te & np.isin(y2, present)
    ytr7 = np.array([p2i[c] for c in y2[tr7]])
    yte7 = np.array([p2i[c] for c in y2[te7]])

    # ---- text prototypes
    import torch
    import open_clip
    model, _, _ = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
    model.eval()
    tok = open_clip.get_tokenizer("hf-hub:redlessone/DermLIP_ViT-B-16")
    T = []
    with torch.no_grad():
        for c in present:
            e = model.encode_text(tok([t.format(c) for t in TEMPLATES])).float()
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            e = e / e.norm()
            T.append(e.numpy())
    T = np.stack(T)

    # ---- 1. our sealed test: probe vs zero-shot
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(X[tr7], ytr7)
    pp = clf.predict(X[te7])
    pz = (X[te7] @ T.T).argmax(1)
    print("=" * 78)
    print("(1) OUR SEALED TEST, 7 CLASSES (n=%d)" % len(yte7))
    print("=" * 78)
    for tag, pred in (("probe", pp), ("zero-shot", pz)):
        print("  %-10s acc %.4f  balanced %.4f  macro-F1 %.4f" %
              (tag, accuracy_score(yte7, pred), balanced_accuracy_score(yte7, pred),
               f1_score(yte7, pred, average="macro", zero_division=0)))
    print("\n  per-class recall (in-domain):   probe  zero-shot  n")
    for c, i in p2i.items():
        msk = yte7 == i
        print("  %-26s %.3f      %.3f   %4d" %
              (c, float((pp[msk] == i).mean()), float((pz[msk] == i).mean()), int(msk.sum())))

    # ---- 2. our SK training rows under zero-shot
    sk_mask = tr7 & (y2 == "seborrheic keratosis")
    isk = raw == 'irritated seborrheic keratosis (from "sk/isk")'
    zsk = (X[sk_mask] @ T.T).argmax(1)
    print("\n" + "=" * 78)
    print("(2) OUR SK TRAINING ROWS (n=%d): zero-shot text classification" % int(sk_mask.sum()))
    print("=" * 78)
    cnt = {c: int((zsk == i).sum()) for c, i in p2i.items()}
    print("  predicted distribution:", cnt)
    for name, m in (("clean SK", ~isk[sk_mask]), ("irritated SK", isk[sk_mask])):
        zz = zsk[m]
        print("  %-12s n=%4d  zero-shot -> SK %.3f | BCC %.3f | SCC %.3f | nevus %.3f" %
              (name, int(m.sum()), float((zz == sk_i).mean()),
               float((zz == p2i["basal cell carcinoma"]).mean()),
               float((zz == p2i["squamous cell carcinoma"]).mean()),
               float((zz == p2i["nevus"]).mean())))

    capcol = "caption" if "caption" in meta.columns else (
        "truncated_caption" if "truncated_caption" in meta.columns else None)
    if capcol:
        print("\n  sample captions (SK training rows):")
        sk_idx = np.where(sk_mask)[0]
        rng = np.random.RandomState(0)
        for j in rng.choice(len(sk_idx), size=min(12, len(sk_idx)), replace=False):
            r = sk_idx[j]
            print("   [%s] %s" % ("ISK" if isk[r] else "SK ", str(meta[capcol].iloc[r])[:150]))
    print("\n  sample paths (SK training rows):")
    if "path" in meta.columns:
        sk_idx = np.where(sk_mask)[0]
        for j in sk_idx[:8]:
            print("   ", meta["path"].iloc[j])

    # ---- 3. MILK SK under zero-shot (reference)
    zskm = (F[y_m == sk_i] @ T.T).argmax(1)
    print("\n" + "=" * 78)
    print("(3) MILK SK (n=%d) zero-shot predicted distribution:" % int((y_m == sk_i).sum()))
    print("=" * 78)
    print("  ", {c: int((zskm == i).sum()) for c, i in p2i.items()})

    json.dump({"in_domain_probe": round(float(balanced_accuracy_score(yte7, pp)), 4),
               "in_domain_zeroshot": round(float(balanced_accuracy_score(yte7, pz)), 4),
               "our_sk_zeroshot_dist": cnt},
              open(os.path.join(args.out, "e10_results.json"), "w"), indent=2)
    print("\n[e10] wrote e10_results.json")


if __name__ == "__main__":
    main()
