"""E33 - text branch baseline on the sealed v3 split: text-only and image+text fusion.

Uses cached features from E1 (E:\\SkinShield\\e1):
  cls12_proj.npy  512-d DermLIP image embeddings (l2 later)
  txt.npy         512-d DermLIP text embeddings of the DE-LEAKED caption (diagnosis stripped)
Rows: the 79,852 sealed-split rows in index.csv. Labels: labels_v3 (37 classes).
Reference: E1 (50-class, sealed): text-only 0.5428 acc / 0.5398 F1; image+text 0.6144 / 0.6132.

Protocol:
  - probes: LogisticRegression(C=3.0, class_weight=balanced) on our sealed-train rows only
  - evaluate on in-domain v3 sealed test: full, excluding >0.99 near-dups, excluding >0.95
    (the E30/E31 dedup masks; near-duplicate sims from cls12 test->train)
  - top-1/3/5, balanced, macro-F1 for image-only / text-only / image+text concat
  - saves per-class for fused on the >0.95-excluded subset

    python e33_text_baseline.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def topk(scores, y, ks=(1, 3, 5)):
    order = np.argsort(-scores, axis=1)
    return {"top%d" % k: round(float(np.any(order[:, :k] == y[:, None], axis=1).mean()), 4) for k in ks}


def mt(scores, y):
    p = scores.argmax(1)
    tk = topk(scores, y)
    return {"n": int(len(y)), "top1": tk["top1"], "top3": tk["top3"], "top5": tk["top5"],
            "acc": round(float(accuracy_score(y, p)), 4),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def per_class(y, pred, names):
    rows = []
    for i, c in enumerate(names):
        n_ = int((y == i).sum())
        tp = int(((y == i) & (pred == i)).sum())
        fp = int(((y != i) & (pred == i)).sum())
        rec = tp / n_ if n_ else 0.0
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        rows.append({"class": c, "n": n_, "recall": round(rec, 4), "precision": round(prec, 4), "f1": round(f1, 4)})
    return pd.DataFrame(rows).sort_values("f1")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\text")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    T = l2(np.load(os.path.join(args.feat, "txt.npy")).astype(np.float32)[:n])
    print("[e33] image feats %s  text feats %s" % (X.shape, T.shape), flush=True)

    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    ytr = np.array([c2i[c] for c in y3[tr]])
    yte = np.array([c2i[c] for c in y3[te]])
    print("[e33] train %d  test %d  classes %d" % (int(tr.sum()), int(te.sum()), len(classes)), flush=True)

    # dedup masks (E30/E31): max cosine of test image feat to train image feats
    mx = np.empty(int(te.sum()), dtype=np.float32)
    Xtr = X[tr]
    Xte = X[te]
    for i in range(0, len(mx), 512):
        S = Xte[i:i + 512] @ Xtr.T
        mx[i:i + 512] = S.max(1)
    masks = {"full": np.ones(len(yte), dtype=bool),
             "excl>0.99": mx <= 0.99,
             "excl>0.95": mx <= 0.95}
    print("[e33] dedup masks:", {k: int(v.sum()) for k, v in masks.items()}, flush=True)

    # probes
    F = l2(np.hstack([X, T]))
    probes = {"image-only (cls12)": X, "text-only (de-leaked caption)": T, "image+text (concat)": F}
    out = {}
    preds = {}
    for name, M in probes.items():
        print("[e33] fitting", name, "...", flush=True)
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
        clf.fit(M[tr], ytr)
        S = clf.predict_proba(M[te])
        preds[name] = S.argmax(1)
        out[name] = {}
        for mname, mk in masks.items():
            out[name][mname] = mt(S[mk], yte[mk])
            r = out[name][mname]
            print("  %-30s %-10s n=%5d  top1 %.2f%%  top3 %.2f%%  top5 %.2f%%  bal %.4f  F1 %.4f" % (
                name, mname, r["n"], 100 * r["top1"], 100 * r["top3"], 100 * r["top5"], r["bal"], r["f1"]),
                flush=True)

    # fusion deltas on each mask (F1 and top1)
    print("\n[e33] fusion delta vs image-only and vs text-only (excl>0.95 mask):")
    m0 = "excl>0.95"
    for base in ("image-only (cls12)", "text-only (de-leaked caption)"):
        d1 = out["image+text (concat)"][m0]["f1"] - out[base][m0]["f1"]
        d2 = out["image+text (concat)"][m0]["top1"] - out[base][m0]["top1"]
        print("  vs %-30s dF1 %+.4f  dTop1 %+.4f" % (base, d1, d2))

    # per-class for fused on dedup>0.95
    pc = per_class(yte[masks[m0]], preds["image+text (concat)"][masks[m0]], classes)
    pc.to_csv(os.path.join(args.out, "e33_text_fused_dedup095_perclass.csv"), index=False)
    print("\n[e33] fused per-class (dedup >0.95) saved; worst 10:")
    print(pc.head(10).to_string(index=False))

    json.dump(out, open(os.path.join(args.out, "e33_text_baseline.json"), "w"), indent=2)
    print("\n[e33] wrote e33_text_baseline.json + e33_text_fused_dedup095_perclass.csv in", args.out)


if __name__ == "__main__":
    main()
