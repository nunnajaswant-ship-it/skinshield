"""E20 - does a non-linear probe (MLP) beat the logistic probe on frozen DermLIP cls12?

Cached features only.

  (1) DermaCon-IN shared 20 classes, 5-fold subject-grouped OOF (same folds as E15):
      logistic reference 0.5852 / 0.5748 / 0.4558 vs 2-layer MLP (512 -> 256 -> K)
  (2) DermaCon-IN official split: MLP vs logistic reference 0.5427 / 0.4640 / 0.3897
  (3) MILK 7-class: MLP trained on our 7-class rows (11,369) -> MILK
      (logistic reference 0.6291 / 0.5193 / 0.4139)

    python e20_mlp_probe.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def mets(y, pred):
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
            "balanced": round(float(balanced_accuracy_score(y, pred)), 4),
            "macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4)}


class MLP(nn.Module):
    def __init__(self, d_in, d_hid, K, p):
        super().__init__()
        self.net = nn.Sequential(nn.Linear(d_in, d_hid), nn.GELU(), nn.Dropout(p),
                                 nn.Linear(d_hid, K))

    def forward(self, x):
        return self.net(x)


def train_predict(Xtr, ytr, K, Xev, epochs=40, hid=256, drop=0.3, lr=1e-3, wd=1e-2,
                  bs=128, seed=0):
    torch.manual_seed(seed)
    torch.set_num_threads(max(1, os.cpu_count() - 1))
    Xt = torch.tensor(np.asarray(Xtr), dtype=torch.float32)
    yt = torch.tensor(np.asarray(ytr), dtype=torch.long)
    cnt = np.bincount(np.asarray(ytr), minlength=K).astype(np.float32)
    w = torch.tensor(cnt.sum() / (K * np.maximum(cnt, 1)), dtype=torch.float32)
    model = MLP(Xt.shape[1], hid, K, drop)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=wd)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=epochs)
    lossfn = nn.CrossEntropyLoss(weight=w)
    n = len(Xt)
    for _ in range(epochs):
        model.train()
        perm = torch.randperm(n)
        for i in range(0, n, bs):
            idx = perm[i:i + bs]
            opt.zero_grad()
            loss = lossfn(model(Xt[idx]), yt[idx])
            loss.backward()
            opt.step()
        sched.step()
    model.eval()
    with torch.no_grad():
        pred = model(torch.tensor(np.asarray(Xev), dtype=torch.float32)).argmax(1).numpy()
    return pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DermaCon-IN")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--min-n", type=int, default=15)
    ap.add_argument("--epochs", type=int, default=40)
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    out = {}

    # ================= DermaCon-IN cached features =================
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    F = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    if "Subject_ID" not in mp.columns:
        import glob
        hits = (glob.glob(os.path.join(args.root, "METADATA", "Skin_Metadata*.csv")) or
                glob.glob(os.path.join(args.root, "Skin_Metadata*.csv")))
        raw = pd.read_csv(hits[0], usecols=["Image_name", "Subject_ID"], low_memory=False)
        mp = mp.merge(raw.drop_duplicates("Image_name"), on="Image_name", how="left")
    d = od.merge(mp[["Image_name", "Subject_ID", "split"]].drop_duplicates("Image_name"),
                 on="Image_name", how="left")
    assert len(d) == len(F)
    vc = d["v2"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    keep = d["v2"].isin(shared).values
    d = d[keep].reset_index(drop=True)
    F = F[keep]
    K = len(shared)
    p2i = {c: i for i, c in enumerate(shared)}
    y = np.array([p2i[c] for c in d["v2"]])
    groups = d["Subject_ID"].astype(str).values

    # (1) 5-fold subject-grouped OOF: MLP
    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    oof = np.full(len(y), -1, dtype=int)
    for k, (a, b) in enumerate(skf.split(F, y, groups)):
        oof[b] = train_predict(F[a], y[a], K, F[b], epochs=args.epochs, seed=k)
        mm = mets(y[b], oof[b])
        print("  fold %d: acc %.4f balanced %.4f macro-F1 %.4f" % (k + 1, mm["acc"], mm["balanced"], mm["macro_f1"]))
    out["dermacon_oof_mlp"] = mets(y, oof)
    print("\n(1) DERMACON 20-class subject-grouped OOF - MLP:")
    print("  acc %.4f balanced %.4f macro-F1 %.4f" % (
        out["dermacon_oof_mlp"]["acc"], out["dermacon_oof_mlp"]["balanced"], out["dermacon_oof_mlp"]["macro_f1"]))
    p15 = os.path.join(args.out, "e15_results.json")
    if os.path.exists(p15):
        g = json.load(open(p15))["group_cv"]
        print("  logistic reference (E15): acc %.4f balanced %.4f macro-F1 %.4f" % (
            g["acc"], g["balanced"], g["macro_f1"]))
        out["logistic_ref_e15"] = {"acc": g["acc"], "balanced": g["balanced"], "macro_f1": g["macro_f1"]}

    # (2) official split
    trm = d["split"].astype(str).eq("train").values
    tem = d["split"].astype(str).eq("test").values
    p = train_predict(F[trm], y[trm], K, F[tem], epochs=args.epochs, seed=0)
    out["dermacon_official_mlp"] = mets(y[tem], p)
    print("\n(2) DERMACON official split (n=%d) - MLP: acc %.4f balanced %.4f macro-F1 %.4f" % (
        out["dermacon_official_mlp"]["n"], out["dermacon_official_mlp"]["acc"],
        out["dermacon_official_mlp"]["balanced"], out["dermacon_official_mlp"]["macro_f1"]))
    print("  logistic reference (E15): acc 0.5427 balanced 0.4640 macro-F1 0.3897")

    # ================= MILK 7-class =================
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
    keep2 = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep2

    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])
    print("\n(3) MILK 7-class: our train rows %d" % int(tr7.sum()))

    clog = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clog.fit(Xo7, yo7)
    ml = mets(y_m, clog.predict(Fm))
    print("  logistic probe      : acc %.4f balanced %.4f macro-F1 %.4f" % (ml["acc"], ml["balanced"], ml["macro_f1"]))
    out["milk_logistic"] = ml
    pm = train_predict(Xo7, yo7, 7, Fm, epochs=args.epochs, seed=0)
    mm = mets(y_m, pm)
    print("  MLP probe           : acc %.4f balanced %.4f macro-F1 %.4f" % (mm["acc"], mm["balanced"], mm["macro_f1"]))
    print("  MLP per-class recall:", {c: round(float((pm[y_m == i] == i).mean()), 3) for c, i in pmap.items()})
    out["milk_mlp"] = mm

    json.dump(out, open(os.path.join(args.out, "e20_results.json"), "w"), indent=2)
    print("\n[e20] wrote e20_results.json")


if __name__ == "__main__":
    main()
