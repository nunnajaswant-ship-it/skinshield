"""E22 - automated Derm1M label-noise shortlist (plan step 2).

For every row of our sealed Derm1M train set (53,800 rows, 38 v2 classes):
  - out-of-fold probability of the Derm1M label from a 38-class balanced logistic
    probe (5-fold StratifiedKFold on the train rows; the fold model never saw the row)
  - DermLIP zero-shot text-prototype prediction (38 class names, prompt ensemble)
A row is high-suspicion when BOTH disagree with the Derm1M label.

Writes E:\\SkinShield\\clean\\suspect_shortlist.csv (all rows, scored),
suspect_summary.csv (per class) and suspect_shortlist_top.csv (top 40 high-suspicion
rows per class). Prints the per-class summary.

    python e22_suspect_shortlist.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.model_selection import StratifiedKFold

TEMPLATES = [
    "{}", "a photo of {}", "a clinical photo of {}", "a close-up photo of {}",
    "a dermatology photo of {}", "a skin image of {}",
]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\clean")
    ap.add_argument("--folds", type=int, default=5)
    ap.add_argument("--top-per-class", type=int, default=40)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    # ---- our sealed-train rows
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    cols = ["filename", "condition"] + [c for c in ("source",) if c in man.columns]
    meta = idx[["filename"]].merge(man[cols].drop_duplicates("filename"), on="filename", how="left")
    lab = [LV2.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    classes = sorted(set(y2[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    K = len(classes)
    Xtr = X[tr]
    ytr = np.array([c2i[c] for c in y2[tr]])
    fname = meta.loc[tr, "filename"].astype(str).values
    conds = meta.loc[tr, "condition"].astype(str).values
    src = meta.loc[tr, "source"].astype(str).values if "source" in meta.columns else np.array([""] * len(ytr))
    print("[e22] sealed-train rows %d  classes %d" % (len(ytr), K))

    # ---- out-of-fold logistic probe
    skf = StratifiedKFold(n_splits=args.folds, shuffle=True, random_state=0)
    p_true = np.zeros(len(ytr), dtype=np.float32)
    oof_pred = np.zeros(len(ytr), dtype=int)
    for k, (a, b) in enumerate(skf.split(Xtr, ytr)):
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(Xtr[a], ytr[a])
        proba = clf.predict_proba(Xtr[b])
        cmap = {int(c): j for j, c in enumerate(clf.classes_)}
        p_true[b] = proba[np.arange(len(b)), [cmap[int(y)] for y in ytr[b]]]
        oof_pred[b] = clf.classes_[proba.argmax(1)]
        print("  fold %d/%d done" % (k + 1, args.folds), flush=True)
    oof_ok = oof_pred == ytr
    print("[e22] OOF accuracy %.4f" % float(oof_ok.mean()))

    # ---- zero-shot text prototypes
    import open_clip
    model, _, _ = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
    model.eval()
    tok = open_clip.get_tokenizer("hf-hub:redlessone/DermLIP_ViT-B-16")
    T = []
    with torch.no_grad():
        for c in classes:
            e = model.encode_text(tok([t.format(c) for t in TEMPLATES])).float()
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            e = e / e.norm()
            T.append(e.numpy())
    T = np.stack(T)
    text_pred = (Xtr @ T.T).argmax(1)
    text_ok = text_pred == ytr
    print("[e22] zero-shot text agreement with the Derm1M label: %.4f" % float(text_ok.mean()))

    both_dis = (~oof_ok) & (~text_ok)
    score = (1.0 - p_true) + (~text_ok).astype(np.float32)
    print("[e22] high-suspicion rows (both disagree): %d / %d (%.1f%%)" % (
        int(both_dis.sum()), len(ytr), 100.0 * both_dis.mean()))

    df = pd.DataFrame({
        "filename": fname, "condition": conds, "v2": [classes[i] for i in ytr],
        "source": src, "p_label_oof": np.round(p_true, 4),
        "oof_pred": [classes[i] for i in oof_pred], "oof_ok": oof_ok,
        "text_pred": [classes[i] for i in text_pred], "text_ok": text_ok,
        "suspect_score": np.round(score, 3), "both_disagree": both_dis,
    })
    df = df.sort_values(["v2", "suspect_score"], ascending=[True, False])
    df.to_csv(os.path.join(args.out, "suspect_shortlist.csv"), index=False)

    g = df.groupby("v2").agg(n=("oof_ok", "size"), oof_acc=("oof_ok", "mean"),
                             text_agree=("text_ok", "mean"), both_dis=("both_disagree", "sum"))
    g["both_dis_rate"] = g["both_dis"] / g["n"]
    g = g.sort_values("both_dis_rate", ascending=False).round(3)
    g.to_csv(os.path.join(args.out, "suspect_summary.csv"))
    print("\nper-class suspicion summary (sorted by both-disagree share):")
    print(g.to_string())

    top = df[df["both_disagree"]].sort_values(["v2", "suspect_score"], ascending=[True, False]).groupby("v2").head(args.top_per_class)
    top.to_csv(os.path.join(args.out, "suspect_shortlist_top.csv"), index=False)
    print("\n[e22] wrote suspect_shortlist.csv, suspect_summary.csv, suspect_shortlist_top.csv in", args.out)


if __name__ == "__main__":
    main()
