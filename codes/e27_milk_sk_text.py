"""E27 - targeted SK fix on MILK: fuse the zero-shot text-prototype margin for
seborrheic keratosis into the 7-class probe's log-probs.

Why: SK is the one class at recall 0 / F1 0 in the 7-class probe (E21). E10 showed the
Derm1M SK labels are semantically noisy, while DermLIP's text encoder (no training, class
name prompts) recalls 0.376 of MILK SK (E7). Add its margin as an extra SK score and
sweep the weight.

Base probes: E21 base (our 7-class 11,369 + DermaCon 7-class 35 x5) and + DERM12345 x1;
E25 offsets DF -2 / melanoma +1 are applied first.
  margin = cos(x, T[SK]) - max_{c != SK} cos(x, T[c]);  z = standardised margin on MILK
  SK log-prob += lambda * z
Sweep lambda in 0, 0.25, 0.5, 1, 2, 3; report SK r/p/f1/pred + aggregate; per-class of best.

    python e27_milk_sk_text.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def cls_stats(y, pred, i):
    tp = int(((y == i) & (pred == i)).sum())
    fp = int(((y != i) & (pred == i)).sum())
    fn = int(((y == i) & (pred != i)).sum())
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"rec": round(rec, 3), "prec": round(prec, 3), "f1": round(f1, 3),
            "tp": tp, "fp": fp, "pred_n": tp + fp}


TEMPLATES = ["{}", "a photo of {}", "a clinical photo of {}", "a close-up photo of {}",
             "a dermatology photo of {}", "a skin image of {}"]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    # ---- our 7-class rows
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    lab = [LV2.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep

    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    sk_i = pmap["seborrheic keratosis"]
    df_i = pmap["dermatofibroma"]
    mel_i = pmap["melanoma"]

    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])

    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    dd = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    d7 = (dd["split"].astype(str) == "train") & dd["v2"].isin(present)
    Xd7 = Fd[d7.values]
    yd7 = np.array([pmap[c] for c in dd.loc[d7.values, "v2"]])

    Xde = yde = None
    op = os.path.join(args.derm, "derm12345_order.csv")
    cp = os.path.join(args.derm, "derm12345_cls12.npy")
    if os.path.exists(op) and os.path.exists(cp):
        do = pd.read_csv(op)
        Fde = l2(np.load(cp).astype(np.float32))
        mde = (do["split"].astype(str) == "train") & do["v2"].isin(present)
        Xde = Fde[mde.values]
        yde = np.array([pmap[c] for c in do.loc[mde.values, "v2"]])

    # ---- zero-shot text prototypes (DermLIP text encoder)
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
    txt = Fm @ T.T
    others = np.delete(txt, sk_i, axis=1).max(1)
    margin = txt[:, sk_i] - others
    z = (margin - margin.mean()) / (margin.std() + 1e-8)
    print("[e27] text SK margin: mean %.4f sd %.4f" % (margin.mean(), margin.std()))

    off = np.zeros(len(present))
    off[df_i] = -2.0
    off[mel_i] = 1.0

    out = {}
    for tag, use_derm in (("base", False), ("derm", True)):
        if use_derm and Xde is None:
            continue
        X = np.vstack([Xo7, Xd7])
        y = np.concatenate([yo7, yd7])
        sw = np.concatenate([np.ones(len(yo7)), np.full(len(yd7), 5.0)])
        if use_derm:
            X = np.vstack([X, Xde])
            y = np.concatenate([y, yde])
            sw = np.concatenate([sw, np.ones(len(yde))])
        from sklearn.linear_model import LogisticRegression
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(X, y, sample_weight=sw)
        S = np.log(np.clip(clf.predict_proba(Fm), 1e-12, 1.0)) + off
        print("\n=== %s: SK text boost sweep (offsets DF-2/MEL+1 applied) ===" % tag)
        table = []
        for lam in (0.0, 0.25, 0.5, 1.0, 2.0, 3.0):
            S2 = S.copy()
            S2[:, sk_i] += lam * z
            p = S2.argmax(1)
            acc = float((p == y_m).mean())
            from sklearn.metrics import balanced_accuracy_score, f1_score
            bal = float(balanced_accuracy_score(y_m, p))
            f1 = float(f1_score(y_m, p, average="macro", zero_division=0))
            s = cls_stats(y_m, p, sk_i)
            table.append({"lam": lam, "acc": round(acc, 4), "bal": round(bal, 4),
                          "f1": round(f1, 4), "SK": s})
            print("  lam %.2f | acc %.4f bal %.4f f1 %.4f | SK r%.3f p%.3f f%.3f pred %4d" % (
                lam, acc, bal, f1, s["rec"], s["prec"], s["f1"], s["pred_n"]))
        out[tag] = table

    json.dump(out, open(os.path.join(args.out, "e27_results.json"), "w"), indent=2)
    print("\n[e27] wrote e27_results.json")


if __name__ == "__main__":
    main()
