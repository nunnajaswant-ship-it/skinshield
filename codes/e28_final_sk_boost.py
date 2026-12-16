"""E28 - integrate all fixes into the 37-class v3 model: E25 offsets + E27 SK text boost.

Models (v3 labels, cached features):
  A. combined x5 = ours 53,800 + DermaCon official train 3,156 x5
  B. A + DERM12345 7-class train rows x1 (9,612)

Fixes applied in log-prob space:
  offsets: DF -2.0, melanoma +1.0  (E25/E26)
  SK boost: SK log-prob += lambda * z, z = standardised text margin for SK
            (cos(x,T[SK]) - max_{c!=SK} cos(x,T[c]) over DermLIP class-name prompts;
             z standardised on MILK). Sweep lambda in {0, 0.5, 1, 2}.

Evaluate: in-domain sealed test (37 classes), DermaCon official test (all-mapped acc;
shared-19 acc/bal/macro-F1), MILK 7-class head accuracy.

    python e28_final_sk_boost.py
"""
import argparse
import json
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


def mets(y, pred):
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
            "bal": round(float(balanced_accuracy_score(y, pred)), 4),
            "f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--min-n", type=int, default=15)
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    # ---- our rows (v3)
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
    K = len(classes)
    ytr = np.array([c2i[c] for c in y3[tr]])
    yte = np.array([c2i[c] for c in y3[te]])
    df_i, mel_i, sk_i = c2i["dermatofibroma"], c2i["melanoma"], c2i["seborrheic keratosis"]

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
    vc = d["v3"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    p2i = {c: i for i, c in enumerate(shared)}
    ydc_tr = np.array([c2i[c] for c in d.loc[dc_tr, "v3"]])
    v3te = d.loc[dc_te, "v3"].reset_index(drop=True)
    sh_mask = v3te.isin(shared).values
    yy = np.array([p2i[c] for c in v3te[sh_mask]])

    # ---- DERM
    Xde = yde = None
    op = os.path.join(args.derm, "derm12345_order.csv")
    cp = os.path.join(args.derm, "derm12345_cls12.npy")
    if os.path.exists(op) and os.path.exists(cp):
        do = pd.read_csv(op)
        Fde = l2(np.load(cp).astype(np.float32))
        mde = (do["split"].astype(str) == "train") & do["v2"].isin(classes)
        Xde = Fde[mde.values]
        yde = np.array([c2i[c] for c in do.loc[mde.values, "v2"]])

    # ---- MILK + text margin z
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    y_m = np.array([c2i[c] for c in mo["ours"]])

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
    txt_m = Fm @ T.T
    margin = txt_m[:, sk_i] - np.delete(txt_m, sk_i, axis=1).max(1)
    z_m = (margin - margin.mean()) / (margin.std() + 1e-8)
    print("[e28] 37-class text SK margin on MILK: mean %.4f sd %.4f" % (margin.mean(), margin.std()))

    off = np.zeros(K)
    off[df_i] = -2.0
    off[mel_i] = 1.0

    def score_logprob(clf, Xev):
        P = np.log(np.clip(clf.predict_proba(Xev), 1e-12, 1.0))
        return P + off

    def apply_boost(S, Xev, lam):
        """SK boost uses z computed with MILK's margin mean/sd (transductive)."""
        if lam == 0:
            return S
        tx = Xev @ T.T
        mg = tx[:, sk_i] - np.delete(tx, sk_i, axis=1).max(1)
        zz = (mg - margin.mean()) / (margin.std() + 1e-8)
        S2 = S.copy()
        S2[:, sk_i] += lam * zz
        return S2

    out = {}
    for tag, use_derm in (("A_combined_x5", False), ("B_derm_x1", True)):
        if use_derm and Xde is None:
            continue
        Xc = np.vstack([X[tr], Fd[dc_tr]])
        yc = np.concatenate([ytr, ydc_tr])
        sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0)])
        if use_derm:
            Xc = np.vstack([Xc, Xde])
            yc = np.concatenate([yc, yde])
            sw = np.concatenate([sw, np.ones(len(yde))])
        print("\n[e28] fitting %s (%d rows) ..." % (tag, len(yc)))
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(Xc, yc, sample_weight=sw)

        S_te = score_logprob(clf, X[te])
        S_dc = score_logprob(clf, Fd[dc_te])
        S_m = score_logprob(clf, Fm)

        for lam in (0.0, 0.5, 1.0, 2.0):
            pte = apply_boost(S_te, X[te], lam).argmax(1)
            ind = mets(yte, pte)
            pnames = np.array(classes)[apply_boost(S_dc, Fd[dc_te], lam).argmax(1)]
            acc_all = float((pnames == v3te.values).mean())
            pp = np.array([p2i.get(c, -1) for c in pnames[sh_mask]])
            dsh = {"acc": round(float(accuracy_score(yy, pp)), 4),
                   "bal": round(float(balanced_accuracy_score(yy, pp)), 4),
                   "f1": round(float(f1_score(yy, pp, average="macro",
                                              labels=list(range(len(shared))), zero_division=0)), 4)}
            pm = apply_boost(S_m, Fm, lam).argmax(1)
            macc = round(float((pm == y_m).mean()), 4)
            print("  %-14s lam %.1f | in-dom %.4f/%.4f/%.4f | Dhall %.4f Dsh %.4f/%.4f/%.4f | MILK %.4f" % (
                tag, lam, ind["acc"], ind["bal"], ind["f1"], acc_all,
                dsh["acc"], dsh["bal"], dsh["f1"], macc))
            out["%s|lam%.1f" % (tag, lam)] = {"in_domain": ind, "dermacon_all_acc": round(acc_all, 4),
                                              "dermacon_shared": dsh, "milk_head_acc": macc}

    json.dump(out, open(os.path.join(args.out, "e28_results.json"), "w"), indent=2)
    print("\n[e28] wrote e28_results.json")


if __name__ == "__main__":
    main()
