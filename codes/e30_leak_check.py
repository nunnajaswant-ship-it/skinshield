"""E30 - leakage / duplicate-similarity audit for the final image-only numbers.

For each evaluation set, compute the maximum cosine similarity of every feature row to
each training source (cached DermLIP cls12 features, l2-normalised), plus whether the
nearest neighbour shares the true class and how many pairs are suspiciously close.

Eval sets: in-domain v3 sealed test (14,170), DermaCon-IN official test (767),
MILK10k clinical close-ups (4,635).
Training sources: Derm1M sealed train (53,800), DermaCon official train (3,156),
DERM12345 7-class train (9,612).

    python e30_leak_check.py
"""
import argparse
import os

import numpy as np
import pandas as pd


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


def report(tag, sims, same, y_eval, y_train, ix):
    q = np.quantile(sims, [0.5, 0.99])
    print("  %-38s n=%5d  median %.3f  p99 %.3f  max %.3f | >0.99: %4d  >0.95: %4d | NN same class %.3f" % (
        tag, len(sims), q[0], q[1], sims.max(), int((sims > 0.99).sum()), int((sims > 0.95).sum()),
        float(same.mean())))
    hi = np.where(sims > 0.95)[0]
    if len(hi):
        print("     examples >0.95:", [(int(i), round(float(sims[i]), 4)) for i in hi[:8]])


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

    # ---- our data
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
    y_train = np.array([c2i[c] for c in y3[tr]])
    yte = np.array([c2i[c] for c in y3[te]])

    # ---- DermaCon
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    d["v3"] = d["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    m = d["v3"].isin(classes).values
    d = d[m].reset_index(drop=True)
    Fd = Fd[m]
    dc_tr = d["split"].astype(str).eq("train").values
    dc_te = d["split"].astype(str).eq("test").values

    # ---- DERM
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train") & do["v2"].isin(classes)
    Fde_tr = Fde[mde.values]
    yde_tr = np.array([c2i[c] for c in do.loc[mde.values, "v2"]])

    # ---- MILK
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    y_m = np.array([c2i[c] for c in mo["ours"]])

    # training stacks
    trsets = [("Derm1M-train", X[tr], y_train),
              ("DermaCon-train", Fd[dc_tr], np.array([c2i[c] for c in d.loc[dc_tr, "v3"]])),
              ("DERM-train", Fde_tr, yde_tr)]

    eval_sets = [("In-domain-test", X[te], yte),
                 ("DermaCon-test", Fd[dc_te], np.array([c2i[c] for c in d.loc[dc_te, "v3"]])),
                 ("MILK-clinical", Fm, y_m)]

    print("[e30] nearest-neighbour cosine similarity, eval set -> training source")
    for etag, A, yev in eval_sets:
        print(" " + "-" * 98)
        print(" %s (n=%d)" % (etag, len(A)))
        for ttag, B, ytr in trsets:
            mx, ix = nn_max(A, B)
            same = ytr[ix] == yev
            report("%s -> %s" % (etag, ttag), mx, same, yev, ytr, ix)

    # extra: exact duplicate check inside our own data (train vs test)
    print("\n[e30] within-our-data sanity: in-domain test -> in-domain train (same as first block above)")
    print("[e30] done")


if __name__ == "__main__":
    main()
