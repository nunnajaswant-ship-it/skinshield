"""E29 - final evaluation of the image-only model: top-1/3/5 + per-class P/R/F1.

Final config (E28):
  v3 taxonomy (37 classes), frozen DermLIP cls12, balanced logistic C=3,
  training = Derm1M sealed train 53,800 + DermaCon official train 3,156 x5
             + DERM12345 7-class official train 9,612 x1
  post-hoc = log-prob offsets (dermatofibroma -2.0, melanoma +1.0)
             + SK text-margin boost lambda 0.5 (37-class) / lambda 2 (7-class probe)

Outputs:
  (1) in-domain v3 sealed test (37 classes, n=14,170): top-1/3/5, bal, macro-F1, per-class
  (2) DermaCon-IN official test: all-mapped (767) top-1/3/5; shared-19 (750) top-1/3/5,
      bal, macro-F1, per-class
  (3) MILK 7-class final probe (n=4,635): top-1/3/5, bal, macro-F1, per-class
      (+ 37-class head accuracy reference)

Writes e29_perclass_indomain.csv, e29_perclass_dermacon_shared.csv,
e29_perclass_milk7.csv, e29_results.json

    python e29_final_eval.py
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


def topk(y, S, k):
    order = np.argsort(-S, axis=1)[:, :k]
    return float(np.mean(np.any(order == y[:, None], axis=1)))


def per_class_df(y, pred, names):
    rows = []
    for i, c in enumerate(names):
        n = int((y == i).sum())
        tp = int(((y == i) & (pred == i)).sum())
        fp = int(((y != i) & (pred == i)).sum())
        rec = tp / n if n else 0.0
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        rows.append({"class": c, "n": n, "precision": round(prec, 4),
                     "recall": round(rec, 4), "f1": round(f1, 4)})
    return pd.DataFrame(rows).sort_values("f1")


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

    # ---- our v3 rows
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
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train") & do["v2"].isin(classes)
    Xde = Fde[mde.values]
    yde = np.array([c2i[c] for c in do.loc[mde.values, "v2"]])

    # ---- MILK + text prototypes
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    y_m37 = np.array([c2i[c] for c in mo["ours"]])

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
    margin37 = txt_m[:, sk_i] - np.delete(txt_m, sk_i, axis=1).max(1)
    m_mean37, m_sd37 = float(margin37.mean()), float(margin37.std() + 1e-8)

    off37 = np.zeros(K)
    off37[df_i] = -2.0
    off37[mel_i] = 1.0

    def scores37(clf, Xev, lam=0.5):
        S = np.log(np.clip(clf.predict_proba(Xev), 1e-12, 1.0)) + off37
        if lam:
            tx = Xev @ T.T
            mg = tx[:, sk_i] - np.delete(tx, sk_i, axis=1).max(1)
            S[:, sk_i] += lam * (mg - m_mean37) / m_sd37
        return S

    # ---- final 37-class model B
    Xc = np.vstack([X[tr], Fd[dc_tr], Xde])
    yc = np.concatenate([ytr, ydc_tr, yde])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0),
                         np.ones(len(yde))])
    print("[e29] fitting final 37-class model (%d rows) ..." % len(yc))
    clf37 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf37.fit(Xc, yc, sample_weight=sw)

    out = {}

    # (1) in-domain
    S_te = scores37(clf37, X[te], lam=0.5)
    p_te = S_te.argmax(1)
    out["in_domain"] = {
        "n": int(len(yte)),
        "top1": round(topk(yte, S_te, 1), 4), "top3": round(topk(yte, S_te, 3), 4),
        "top5": round(topk(yte, S_te, 5), 4),
        "balanced": round(float(balanced_accuracy_score(yte, p_te)), 4),
        "macro_f1": round(float(f1_score(yte, p_te, average="macro", zero_division=0)), 4),
        "acc": round(float((p_te == yte).mean()), 4)}
    pc = per_class_df(yte, p_te, classes)
    pc.to_csv(os.path.join(args.out, "e29_perclass_indomain.csv"), index=False)
    print("\n(1) IN-DOMAIN v3 sealed test (37 classes, n=%d): top1 %.4f top3 %.4f top5 %.4f | bal %.4f macro-F1 %.4f" % (
        out["in_domain"]["n"], out["in_domain"]["top1"], out["in_domain"]["top3"],
        out["in_domain"]["top5"], out["in_domain"]["balanced"], out["in_domain"]["macro_f1"]))
    print(pc.to_string(index=False))

    # (2) DermaCon official test
    S_dc = scores37(clf37, Fd[dc_te], lam=0.5)
    p_dc = S_dc.argmax(1)
    pn = np.array(classes)[p_dc]
    acc_all = float((pn == v3te.values).mean())
    tok_all = {k: round(topk(np.array([c2i[c] for c in v3te]), S_dc, k), 4) for k in (1, 3, 5)}
    pp = np.array([p2i.get(c, -1) for c in pn[sh_mask]])
    tok_sh = {k: round(topk(yy, S_dc[sh_mask], k), 4) for k in (1, 3, 5)}
    out["dermacon"] = {
        "n_all": int(dc_te.sum()), "acc_all": round(acc_all, 4), "topk_all": tok_all,
        "n_shared": int(sh_mask.sum()),
        "top1_shared": tok_sh[1], "top3_shared": tok_sh[3], "top5_shared": tok_sh[5],
        "shared_acc": round(float(accuracy_score(yy, pp)), 4),
        "shared_balanced": round(float(balanced_accuracy_score(yy, pp)), 4),
        "shared_macro_f1": round(float(f1_score(yy, pp, average="macro",
                                                labels=list(range(len(shared))), zero_division=0)), 4)}
    dsh = per_class_df(yy, pp, shared)
    dsh.to_csv(os.path.join(args.out, "e29_perclass_dermacon_shared.csv"), index=False)
    print("\n(2) DERMACON official test:")
    print("  all-mapped n=%d acc %.4f top1 %.4f top3 %.4f top5 %.4f" % (
        out["dermacon"]["n_all"], acc_all, tok_all[1], tok_all[3], tok_all[5]))
    print("  shared-19 n=%d acc %.4f top1 %.4f top3 %.4f top5 %.4f | bal %.4f macro-F1 %.4f" % (
        out["dermacon"]["n_shared"], out["dermacon"]["shared_acc"], tok_sh[1], tok_sh[3],
        tok_sh[5], out["dermacon"]["shared_balanced"], out["dermacon"]["shared_macro_f1"]))
    print(dsh.to_string(index=False))

    # (3) MILK: 37-class head + final 7-class probe
    S_m37 = scores37(clf37, Fm, lam=0.5)
    out["milk_head37"] = {"top1": round(topk(y_m37, S_m37, 1), 4),
                          "top3": round(topk(y_m37, S_m37, 3), 4),
                          "top5": round(topk(y_m37, S_m37, 5), 4)}
    print("\n(3) MILK 37-class head: top1 %.4f top3 %.4f top5 %.4f" % (
        out["milk_head37"]["top1"], out["milk_head37"]["top3"], out["milk_head37"]["top5"]))

    # final 7-class probe: our 7-class rows + DermaCon 7-class x5 + DERM 7-class x1
    tr7 = tr & np.isin(y3, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y3[tr7]])
    d7 = dc_tr & d["v3"].isin(present).values
    Xd7 = Fd[d7]
    yd7 = np.array([pmap[c] for c in d.loc[d7, "v3"]])
    mde7 = (do["split"].astype(str) == "train") & do["v2"].isin(present)
    Xde7 = Fde[mde7.values]
    yde7 = np.array([pmap[c] for c in do.loc[mde7.values, "v2"]])
    X7 = np.vstack([Xo7, Xd7, Xde7])
    y7 = np.concatenate([yo7, yd7, yde7])
    sw7 = np.concatenate([np.ones(len(yo7)), np.full(len(yd7), 5.0), np.ones(len(yde7))])
    print("[e29] fitting final 7-class probe (%d rows) ..." % len(y7))
    clf7 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf7.fit(X7, y7, sample_weight=sw7)

    idx7 = [c2i[c] for c in present]
    T7 = T[idx7]
    txt7 = Fm @ T7.T
    sk7 = pmap["seborrheic keratosis"]
    margin7 = txt7[:, sk7] - np.delete(txt7, sk7, axis=1).max(1)
    m_mean7, m_sd7 = float(margin7.mean()), float(margin7.std() + 1e-8)
    off7 = np.zeros(7)
    off7[pmap["dermatofibroma"]] = -2.0
    off7[pmap["melanoma"]] = 1.0
    S7 = np.log(np.clip(clf7.predict_proba(Fm), 1e-12, 1.0)) + off7
    S7[:, sk7] += 2.0 * (margin7 - m_mean7) / m_sd7
    p7 = S7.argmax(1)
    out["milk7"] = {"n": int(len(y_m)), "top1": round(topk(y_m, S7, 1), 4),
                    "top3": round(topk(y_m, S7, 3), 4), "top5": round(topk(y_m, S7, 5), 4),
                    "balanced": round(float(balanced_accuracy_score(y_m, p7)), 4),
                    "macro_f1": round(float(f1_score(y_m, p7, average="macro", zero_division=0)), 4),
                    "acc": round(float((p7 == y_m).mean()), 4)}
    pm = per_class_df(y_m, p7, present)
    pm.to_csv(os.path.join(args.out, "e29_perclass_milk7.csv"), index=False)
    print("  final 7-class probe (DERM x1 + offsets + SK lam2): n=%d top1 %.4f top3 %.4f top5 %.4f | bal %.4f macro-F1 %.4f" % (
        out["milk7"]["n"], out["milk7"]["top1"], out["milk7"]["top3"], out["milk7"]["top5"],
        out["milk7"]["balanced"], out["milk7"]["macro_f1"]))
    print(pm.to_string(index=False))

    json.dump(out, open(os.path.join(args.out, "e29_results.json"), "w"), indent=2)
    print("\n[e29] wrote e29_results.json + per-class CSVs")


if __name__ == "__main__":
    main()
