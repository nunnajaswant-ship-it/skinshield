"""E43 - image-predicted descriptor ("concept") head on DermaCon-IN (19 shared v3 classes).

Question: can the image model predict the 47 dermatologist descriptors itself (explanation
layer + human-in-the-loop checklist), and do predicted concepts help disease classification?

Steps (cached DermLIP cls12 features, DermaCon official train/test, all train 3,156 rows):
  1. 47 binary concept probes (LR, liblinear, C=1 balanced); train OOF via
     StratifiedGroupKFold(5, seed 42, groups Subject_ID); final models -> test probabilities.
  2. Concept accuracy on test: per-descriptor AUROC / AP.
  3. Disease tests on shared-19 official test (n=750; image = E28-B final model restricted-19):
       - image-only
       - ground-truth concepts only (47 binary) -> LR
       - predicted concepts only (OOF-stacked) -> LR
       - fusion blends: image + predicted-concept clf, image + ground-truth-concept clf
       - assisted checklist: confirm top-N MI descriptors as truth, rest predicted (N=5,10,15,25)

    python e43_dermacon_concept_head.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import (accuracy_score, average_precision_score, balanced_accuracy_score,
                             f1_score, roc_auc_score)
from sklearn.model_selection import StratifiedGroupKFold


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def clean_val(x):
    if x is None:
        return "UNK"
    s = str(x).strip()
    if s == "" or s.lower() in ("nan", "none", "na"):
        return "UNK"
    return " ".join(s.split())


def mets(P, y):
    p = P.argmax(1)
    return {"acc": round(float(accuracy_score(y, p)), 4),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def fit_concepts(Xtr, Ytr, Xva):
    """Fit one binary LR per descriptor, return P(Y=1|Xva) (n_va, n_concepts)."""
    P = np.zeros((len(Xva), Ytr.shape[1]), dtype=np.float32)
    for j in range(Ytr.shape[1]):
        yj = Ytr[:, j]
        if yj.min() == yj.max():
            P[:, j] = float(yj.mean())
            continue
        clf = LogisticRegression(C=1.0, class_weight="balanced", solver="liblinear", max_iter=2000)
        clf.fit(Xtr, yj)
        P[:, j] = clf.predict_proba(Xva)[:, 1]
    return P


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", default=r"E:\SkinShield\datasets\DermaCon-IN\METADATA\Skin_Metadata-1.csv")
    ap.add_argument("--mapping", default=r"E:\SkinShield\dermacon\dermacon_v2.csv")
    ap.add_argument("--order", default=r"E:\SkinShield\dermacon\dermacon_order.csv")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    # ---------- DermaCon metadata + features
    raw = pd.read_csv(args.meta, low_memory=False)
    rcols = [c for c in ("Image_name", "Descriptors", "Subject_ID") if c in raw.columns]
    raw = raw[rcols].drop_duplicates("Image_name")
    mp = pd.read_csv(args.mapping, low_memory=False)
    od = pd.read_csv(args.order).merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"),
                                       on="Image_name", how="left")
    od = od.merge(raw, on="Image_name", how="left")
    od["v3"] = od["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    classes = None  # set after loading our data (below)
    n_od = len(od)
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    assert Fd.shape[0] == n_od

    # our classes (37) to filter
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
    classes = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    ytr37 = np.array([c2i[c] for c in y3[tr]])

    msk = od["v3"].isin(classes).values
    od = od[msk].reset_index(drop=True)
    Fd = Fd[msk]
    train_mask = od["split"].astype(str).eq("train").values
    test_mask = od["split"].astype(str).eq("test").values
    vc = od["v3"].value_counts()
    shared = sorted(vc[vc >= 15].index)
    p2i = {c: i for i, c in enumerate(shared)}
    tr_sh = train_mask & od["v3"].isin(shared).values
    te_sh = test_mask & od["v3"].isin(shared).values
    print("[e43] mapped rows %d (train %d test %d) shared-19 train %d test %d" % (
        len(od), int(train_mask.sum()), int(test_mask.sum()), int(tr_sh.sum()), int(te_sh.sum())))

    # descriptors binary matrix (47)
    def desc_list(s):
        out = []
        for part in str(s).split(","):
            p = clean_val(part)
            if p != "UNK":
                out.append(p)
        return out

    dlist = [desc_list(s) for s in od["Descriptors"].values]
    dv = DictVectorizer(sparse=True)
    Dsp = dv.fit_transform([{"d=%s" % d: 1.0 for d in ds} for ds in dlist])
    cnames = [x[2:] for x in dv.get_feature_names_out()]
    Dd = Dsp.toarray().astype(np.float32)
    J = Dd.shape[1]
    print("[e43] descriptors %d" % J)

    # ---------- concept probes: OOF on train rows + final -> test
    subj = od["Subject_ID"].astype(str).fillna("NA").values
    yfac = pd.factorize(od["v3"])[0]
    tr_rows = np.where(train_mask)[0]
    te_rows = np.where(test_mask)[0]
    Xtr = Fd[tr_rows]
    Dtr = Dd[tr_rows]
    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    P_oof_full = np.zeros((len(od), J), dtype=np.float32)
    for k, (a, b) in enumerate(skf.split(Xtr, yfac[tr_rows], subj[tr_rows])):
        Pv = fit_concepts(Xtr[a], Dtr[a], Xtr[b])
        P_oof_full[tr_rows[b]] = Pv
        print("  concept fold %d done" % (k + 1), flush=True)
    P_test_full = np.zeros((len(od), J), dtype=np.float32)
    P_test_full[te_rows] = fit_concepts(Xtr, Dtr, Fd[te_rows])
    print("[e43] concept models done", flush=True)

    # concept accuracy on test rows (all mapped test 767)
    rows = []
    for j, nm in enumerate(cnames):
        yj = Dd[te_rows, j]
        pj = P_test_full[te_rows, j]
        pos = int(yj.sum())
        if 0 < pos < len(yj):
            rows.append({"descriptor": nm, "n_pos": pos, "auroc": round(float(roc_auc_score(yj, pj)), 3),
                         "ap": round(float(average_precision_score(yj, pj)), 3)})
        else:
            rows.append({"descriptor": nm, "n_pos": pos, "auroc": None, "ap": None})
    cd = pd.DataFrame(rows).sort_values("auroc", ascending=False)
    cd.to_csv(os.path.join(args.out, "e43_concept_auroc.csv"), index=False)
    valid = cd.dropna(subset=["auroc"])
    print("\n[e43] concept prediction quality on DermaCon test (n=%d): mean AUROC %.3f  median %.3f" % (
        len(te_rows), valid["auroc"].mean(), valid["auroc"].median()))
    print("  top-10:", ", ".join("%s(%.2f)" % (r.descriptor, r.auroc) for r in valid.head(10).itertuples()))
    print("  bottom-10:", ", ".join("%s(%.2f)" % (r.descriptor, r.auroc) for r in valid.tail(10).itertuples()))

    # ---------- image probabilities: final 37-class model (E28-B) restricted-19
    od_img = pd.read_csv(args.order).merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"),
                                           on="Image_name", how="left")
    od_img["v3"] = od_img["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    mk2 = od_img["v3"].isin(classes).values
    od_img = od_img[mk2].reset_index(drop=True)
    Fd2 = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))[mk2]
    dc_tr = od_img["split"].astype(str).eq("train").values
    dc_te = od_img["split"].astype(str).eq("test").values
    ydc_tr = np.array([c2i[c] for c in od_img.loc[dc_tr, "v3"]])
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train").values & do["v2"].isin(classes).values
    Xde = Fde[mde]
    yde = np.array([c2i[c] for c in do.loc[mde, "v2"]])
    Xc = np.vstack([X[tr], Fd2[dc_tr], Xde])
    yc = np.concatenate([ytr37, ydc_tr, yde])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0), np.ones(len(yde))])
    print("[e43] fitting final 37-class model (%d rows) ..." % len(yc), flush=True)
    clf37 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced").fit(Xc, yc, sample_weight=sw)
    te_sh_img = dc_te & od_img["v3"].isin(shared).values
    assert (od_img.loc[te_sh_img, "Image_name"].astype(str).values == od.loc[te_sh, "Image_name"].astype(str).values).all()
    P37 = clf37.predict_proba(Fd2[te_sh_img])
    cols = [c2i[c] for c in shared]
    S19 = np.log(np.clip(P37[:, cols], 1e-12, 1.0))
    S19 = S19 - S19.max(1, keepdims=True)
    P_img19 = np.exp(S19) / np.exp(S19).sum(1, keepdims=True)
    y_sh = np.array([p2i[c] for c in od.loc[te_sh, "v3"]])
    np.save(os.path.join(args.out, "e43_pimg19_test.npy"), P_img19.astype(np.float32))
    out = {"image_only": mets(P_img19, y_sh)}
    print("\n[e43] image-only restricted-19:", out["image_only"])

    ytr_sh = np.array([p2i[c] for c in od.loc[tr_sh, "v3"]])
    yte_sh = y_sh
    # ---------- disease classifiers on concepts
    # ground truth concepts only
    clf_gt = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Dd[tr_sh], ytr_sh)
    P_gt = clf_gt.predict_proba(Dd[te_sh])
    out["gt_concepts_only"] = mets(P_gt, yte_sh)
    # predicted concepts only (stacked, OOF train)
    clf_pr = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(P_oof_full[tr_sh], ytr_sh)
    P_pr = clf_pr.predict_proba(P_test_full[te_sh])
    out["pred_concepts_only"] = mets(P_pr, yte_sh)
    print("[e43] gt-concepts-only:", out["gt_concepts_only"])
    print("[e43] pred-concepts-only:", out["pred_concepts_only"])

    # ---------- fusion sweeps
    def sweep(Pm, tag):
        rs = []
        for w in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 1.0):
            m = mets((1 - w) * P_img19 + w * Pm, yte_sh)
            rs.append({"w": w, **m})
        best = max(rs, key=lambda r: r["f1"])
        print("  %-18s best w=%.2f -> acc %.4f bal %.4f F1 %.4f" % (tag, best["w"], best["acc"], best["bal"], best["f1"]))
        return rs, best

    print("\n[e43] fusion: image + concept-classifier probabilities:")
    fpr, bpr = sweep(P_pr, "pred concepts")
    fgt, bgt = sweep(P_gt, "gt concepts")
    out["fusion_pred_concepts"] = fpr
    out["fusion_gt_concepts"] = fgt

    # ---------- assisted checklist: confirm top-N MI descriptors as truth, rest predicted
    Dtr_sh_bin = (Dd[tr_sh] > 0).astype(np.int8)
    mi = mutual_info_classif(Dtr_sh_bin, ytr_sh, discrete_features=True, random_state=0)
    order = np.argsort(-mi)
    print("\n[e43] assisted checklist (confirm top-N MI descriptors; rest = predicted):")
    assist = {}
    for N in (5, 10, 15, 25):
        conf = order[:N]
        Mtr = P_oof_full[tr_sh].copy()
        Mte = P_test_full[te_sh].copy()
        Mtr[:, conf] = Dd[tr_sh][:, conf]
        Mte[:, conf] = Dd[te_sh][:, conf]
        clf_m = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Mtr, ytr_sh)
        mm = mets(clf_m.predict_proba(Mte), yte_sh)
        assist[str(N)] = mm
        print("  N=%2d  acc %.4f bal %.4f F1 %.4f" % (N, mm["acc"], mm["bal"], mm["f1"]))
    out["assisted_checklist"] = assist
    out["assisted_topN_descriptors"] = {str(N): [str(cnames[j]) for j in order[:N]] for N in (5, 10, 15, 25)}
    out["concept_auroc_summary"] = {"mean": round(float(valid["auroc"].mean()), 4),
                                    "median": round(float(valid["auroc"].median()), 4)}

    json.dump(out, open(os.path.join(args.out, "e43_concept_head.json"), "w"), indent=2)
    print("\n[e43] wrote e43_concept_head.json, e43_concept_auroc.csv")


if __name__ == "__main__":
    main()
