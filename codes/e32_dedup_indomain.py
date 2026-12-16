"""E32 - de-duplicated in-domain metrics for the final 37-class model.

E31 showed the sealed in-domain split contains cross-filename near-duplicates
(>0.99 cosine to a training row: 304; >0.95: 2,189) that the video-stem cluster rule
did not catch. This refits the final model once and reports in-domain
top-1/3/5 + balanced + macro-F1 for:
  - full test set
  - excluding test rows with maxcos > 0.99 to the training rows
  - excluding test rows with maxcos > 0.95
plus per-class table for the >0.95-excluded set.

    python e32_dedup_indomain.py
"""
import argparse
import os

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

TEMPLATES = ["{}", "a photo of {}", "a clinical photo of {}", "a close-up photo of {}",
             "a dermatology photo of {}", "a skin image of {}"]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def topk(scores, y, ks=(1, 3, 5)):
    order = np.argsort(-scores, axis=1)
    return {"top%d" % k: round(float(np.any(order[:, :k] == y[:, None], axis=1).mean()), 4) for k in ks}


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
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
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

    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    d["v3"] = d["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    mm = d["v3"].isin(classes).values
    d = d[mm].reset_index(drop=True)
    Fd = Fd[mm]
    dc_tr = d["split"].astype(str).eq("train").values
    ydc_tr = np.array([c2i[c] for c in d.loc[dc_tr, "v3"]])
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train") & do["v2"].isin(classes)
    Xde = Fde[mde.values]
    yde = np.array([c2i[c] for c in do.loc[mde.values, "v2"]])
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))

    Xc = np.vstack([X[tr], Fd[dc_tr], Xde])
    yc = np.concatenate([ytr, ydc_tr, yde])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0), np.ones(len(yde))])
    print("[e32] fitting final 37-class model ...", flush=True)
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(Xc, yc, sample_weight=sw)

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
    sk_i, df_i, mel_i = c2i["seborrheic keratosis"], c2i["dermatofibroma"], c2i["melanoma"]
    tm = Fm @ T.T
    mg_m = tm[:, sk_i] - np.delete(tm, sk_i, axis=1).max(1)
    mu, sd = float(mg_m.mean()), float(mg_m.std())
    off = np.zeros(len(classes)); off[df_i] = -2.0; off[mel_i] = 1.0
    S = np.log(np.clip(clf.predict_proba(X[te]), 1e-12, 1.0)) + off
    tx = X[te] @ T.T
    mg = tx[:, sk_i] - np.delete(tx, sk_i, axis=1).max(1)
    S[:, sk_i] += 0.5 * (mg - mu) / (sd + 1e-8)

    # nearest training-neighbour cosine (same as E30/E31)
    Xtr = X[tr]
    mx = np.empty(len(X[te]), dtype=np.float32)
    for i in range(0, len(mx), 512):
        s = X[te][i:i + 512] @ Xtr.T
        mx[i:i + 512] = s.max(1)

    def show(tag, mask):
        p = S[mask].argmax(1)
        tk = topk(S[mask], yte[mask])
        print("  %-26s n=%5d  top1 %.2f%%  top3 %.2f%%  top5 %.2f%%  bal %.4f  F1 %.4f" % (
            tag, int(mask.sum()), 100 * accuracy_score(yte[mask], p), 100 * tk["top3"],
            100 * tk["top5"], balanced_accuracy_score(yte[mask], p),
            f1_score(yte[mask], p, average="macro", zero_division=0)))
        return p

    print("\n[e32] IN-DOMAIN v3 sealed test, final model")
    p_full = show("full", np.ones(len(yte), dtype=bool))
    p_99 = show("excluding cos > 0.99", mx <= 0.99)
    p_95 = show("excluding cos > 0.95", mx <= 0.95)

    pc = per_class(yte[mx <= 0.95], p_95, classes)
    pc.to_csv(os.path.join(args.out, "final_indomain_dedup095_per_class.csv"), index=False)
    print("\n[e32] per-class after excluding >0.95 near-duplicates (saved final_indomain_dedup095_per_class.csv):")
    print(pc.to_string(index=False))


if __name__ == "__main__":
    main()
