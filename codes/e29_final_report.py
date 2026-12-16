"""E29 - final report: top-1/3/4/5 (top-3/5) and per-class scores, image-only model.

Final config (E28): v3 37 classes; balanced logistic C=3; trained on
  Derm1M sealed train (53,800) + DermaCon-IN official train (3,156) x5 + DERM12345
  7-class train (9,612) x1; log-prob offsets DF -2.0 / melanoma +1.0;
  SK text-margin boost lambda 0.5 (z from MILK margin stats).
Also scores the task-specific 7-class probe (E27 config: DERM x1 + offsets + SK lambda 2).

Writes to E:\\SkinShield\\dermacon\\:
  final_report.json
  final_indomain_per_class.csv       37 classes (37-class head)
  final_dermacon_per_class.csv       19 shared classes (37-class head)
  final_milk7_per_class.csv          7 classes (37-class head)
  final_milk7_probe_per_class.csv    7 classes (7-class probe)

    python e29_final_report.py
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


def topk(scores, y, ks=(1, 3, 5)):
    order = np.argsort(-scores, axis=1)
    out = {}
    for k in ks:
        hit = np.any(order[:, :k] == y[:, None], axis=1)
        out["top%d" % k] = round(float(hit.mean()), 4)
    return out


def per_class(y, pred, names):
    rows = []
    for i, c in enumerate(names):
        m = y == i
        n = int(m.sum())
        tp = int(((y == i) & (pred == i)).sum())
        fp = int(((y != i) & (pred == i)).sum())
        fn = n - tp
        rec = tp / n if n else 0.0
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        rows.append({"class": c, "n": n, "recall": round(rec, 4),
                     "precision": round(prec, 4), "f1": round(f1, 4)})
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

    # ---------------- data ----------------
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
    quarantine_idx = {c2i[c] for c in classes if LV3.status_of(c) == "QUARANTINE"}

    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    d["v3"] = d["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    msk = d["v3"].isin(classes).values
    d = d[msk].reset_index(drop=True)
    Fd = Fd[msk]
    dc_tr = d["split"].astype(str).eq("train").values
    dc_te = d["split"].astype(str).eq("test").values
    vc = d["v3"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    p2i = {c: i for i, c in enumerate(shared)}
    ydc_tr = np.array([c2i[c] for c in d.loc[dc_tr, "v3"]])
    v3te = d.loc[dc_te, "v3"].reset_index(drop=True)
    y37_dc = np.array([c2i[c] for c in d.loc[dc_te, "v3"]])
    sh_mask = v3te.isin(shared).values
    y_sh = np.array([p2i[c] for c in v3te[sh_mask]])
    to_sh = np.array([p2i.get(c, -1) for c in classes])

    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train") & do["v2"].isin(classes)
    Xde = Fde[mde.values]
    yde = np.array([c2i[c] for c in do.loc[mde.values, "v2"]])

    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m7 = np.array([pmap[c] for c in mo["ours"]])
    y_m37 = np.array([c2i[c] for c in mo["ours"]])
    to7 = np.array([pmap.get(c, -1) for c in classes])

    # ---------------- text prototypes ----------------
    import open_clip
    model, _, _ = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
    model.eval()
    tok = open_clip.get_tokenizer("hf-hub:redlessone/DermLIP_ViT-B-16")
    T37 = []
    with torch.no_grad():
        for c in classes:
            e = model.encode_text(tok([t.format(c) for t in TEMPLATES])).float()
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            e = e / e.norm()
            T37.append(e.numpy())
    T37 = np.stack(T37)
    T7 = T37[[c2i[c] for c in present]]
    sk7 = pmap["seborrheic keratosis"]
    df7, mel7 = pmap["dermatofibroma"], pmap["melanoma"]

    def margin(txt, sk_col):
        return txt[:, sk_col] - np.delete(txt, sk_col, axis=1).max(1)

    txt_m37 = Fm @ T37.T
    mm37 = margin(txt_m37, sk_i)
    mu37, sd37 = float(mm37.mean()), float(mm37.std())
    txt_m7 = Fm @ T7.T
    mm7 = margin(txt_m7, sk7)
    mu7, sd7 = float(mm7.mean()), float(mm7.std())

    def add_boost(S, Xev, lam, T, sk_col, mu, sd):
        if lam == 0:
            return S
        tx = Xev @ T.T
        z = (margin(tx, sk_col) - mu) / (sd + 1e-8)
        S = S.copy()
        S[:, sk_col] += lam * z
        return S

    off37 = np.zeros(K)
    off37[df_i], off37[mel_i] = -2.0, 1.0
    off7 = np.zeros(len(present))
    off7[df7], off7[mel7] = -2.0, 1.0

    # ---------------- final 37-class model ----------------
    Xc = np.vstack([X[tr], Fd[dc_tr], Xde])
    yc = np.concatenate([ytr, ydc_tr, yde])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0), np.ones(len(yde))])
    print("[e29] fitting final 37-class model (%d rows) ..." % len(yc), flush=True)
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(Xc, yc, sample_weight=sw)

    S_te = add_boost(np.log(np.clip(clf.predict_proba(X[te]), 1e-12, 1.0)) + off37, X[te], 0.5, T37, sk_i, mu37, sd37)
    S_dc = add_boost(np.log(np.clip(clf.predict_proba(Fd[dc_te]), 1e-12, 1.0)) + off37, Fd[dc_te], 0.5, T37, sk_i, mu37, sd37)
    S_m = add_boost(np.log(np.clip(clf.predict_proba(Fm), 1e-12, 1.0)) + off37, Fm, 0.5, T37, sk_i, mu37, sd37)

    out = {"model": "v3 37-class combined x5 + DERM12345 x1 + offsets DF-2/MEL+1 + SK text boost lam 0.5"}

    # ---- in-domain
    p_te = S_te.argmax(1)
    core = np.array([y not in quarantine_idx for y in yte])
    out["in_domain"] = {"n": int(len(yte)), "top": topk(S_te, yte),
                        "acc": round(float(accuracy_score(yte, p_te)), 4),
                        "balanced": round(float(balanced_accuracy_score(yte, p_te)), 4),
                        "macro_f1": round(float(f1_score(yte, p_te, average="macro", zero_division=0)), 4)}
    out["in_domain_core34"] = {"n": int(core.sum()), "top": topk(S_te[core], yte[core]),
                               "acc": round(float(accuracy_score(yte[core], p_te[core])), 4),
                               "balanced": round(float(balanced_accuracy_score(yte[core], p_te[core])), 4),
                               "macro_f1": round(float(f1_score(yte[core], p_te[core], average="macro", zero_division=0)), 4)}
    pc_in = per_class(yte, p_te, classes)
    pc_in.to_csv(os.path.join(args.out, "final_indomain_per_class.csv"), index=False)

    # ---- DermaCon
    p_dc37 = S_dc.argmax(1)
    acc_all = float((p_dc37 == y37_dc).mean())
    pred_sh = to_sh[p_dc37[sh_mask]]
    S_sh_restricted = S_dc[sh_mask][:, [c2i[c] for c in shared]]
    out["dermacon_all_mapped"] = {"n": int(dc_te.sum()),
                                  "top": topk(S_dc, y37_dc), "acc": round(acc_all, 4)}
    out["dermacon_shared19"] = {
        "n": int(sh_mask.sum()),
        "top_37classranking": topk(S_dc[sh_mask], y37_dc[sh_mask]),
        "top_restricted19": topk(S_sh_restricted, y_sh),
        "acc": round(float(accuracy_score(y_sh, pred_sh)), 4),
        "balanced": round(float(balanced_accuracy_score(y_sh, pred_sh)), 4),
        "macro_f1": round(float(f1_score(y_sh, pred_sh, average="macro",
                                          labels=list(range(len(shared))), zero_division=0)), 4)}
    pc_dc = per_class(y_sh, pred_sh, shared)
    pc_dc.to_csv(os.path.join(args.out, "final_dermacon_per_class.csv"), index=False)

    # ---- MILK 37-class head
    p_m = S_m.argmax(1)
    out["milk_head37"] = {"n": int(len(y_m37)), "top": topk(S_m, y_m37),
                          "acc": round(float((p_m == y_m37).mean()), 4),
                          "balanced": round(float(balanced_accuracy_score(y_m7, to7[p_m])), 4),
                          "macro_f1": round(float(f1_score(y_m7, to7[p_m], average="macro", zero_division=0)), 4)}
    pc_m = per_class(y_m7, to7[p_m], present)
    pc_m.to_csv(os.path.join(args.out, "final_milk7_per_class.csv"), index=False)

    # ---------------- task-specific 7-class probe (E27 config) ----------------
    tr7 = tr & np.isin(y3, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y3[tr7]])
    yde7 = np.array([pmap[c] for c in do.loc[mde.values, "v2"]])  # 7-class indices, not yde (37-class)
    d7 = dc_tr & d["v3"].isin(present).values
    Xd7 = Fd[d7]
    yd7 = np.array([pmap[c] for c in d.loc[d7, "v3"]])
    Xc7 = np.vstack([Xo7, Xd7, Xde])
    yc7 = np.concatenate([yo7, yd7, yde7])
    sw7 = np.concatenate([np.ones(len(yo7)), np.full(len(yd7), 5.0), np.ones(len(yde))])
    print("[e29] fitting task-specific 7-class probe (%d rows) ..." % len(yc7), flush=True)
    clf7 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf7.fit(Xc7, yc7, sample_weight=sw7)
    S_m7 = add_boost(np.log(np.clip(clf7.predict_proba(Fm), 1e-12, 1.0)) + off7, Fm, 2.0, T7, sk7, mu7, sd7)
    p7 = S_m7.argmax(1)
    out["milk7_probe"] = {"n": int(len(y_m7)), "top": topk(S_m7, y_m7),
                          "acc": round(float(accuracy_score(y_m7, p7)), 4),
                          "balanced": round(float(balanced_accuracy_score(y_m7, p7)), 4),
                          "macro_f1": round(float(f1_score(y_m7, p7, average="macro", zero_division=0)), 4)}
    pc_m7 = per_class(y_m7, p7, present)
    pc_m7.to_csv(os.path.join(args.out, "final_milk7_probe_per_class.csv"), index=False)

    # ---------------- print ----------------
    def pct(x):
        return "%.2f%%" % (100.0 * x)

    def line(tag, d):
        t = d.get("top", {})
        print("  %-26s n=%5d  top1 %s  top3 %s  top5 %s%s" % (
            tag, d.get("n", 0), pct(d.get("acc", 0.0)),
            pct(t.get("top3", 0.0)) if t else "-", pct(t.get("top5", 0.0)) if t else "-",
            ("  bal %.4f  F1 %.4f" % (d["balanced"], d["macro_f1"])) if "balanced" in d else ""))

    print("\n================ FINAL IMAGE-ONLY MODEL: TOP-K + PER-CLASS ================")
    print("in-domain v3 sealed test:")
    line("in-domain all 37 classes", out["in_domain"])
    line("in-domain core 34", out["in_domain_core34"])
    print("DermaCon-IN official test:")
    line("all mapped (37-class rank)", out["dermacon_all_mapped"])
    line("shared-19 (37-class rank)", {"n": out["dermacon_shared19"]["n"],
                                       "acc": out["dermacon_shared19"]["acc"],
                                       "top": out["dermacon_shared19"]["top_37classranking"],
                                       "balanced": out["dermacon_shared19"]["balanced"],
                                       "macro_f1": out["dermacon_shared19"]["macro_f1"]})
    line("shared-19 (rank in 19)", {"n": out["dermacon_shared19"]["n"],
                                    "acc": out["dermacon_shared19"]["top_restricted19"]["top1"],
                                    "top": out["dermacon_shared19"]["top_restricted19"]})
    print("MILK10k clinical:")
    line("37-class head", out["milk_head37"])
    line("7-class probe (E27 cfg)", out["milk7_probe"])

    print("\n--- per-class: DermaCon-IN shared-19 (37-class head) ---")
    print(pc_dc.to_string(index=False))
    print("\n--- per-class: MILK10k 7 classes (37-class head) ---")
    print(pc_m.to_string(index=False))
    print("\n--- per-class: MILK10k 7 classes (7-class probe) ---")
    print(pc_m7.to_string(index=False))
    print("\n--- per-class: in-domain 37 classes (37-class head) ---")
    print(pc_in.to_string(index=False))

    json.dump(out, open(os.path.join(args.out, "final_report.json"), "w"), indent=2)
    print("\n[e29] wrote final_report.json + final_*_per_class.csv in", args.out)


if __name__ == "__main__":
    main()
