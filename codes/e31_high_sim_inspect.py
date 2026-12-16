"""E31 - inspect E30's high-similarity in-domain test rows (possible near-duplicates).

E30 found 304 in-domain test rows with cosine >0.99 to a Derm1M training row (2,189 >0.95),
vs 0 in DermaCon and MILK. The sealed split is cluster-grouped (cluster = source|video-stem),
so cross-split near-duplicates can only come from content repeated under different clusters
(e.g. re-uploaded videos) - or from DermLIP's high cosine floor.

This script:
  - recomputes nearest training neighbour for in-domain test rows
  - for pairs >0.99 and >0.95: checks same cluster / same source / same video-stem / same class
  - prints example pairs
  - fits the final 37-class model once and gives accuracy on those bands vs the rest
  - re-evaluates in-domain top-1/balanced/macro-F1 excluding >0.99 (and >0.95) test rows

    python e31_high_sim_inspect.py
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


def nn_max(A, B, block=512):
    n = len(A)
    mx = np.empty(n, dtype=np.float32)
    ix = np.empty(n, dtype=np.int64)
    for i in range(0, n, block):
        S = A[i:i + block] @ B.T
        j = S.argmax(1)
        ix[i:i + block] = j
        mx[i:i + block] = S[np.arange(len(j)), j]
    return mx, ix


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

    # ---- our rows
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    print("[e31] split cols:", list(spl.columns))
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    cmap = dict(zip(spl["filename"].astype(str), spl["cluster"].astype(str))) if "cluster" in spl.columns else {}
    srcmap = dict(zip(spl["filename"].astype(str), spl["source"].astype(str))) if "source" in spl.columns else {}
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

    # ---- sims test -> train
    mx, ix = nn_max(X[te], X[tr])
    fn_te = idx["filename"].astype(str).values[te]
    fn_tr = idx["filename"].astype(str).values[tr]
    print("\n[e31] in-domain test -> train: >0.99 %d  >0.95 %d  (n=%d)" % (
        int((mx > 0.99).sum()), int((mx > 0.95).sum()), len(mx)))

    def details(th):
        m = mx > th
        print("\n--- pairs with cos > %.2f (n=%d) ---" % (th, int(m.sum())))
        if not m.sum():
            return
        tt = np.where(m)[0]
        jj = ix[tt]
        same_cluster = np.array([cmap.get(fn_te[i], "?") == cmap.get(fn_tr[j], "?") for i, j in zip(tt, jj)])
        same_src = np.array([srcmap.get(fn_te[i], "?") == srcmap.get(fn_tr[j], "?") for i, j in zip(tt, jj)])
        def stem(c):
            return c.split("|", 1)[1] if "|" in c else c
        same_stem = np.array([stem(cmap.get(fn_te[i], "?")) == stem(cmap.get(fn_tr[j], "?")) for i, j in zip(tt, jj)])
        same_cls = np.array([classes[yte[i]] == classes[ytr[j]] for i, j in zip(tt, jj)])
        print("  same cluster %d (%.1f%%) | same source %d | same video-stem %d | same v3 class %d | mean sim %.4f" % (
            int(same_cluster.sum()), 100.0 * same_cluster.mean(), int(same_src.sum()),
            int(same_stem.sum()), int(same_cls.sum()), float(mx[tt].mean())))
        # source breakdown
        from collections import Counter
        print("  test sources:", dict(Counter(srcmap.get(f, "?") for f in fn_te[tt]).most_common(6)))
        print("  train sources:", dict(Counter(srcmap.get(f, "?") for f in fn_tr[jj]).most_common(6)))
        # examples
        print("  examples:")
        for k in range(min(12, len(tt))):
            i, j = int(tt[k]), int(jj[k])
            print("   sim %.4f | test %-45s [%s] | train %-45s [%s] | same_cluster %s | same_stem %s | cls %s/%s" % (
                mx[i], fn_te[i][-45:], srcmap.get(fn_te[i], "?"), fn_tr[j][-45:], srcmap.get(fn_tr[j], "?"),
                cmap.get(fn_te[i]) == cmap.get(fn_tr[j]), stem(cmap.get(fn_te[i], "?")) == stem(cmap.get(fn_tr[j], "?")),
                classes[yte[i]], classes[ytr[j]]))

    details(0.99)
    details(0.95)

    # ---- final model accuracy on bands + excluding high-sim rows
    # load DermaCon / DERM / MILK (same as E29)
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
    print("\n[e31] fitting final 37-class model ...")
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(Xc, yc, sample_weight=sw)

    # text encoder for SK boost (same as E29)
    import open_clip
    model, _, _ = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
    model.eval()
    tok = open_clip.get_tokenizer("hf-hub:redlessone/DermLIP_ViT-B-16")
    T = []
    with torch.no_grad():
        for c in classes:
            e = model.encode_text(tok([t.format(c) for t in TEMPLATES])).float()
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0); e = e / e.norm()
            T.append(e.numpy())
    T = np.stack(T)
    sk_i, df_i, mel_i = c2i["seborrheic keratosis"], c2i["dermatofibroma"], c2i["melanoma"]
    tm = Fm @ T.T
    marg_m = tm[:, sk_i] - np.delete(tm, sk_i, axis=1).max(1)
    mu, sd = float(marg_m.mean()), float(marg_m.std())
    off = np.zeros(len(classes)); off[df_i] = -2.0; off[mel_i] = 1.0
    S = np.log(np.clip(clf.predict_proba(X[te]), 1e-12, 1.0)) + off
    tx = X[te] @ T.T
    mg = tx[:, sk_i] - np.delete(tx, sk_i, axis=1).max(1)
    S[:, sk_i] += 0.5 * (mg - mu) / (sd + 1e-8)
    pred = S.argmax(1)

    def mt(mask):
        return {"n": int(mask.sum()), "acc": round(float(accuracy_score(yte[mask], pred[mask])), 4),
                "bal": round(float(balanced_accuracy_score(yte[mask], pred[mask])), 4),
                "f1": round(float(f1_score(yte[mask], pred[mask], average="macro", zero_division=0)), 4)}

    print("\n[e31] accuracy by similarity band:")
    for lo, hi, tag in ((0.99, 9.9, ">0.99"), (0.95, 0.99, "0.95-0.99"), (0.0, 0.95, "<=0.95")):
        m = (mx > lo) & (mx <= hi) if lo > 0 else (mx <= hi)
        if m.sum():
            r = mt(m)
            print("  %-10s n=%5d  acc %.4f  bal %.4f  f1 %.4f" % (tag, r["n"], r["acc"], r["bal"], r["f1"]))
    print("\n[e31] in-domain metrics excluding high-similarity test rows:")
    for th in (0.99, 0.95):
        r = mt(mx <= th)
        print("  exclude >%.2f: n=%5d  acc %.4f  bal %.4f  f1 %.4f" % (th, r["n"], r["acc"], r["bal"], r["f1"]))
    r = mt(np.ones(len(mx), dtype=bool))
    print("  full:           n=%5d  acc %.4f  bal %.4f  f1 %.4f" % (r["n"], r["acc"], r["bal"], r["f1"]))


if __name__ == "__main__":
    main()
