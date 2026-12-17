"""E39 - PAD-UFES-20 image transfer + image+symptom fusion (5 v3 classes).

Data: padufes_meta.csv + images from E37 (2,298 imgs; 5-class subset 1,568 / 969 patients,
1,161 lesions). Folds = same StratifiedGroupKFold(5, seed 42) by patient_id as E38.

Image features: DermLIP ViT-B-16 cls12 (cached to E:\\SkinShield\\padufes\\padufes_cls12.npy
on first run; rows = padufes_meta order).
Image probes (trained OUTSIDE PAD-UFES):
  - ours_only : our sealed-train rows for these 5 classes (v3 labels)
  - combined  : ours + DermaCon official-train rows (x5) + DERM12345 train rows (x1)
PAD-trained image ceiling: 5-fold patient-grouped CV logistic on PAD cls12 features.
Symptom model: E38's feature set B (symptoms + demo), fold-honest OOF probabilities.
Fusion: probability blend (1-w)*P_img + w*P_sym, w sweep 0..1.

    python e39_padufes_image_fusion.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

MAP = {"BCC": "basal cell carcinoma", "SCC": "squamous cell carcinoma", "MEL": "melanoma",
       "NEV": "nevus", "SEK": "seborrheic keratosis"}
SYMPTOMS = ["itch", "grew", "hurt", "changed", "bleed", "elevation"]
DEMO = ["gender", "fitspatrick", "region", "age_bin", "d1_bin", "d2_bin"]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def clean_val(x):
    if x is None:
        return "UNK"
    s = str(x).strip()
    if s == "" or s.lower() in ("nan", "none", "na"):
        return "UNK"
    return s


def age_bin(x):
    try:
        a = float(x)
    except Exception:
        return "UNK"
    if np.isnan(a):
        return "UNK"
    return "<30" if a < 30 else "30-44" if a < 45 else "45-59" if a < 60 else "60-74" if a < 75 else "75+"


def diam_bin(x):
    try:
        d = float(x)
    except Exception:
        return "UNK"
    if np.isnan(d):
        return "UNK"
    return "<5" if d < 5 else "5-9" if d < 10 else "10-14" if d < 15 else "15-19" if d < 20 else ">=20"


def mets(P, y):
    p = P.argmax(1)
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, p)), 4),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def per_class_recall(P, y, classes):
    p = P.argmax(1)
    return {c: round(float((p[y == i] == i).mean()), 3) for i, c in enumerate(classes)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pad", default=r"E:\SkinShield\padufes")
    ap.add_argument("--meta", default=r"E:\SkinShield\datasets\PAD-UFES-20\padufes_meta.csv")
    ap.add_argument("--imgdir", default=r"E:\SkinShield\datasets\PAD-UFES-20\images")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--batch", type=int, default=16)
    args = ap.parse_args()
    os.makedirs(args.pad, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    md = pd.read_csv(args.meta, low_memory=False)
    md["v3"] = md["diagnostic"].astype(str).map(MAP)
    mask5 = md["v3"].notna().values
    d = md[mask5].reset_index(drop=True)
    classes = sorted(d["v3"].unique())
    c2i = {c: i for i, c in enumerate(classes)}
    y = np.array([c2i[c] for c in d["v3"]])
    groups = d["patient_id"].astype(str).values
    print("[e39] PAD 5-class rows %d  classes %s" % (len(d), classes))

    # ---- image features (cache; rows in padufes_meta order)
    cache = os.path.join(args.pad, "padufes_cls12.npy")
    if os.path.exists(cache):
        F_all = np.load(cache).astype(np.float32)
        assert F_all.shape[0] == len(md)
    else:
        import open_clip
        model, _, preprocess = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
        model.eval()
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        model = model.to(dev)
        paths = [os.path.join(args.imgdir, str(f)) for f in md["image_file"]]
        feats = []
        with torch.no_grad():
            for k in range(0, len(paths), args.batch):
                imgs = []
                for p in paths[k:k + args.batch]:
                    try:
                        imgs.append(preprocess(Image.open(p).convert("RGB")))
                    except Exception:
                        imgs.append(torch.zeros(3, 224, 224))
                feats.append(model.encode_image(torch.stack(imgs).to(dev)).float().cpu().numpy())
                if (k // args.batch) % 30 == 0:
                    print("  pad %d/%d" % (min(k + args.batch, len(paths)), len(paths)), flush=True)
        F_all = np.concatenate(feats).astype(np.float16)
        np.save(cache, F_all)
        print("[e39] saved", cache)
    F_all = l2(F_all.astype(np.float32))
    F = F_all[mask5]

    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    folds = list(skf.split(np.zeros(len(y)), y, groups))
    out = {}

    # ---- symptom model B (same as E38; fold-honest OOF probabilities)
    d["age_bin"] = d["age"].map(age_bin)
    d["d1_bin"] = d["diameter_1"].map(diam_bin)
    d["d2_bin"] = d["diameter_2"].map(diam_bin)
    cols_b = SYMPTOMS + DEMO
    dicts = []
    for i in range(len(d)):
        dicts.append({("%s=%s" % (c, clean_val(d[c].iloc[i]))): 1.0 for c in cols_b})
    Xsym = DictVectorizer(sparse=True).fit_transform(dicts)
    P_sym = np.zeros((len(y), 5))
    for a, b in folds:
        clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Xsym[a], y[a])
        P_sym[b] = clf.predict_proba(Xsym[b])
    out["symptom_only"] = mets(P_sym, y)
    print("\n[e39] symptom-only (B) OOF: %s" % out["symptom_only"])

    # ---- PAD-trained image ceiling (patient-grouped CV)
    P_imgcv = np.zeros((len(y), 5))
    for a, b in folds:
        clf = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(F[a], y[a])
        P_imgcv[b] = clf.predict_proba(F[b])
    out["pad_trained_image_cv"] = mets(P_imgcv, y)
    print("[e39] PAD-trained image ceiling (CV): %s" % out["pad_trained_image_cv"])

    # ---- our image probes (trained outside PAD)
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
    tr5 = tr & np.isin(y3, classes)
    X5, y5 = X[tr5], np.array([c2i[c] for c in y3[tr5]])
    print("[e39] our train rows for the 5 classes: %d" % len(y5))
    clf_ours = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(X5, y5)
    assert list(clf_ours.classes_) == list(range(5))
    P_ours = clf_ours.predict_proba(F)
    out["our_probe"] = mets(P_ours, y)
    print("[e39] our 5-class probe (ours-only): %s" % out["our_probe"])
    print("   per-class recall:", per_class_recall(P_ours, y, classes))

    # combined: ours + DermaCon train x5 + DERM train x1
    Xc_parts, yc_parts, sw_parts = [X5], [y5], [np.ones(len(y5))]
    try:
        od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
        Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
        mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
        dd = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
        mdc = dd["split"].astype(str).eq("train").values & dd["v2"].isin(classes).values
        if mdc.sum():
            Xc_parts.append(Fd[mdc]); yc_parts.append(np.array([c2i[c] for c in dd.loc[mdc, "v2"]]))
            sw_parts.append(np.full(int(mdc.sum()), 5.0))
            print("[e39] + DermaCon train rows for 5 classes: %d" % int(mdc.sum()))
    except Exception as e:
        print("[e39] DermaCon rows skipped:", str(e)[:120])
    try:
        do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
        Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
        mde = (do["split"].astype(str) == "train").values & do["v2"].isin(classes).values
        if mde.sum():
            Xc_parts.append(Fde[mde]); yc_parts.append(np.array([c2i[c] for c in do.loc[mde, "v2"]]))
            sw_parts.append(np.ones(int(mde.sum())))
            print("[e39] + DERM12345 train rows for 5 classes: %d" % int(mde.sum()))
    except Exception as e:
        print("[e39] DERM rows skipped:", str(e)[:120])
    Xc = np.vstack(Xc_parts); yc = np.concatenate(yc_parts); swc = np.concatenate(sw_parts)
    clf_comb = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(Xc, yc, sample_weight=swc)
    P_comb = clf_comb.predict_proba(F)
    out["combined_probe"] = mets(P_comb, y)
    print("[e39] combined 5-class probe (ours+DC x5+DERM x1): %s" % out["combined_probe"])
    print("   per-class recall:", per_class_recall(P_comb, y, classes))

    # ---- fusion sweep: probability blend with symptom B (OOF)
    print("\n[e39] fusion: (1-w)*P_img + w*P_sym  [OOF symptom, external image probe]")
    for tag, P_img in (("our_probe", P_ours), ("combined", P_comb)):
        rows = []
        for w in (0.0, 0.25, 0.5, 0.75, 1.0):
            P = (1 - w) * P_img + w * P_sym
            m = mets(P, y)
            rows.append({"w": w, **m})
            print("  %-9s w=%.2f  acc %.4f  bal %.4f  F1 %.4f" % (tag, w, m["acc"], m["bal"], m["f1"]))
        out["fusion_" + tag] = rows
    best = max(out["fusion_combined"], key=lambda r: r["f1"])
    Pbest = (1 - best["w"]) * P_comb + best["w"] * P_sym
    out["best_fusion_per_class"] = per_class_recall(Pbest, y, classes)
    print("\n[e39] best combined fusion w=%.2f per-class recall: %s" % (
        best["w"], out["best_fusion_per_class"]))

    json.dump(out, open(os.path.join(args.pad, "e39_padufes_fusion.json"), "w"), indent=2)
    print("\n[e39] wrote e39_padufes_fusion.json")


if __name__ == "__main__":
    main()
