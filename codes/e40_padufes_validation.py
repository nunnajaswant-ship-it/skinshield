"""E40 - PAD-UFES-20 fusion validation: bootstrap CIs, nested fusion weight, field ablations.

Uses the E37 data / E38/E39 features (cached cls12, same folds, same models):
  - patient-cluster bootstrap (500 resamples) for the paired differences in accuracy and
    macro-F1: fused(combined,w=.5) vs combined image-only, vs symptom-only, vs PAD-trained
    image CV ceiling
  - nested fusion weight: for each outer fold choose w on the other folds' OOF rows, apply
    to the held-out fold -> honest nested-CV fused metric
  - symptom feature ablation: symptoms only -> +age/sex -> +site -> B -> B minus one block

    python e40_padufes_validation.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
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


def mets(pred, y):
    return {"acc": round(float(accuracy_score(y, pred)), 4),
            "bal": round(float(balanced_accuracy_score(y, pred)), 4),
            "f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pad", default=r"E:\SkinShield\padufes")
    ap.add_argument("--meta", default=r"E:\SkinShield\datasets\PAD-UFES-20\padufes_meta.csv")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    args = ap.parse_args()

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
    F = l2(np.load(os.path.join(args.pad, "padufes_cls12.npy")).astype(np.float32))[mask5]

    d["age_bin"] = d["age"].map(age_bin)
    d["d1_bin"] = d["diameter_1"].map(diam_bin)
    d["d2_bin"] = d["diameter_2"].map(diam_bin)

    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    folds = list(skf.split(np.zeros(len(y)), y, groups))

    def oof_probs(cols, C=1.0):
        dicts = [{("%s=%s" % (c, clean_val(d[c].iloc[i]))): 1.0 for c in cols} for i in range(len(d))]
        X = DictVectorizer(sparse=True).fit_transform(dicts)
        P = np.zeros((len(y), 5))
        for a, b in folds:
            clf = LogisticRegression(C=C, class_weight="balanced", max_iter=3000).fit(X[a], y[a])
            P[b] = clf.predict_proba(X[b])
        return P

    # symptom model B probabilities (same as E38/E39)
    cols_b = SYMPTOMS + DEMO
    P_sym = oof_probs(cols_b, C=1.0)

    # image probes (external: ours-only, combined) - same as E39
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
    tr5 = (split == "train") & keep & np.isin(y3, classes)
    X5, y5 = X[tr5], np.array([c2i[c] for c in y3[tr5]])

    clf_ours = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(X5, y5)
    P_ours = clf_ours.predict_proba(F)

    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    dd = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    mdc = dd["split"].astype(str).eq("train").values & dd["v2"].isin(classes).values
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train").values & do["v2"].isin(classes).values
    Xc = np.vstack([X5, Fd[mdc], Fde[mde]])
    yc = np.concatenate([y5, np.array([c2i[c] for c in dd.loc[mdc, "v2"]]),
                         np.array([c2i[c] for c in do.loc[mde, "v2"]])])
    swc = np.concatenate([np.ones(len(y5)), np.full(int(mdc.sum()), 5.0), np.ones(int(mde.sum()))])
    clf_comb = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(Xc, yc, sample_weight=swc)
    P_comb = clf_comb.predict_proba(F)

    # PAD-trained image CV (ceiling)
    P_cv = np.zeros((len(y), 5))
    for a, b in folds:
        clf = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(F[a], y[a])
        P_cv[b] = clf.predict_proba(F[b])

    P_fuse = 0.5 * P_comb + 0.5 * P_sym
    preds = {"fused_comb_w05": P_fuse.argmax(1), "image_comb": P_comb.argmax(1),
             "image_ours": P_ours.argmax(1), "symptom": P_sym.argmax(1), "image_cv": P_cv.argmax(1)}
    out = {k: mets(v, y) for k, v in preds.items()}
    print("[e40] base OOF metrics:")
    for k, v in out.items():
        print("  %-16s acc %.4f bal %.4f F1 %.4f" % (k, v["acc"], v["bal"], v["f1"]))

    # ---- patient-cluster bootstrap
    def boot_diff(a_name, b_name, nboot=500, seed=0):
        rng = np.random.RandomState(seed)
        pats, inv = np.unique(groups, return_inverse=True)
        order = [np.where(inv == i)[0] for i in range(len(pats))]
        da, df = [], []
        pa, pb = preds[a_name], preds[b_name]
        for _ in range(nboot):
            idx = np.concatenate([order[i] for i in rng.randint(0, len(pats), len(pats))])
            da.append(accuracy_score(y[idx], pa[idx]) - accuracy_score(y[idx], pb[idx]))
            df.append(f1_score(y[idx], pa[idx], average="macro", zero_division=0) -
                      f1_score(y[idx], pb[idx], average="macro", zero_division=0))
        da, df = np.array(da), np.array(df)
        return {"dacc_mean": round(float(da.mean()), 4), "dacc_ci95": [round(float(np.quantile(da, .025)), 4), round(float(np.quantile(da, .975)), 4)],
                "df1_mean": round(float(df.mean()), 4), "df1_ci95": [round(float(np.quantile(df, .025)), 4), round(float(np.quantile(df, .975)), 4)]}

    print("\n[e40] patient-cluster bootstrap (500 resamples, 95% CI):")
    boot = {}
    for b in ("image_comb", "symptom", "image_cv", "image_ours"):
        r = boot_diff("fused_comb_w05", b)
        boot["fused_vs_" + b] = r
        print("  fused - %-11s dAcc %+.4f [%+.4f, %+.4f] | dF1 %+.4f [%+.4f, %+.4f]" % (
            b, r["dacc_mean"], r["dacc_ci95"][0], r["dacc_ci95"][1],
            r["df1_mean"], r["df1_ci95"][0], r["df1_ci95"][1]))
    out["bootstrap"] = boot

    # ---- nested fusion weight
    wgrid = np.round(np.arange(0, 1.01, 0.1), 2)
    nested_pred = np.zeros(len(y), dtype=int)
    chosen = []
    for k, (a, b) in enumerate(folds):
        # choose w on the other folds' rows (all rows outside b)
        rest = np.setdiff1d(np.arange(len(y)), b)
        bestw, bestf1 = 0.5, -1.0
        for w in wgrid:
            pf = ((1 - w) * P_comb[rest] + w * P_sym[rest]).argmax(1)
            f1 = f1_score(y[rest], pf, average="macro", zero_division=0)
            if f1 > bestf1:
                bestf1, bestw = f1, w
        chosen.append(float(bestw))
        nested_pred[b] = ((1 - bestw) * P_comb[b] + bestw * P_sym[b]).argmax(1)
    out["nested_fusion"] = {**mets(nested_pred, y), "chosen_w": chosen}
    print("\n[e40] nested fusion (weight chosen on other folds): %s  w per fold: %s" % (
        out["nested_fusion"], chosen))

    # ---- symptom feature ablations
    ablation_sets = {
        "symptoms only": SYMPTOMS,
        "sym+age/sex": SYMPTOMS + ["age_bin", "gender"],
        "sym+site": SYMPTOMS + ["region"],
        "sym+age/sex/site": SYMPTOMS + ["age_bin", "gender", "region"],
        "B full": cols_b,
        "B - fitspatrick": [c for c in cols_b if c != "fitspatrick"],
        "B - diameters": [c for c in cols_b if c not in ("d1_bin", "d2_bin")],
        "B - age": [c for c in cols_b if c != "age_bin"],
        "B - sex": [c for c in cols_b if c != "gender"],
        "B - region": [c for c in cols_b if c != "region"],
    }
    print("\n[e40] symptom field ablations (OOF LR C=1, same folds):")
    abl = {}
    for name, cols in ablation_sets.items():
        P = oof_probs(cols, C=1.0)
        m = mets(P.argmax(1), y)
        abl[name] = m
        print("  %-18s acc %.4f bal %.4f F1 %.4f" % (name, m["acc"], m["bal"], m["f1"]))
    out["ablations"] = abl

    json.dump(out, open(os.path.join(args.pad, "e40_padufes_validation.json"), "w"), indent=2)
    print("\n[e40] wrote e40_padufes_validation.json")


if __name__ == "__main__":
    main()
