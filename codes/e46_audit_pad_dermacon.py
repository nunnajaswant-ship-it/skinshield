"""E46 - red-team audit for PAD-UFES symptom fusion and DermaCon descriptor fusion.

PAD-UFES-20 (5 classes, patient-grouped CV):
  1. missingness by class for the 4 blank-block fields (gender, fitspatrick, diameter_1/2);
     retrain symptom-B OOF WITHOUT any UNK-valued tokens (removes missingness shortcuts)
  2. multi-seed fold reassignment (seeds 0,1,2,7) for symptom-only and fused (w=0.4)
  3. label-permutation sanity (OOF balanced should be ~ chance)
  4. image overlap: max cosine of PAD images to each training source (our train / DermaCon /
     DERM12345) + nearest-neighbour same-class rate

DermaCon-IN shared-19 test (n=750):
  5. print all descriptor names (confirm morphology, no diagnosis terms)
  6. near-duplicate exclusion: image cosine test->train; re-score fusion w=0.5 without >0.95 rows
  7. descriptor-row permutation sanity for the fusion

    python e46_audit_pad_dermacon.py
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

PAD_MAP = {"BCC": "basal cell carcinoma", "SCC": "squamous cell carcinoma", "MEL": "melanoma",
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
    return " ".join(s.split())


def mets(P, y):
    p = P.argmax(1)
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, p)), 4),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def oof_lr(X, y, folds, C=1.0):
    K = int(max(y)) + 1
    P = np.zeros((len(y), K))
    for a, b in folds:
        c = LogisticRegression(C=C, class_weight="balanced", max_iter=3000).fit(X[a], y[a])
        P[b] = c.predict_proba(X[b])
    return P


def nn_overlap(A, B, block=512):
    """max cosine and argmax of every row of A against B."""
    mx = np.empty(len(A), dtype=np.float32)
    ix = np.empty(len(A), dtype=np.int64)
    for i in range(0, len(A), block):
        S = A[i:i + block] @ B.T
        j = S.argmax(1)
        ix[i:i + block] = j
        mx[i:i + block] = S[np.arange(len(j)), j]
    return mx, ix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--padmeta", default=r"E:\SkinShield\datasets\PAD-UFES-20\padufes_meta.csv")
    ap.add_argument("--padcache", default=r"E:\SkinShield\padufes\padufes_cls12.npy")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--skinmeta", default=r"E:\SkinShield\datasets\DermaCon-IN\METADATA\Skin_Metadata-1.csv")
    ap.add_argument("--padout", default=r"E:\SkinShield\padufes")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    out = {}

    # =================== shared: our e1 data ===================
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    man_u = man.drop_duplicates("filename")
    meta = idx[["filename"]].merge(man_u[["filename", "condition"]], on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep

    # =================== PAD-UFES part ===================
    md = pd.read_csv(args.padmeta, low_memory=False)
    md["v3"] = md["diagnostic"].astype(str).map(PAD_MAP)
    mask5 = md["v3"].notna().values
    d = md[mask5].reset_index(drop=True)
    classes5 = sorted(d["v3"].unique())
    c5i = {c: i for i, c in enumerate(classes5)}
    y5 = np.array([c5i[c] for c in d["v3"]])
    groups = d["patient_id"].astype(str).values
    Fpad = l2(np.load(args.padcache).astype(np.float32))[mask5]
    # derived fields (E38/E39/E44 bins)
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
            a = float(x)
        except Exception:
            return "UNK"
        if np.isnan(a):
            return "UNK"
        return "<5" if a < 5 else "5-9" if a < 10 else "10-14" if a < 15 else "15-19" if a < 20 else ">=20"

    d["age_bin"] = d["age"].map(age_bin)
    d["d1_bin"] = d["diameter_1"].map(diam_bin)
    d["d2_bin"] = d["diameter_2"].map(diam_bin)

    def build_dicts(cols, drop_unk=False):
        ds = []
        for i in range(len(d)):
            t = {}
            for c in cols:
                v = clean_val(d[c].iloc[i])
                if drop_unk and v == "UNK":
                    continue
                t["%s=%s" % (c, v)] = 1.0
            ds.append(t)
        return ds

    cols_b = SYMPTOMS + DEMO
    Xsym = DictVectorizer(sparse=True).fit_transform(build_dicts(cols_b))
    folds42 = list(StratifiedGroupKFold(5, shuffle=True, random_state=42).split(
        np.zeros(len(y5)), y5, groups))
    P_sym = oof_lr(Xsym, y5, folds42, C=1.0)
    out["pad_B_base"] = mets(P_sym, y5)
    print("[e46] PAD symptom-B baseline (seed 42) %s" % out["pad_B_base"])

    # 1. missingness by class + UNK-free retrain
    print("\n[e46] (1) PAD missingness (% UNK) by class:")
    cols4 = ["gender", "fitspatrick", "diameter_1", "diameter_2"]
    hdr = "  %-24s %8s " % ("class", "n") + " ".join("%11s" % c[:11] for c in cols4) + " %9s" % "all4_blank"
    print(hdr)
    for c in classes5:
        m = d["v3"].values == c
        pcts = [100.0 * (d[c2].map(clean_val).values[m] == "UNK").mean() for c2 in cols4]
        allblank = 100.0 * np.mean([all(clean_val(d[c2].iloc[i]) == "UNK" for c2 in cols4) for i in np.where(m)[0]])
        print("  %-24s %8d " % (c, int(m.sum())) + " ".join("%10.1f%%" % p for p in pcts) + " %8.1f%%" % allblank)

    Xsym_nu = DictVectorizer(sparse=True).fit_transform(build_dicts(cols_b, drop_unk=True))
    P_nu = oof_lr(Xsym_nu, y5, folds42, C=1.0)
    out["pad_B_noUNK"] = mets(P_nu, y5)
    print("[e46] symptom-B WITHOUT UNK tokens: %s  (delta bal %+.4f, F1 %+.4f)" % (
        out["pad_B_noUNK"], out["pad_B_noUNK"]["bal"] - out["pad_B_base"]["bal"],
        out["pad_B_noUNK"]["f1"] - out["pad_B_base"]["f1"]))
    comp = np.ones(len(d), dtype=bool)
    for c2 in cols4:
        comp &= (d[c2].map(clean_val).values != "UNK")
    mc = mets(P_sym[comp], y5[comp])
    print("[e46] symptom-B on complete-case rows only (n=%d): %s" % (int(comp.sum()), mc))
    out["pad_B_complete_case"] = mc

    # image-combined probe P_comb (E39/E44 recipe)
    tr5 = tr & np.isin(y3, classes5)
    X5, yy5 = X[tr5], np.array([c5i[c] for c in y3[tr5]])
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    od_m = pd.read_csv(os.path.join(args.out, "dermacon_order.csv")).merge(
        mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    od_m["v3"] = od_m["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    mm = od_m["v3"].isin(classes5).values
    Fd_m = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))[mm]
    od_mf = od_m[mm].reset_index(drop=True)
    dcm = od_mf["split"].astype(str).eq("train").values
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train").values & do["v2"].isin(classes5).values
    Xc = np.vstack([X5, Fd_m[dcm], Fde[mde]])
    yc = np.concatenate([yy5, np.array([c5i[c] for c in od_mf.loc[dcm, "v3"]]),
                         np.array([c5i[c] for c in do.loc[mde, "v2"]])])
    sw = np.concatenate([np.ones(len(yy5)), np.full(int(dcm.sum()), 5.0), np.ones(int(mde.sum()))])
    clf_c = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(Xc, yc, sample_weight=sw)
    P_comb = clf_c.predict_proba(Fpad)
    out["pad_image_probe"] = mets(P_comb, y5)

    # 2. multi-seed fold reassignment
    print("\n[e46] (2) PAD multi-seed group-CV stability (symptom-B & fused w=0.4):")
    seeds = []
    for seed in (0, 1, 2, 7):
        folds_s = list(StratifiedGroupKFold(5, shuffle=True, random_state=seed).split(
            np.zeros(len(y5)), y5, groups))
        Ps = oof_lr(Xsym, y5, folds_s, C=1.0)
        Pf = 0.6 * P_comb + 0.4 * Ps
        ms, mf = mets(Ps, y5), mets(Pf, y5)
        seeds.append({"seed": seed, "symptom": ms, "fused": mf})
        print("  seed %d | symptom acc %.4f bal %.4f F1 %.4f | fused acc %.4f bal %.4f F1 %.4f" % (
            seed, ms["acc"], ms["bal"], ms["f1"], mf["acc"], mf["bal"], mf["f1"]))
    out["pad_seeds"] = seeds

    # 3. label permutation
    rng = np.random.RandomState(0)
    yperm = y5[rng.permutation(len(y5))]
    Pp = oof_lr(Xsym, yperm, folds42, C=1.0)
    out["pad_permutation"] = mets(Pp, yperm)
    print("\n[e46] (3) PAD label-permutation sanity: OOF %s (chance balanced ~0.20)" % out["pad_permutation"])

    # 4. PAD image overlap with training sources
    print("\n[e46] (4) PAD image overlap with training sources (max cosine):")
    src_stats = {}
    sp = [("our-train", X[tr], y3[tr].astype(str))]
    od_all = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    mp2 = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    odd = od_all.merge(mp2[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    odd["v3"] = odd["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    Fda = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    dc_trm = odd["split"].astype(str).eq("train").values
    sp.append(("dermacon-train", Fda[dc_trm], odd.loc[dc_trm, "v3"].astype(str).values))
    do2 = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde2 = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    dtr = do2["split"].astype(str).eq("train").values
    sp.append(("derm12345-train", Fde2[dtr], do2.loc[dtr, "v2"].astype(str).values))
    y5_names = d["v3"].astype(str).values
    for tag, B, yB in sp:
        mxp, ixp = nn_overlap(Fpad, B)
        same = float(np.mean(yB[ixp] == y5_names))
        src_stats[tag] = {"median": round(float(np.median(mxp)), 4), "p99": round(float(np.quantile(mxp, .99)), 4),
                          "max": round(float(mxp.max()), 4), "gt99": int((mxp > 0.99).sum()),
                          "gt95": int((mxp > 0.95).sum()), "nn_same_class": round(same, 4)}
        print("  vs %-18s median %.3f p99 %.3f max %.3f | >0.99 %d  >0.95 %d | NN same class %.3f" % (
            tag, src_stats[tag]["median"], src_stats[tag]["p99"], src_stats[tag]["max"],
            src_stats[tag]["gt99"], src_stats[tag]["gt95"], same))
    out["pad_overlap"] = src_stats

    # =================== DermaCon part ===================
    print("\n[e46] (5) DermaCon descriptor names:")
    raw = pd.read_csv(args.skinmeta, low_memory=False)
    dnames = set()
    for s in raw["Descriptors"].dropna().astype(str):
        for part in s.split(","):
            p = clean_val(part)
            if p != "UNK":
                dnames.add(p)
    print("  %d descriptors: %s" % (len(dnames), ", ".join(sorted(dnames))))

    # meta+D probabilities aligned to shared-19 test (E41/E44 recipe)
    rk = [c for c in ("Image_name", "Body_part", "Descriptors") if c in raw.columns]
    raw2 = raw[rk].drop_duplicates("Image_name")
    dm = mp.merge(raw2, on="Image_name", how="left").reset_index(drop=True)
    dm["v3"] = dm["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    vc = dm["v3"].value_counts()
    shared = sorted(vc[vc >= 15].index)
    p2i = {c: i for i, c in enumerate(shared)}
    trm = dm["split"].astype(str).eq("train").values & dm["v3"].isin(shared).values
    ytr_sh = np.array([p2i[c] for c in dm.loc[trm, "v3"]])

    def row_tokens(r):
        t = {"age=%s" % clean_val(r.get("Age", "")): 1.0,
             "sex=%s" % clean_val(r.get("Sex", "")): 1.0,
             "fst=%s" % clean_val(r.get("Fitzpatrick", "")): 1.0,
             "mst=%s" % clean_val(r.get("Monk_skin_tone", "")): 1.0}
        for part in str(r.get("Body_part", "")).split(","):
            p = clean_val(part)
            if p != "UNK":
                t["site=%s" % p] = 1.0
        for part in str(r.get("Descriptors", "")).split(","):
            p = clean_val(part)
            if p != "UNK":
                t["desc=%s" % p] = 1.0
        return t

    Xall = DictVectorizer(sparse=True).fit_transform([row_tokens(r) for r in dm.to_dict(orient="records")])
    clf_m = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Xall[trm], ytr_sh)
    P_all = clf_m.predict_proba(Xall)
    od = od_all.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    od["v3"] = od["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    te_sh = od["split"].astype(str).eq("test").values & od["v3"].isin(shared).values
    tr_sh = od["split"].astype(str).eq("train").values & od["v3"].isin(shared).values
    y_sh = np.array([p2i[c] for c in od.loc[te_sh, "v3"]])
    name_pos = {str(nm): i for i, nm in enumerate(dm["Image_name"].astype(str))}
    pos = np.array([name_pos[str(nm)] for nm in od.loc[te_sh, "Image_name"]])
    P_metaD = P_all[pos]
    P_img19 = np.load(os.path.join(args.out, "e43_pimg19_test.npy")).astype(np.float32)
    assert P_img19.shape == P_metaD.shape
    Fd = Fda
    Pmx = (Fd[te_sh] @ Fd[tr_sh].T).max(1)

    print("\n[e46] (6) DermaCon shared-19 near-duplicate exclusion:")
    print("  test->train image max cosine: median %.3f p99 %.3f max %.3f | >0.99 %d  >0.95 %d" % (
        np.median(Pmx), np.quantile(Pmx, .99), Pmx.max(), int((Pmx > 0.99).sum()), int((Pmx > 0.95).sum())))
    P_f = 0.5 * P_img19 + 0.5 * P_metaD
    m_all = mets(P_f, y_sh)
    mask = Pmx <= 0.95
    m_ex = mets(P_f[mask], y_sh[mask])
    mi_all, mi_ex = mets(P_img19, y_sh), mets(P_img19[mask], y_sh[mask])
    print("  fused w=.5 all: %s | excluding >0.95 (%d rows): %s" % (m_all, int((~mask).sum()), m_ex))
    print("  image-only all: %s | excluding >0.95: %s" % (mi_all, mi_ex))
    out["dermacon_neardup"] = {"n_gt99": int((Pmx > 0.99).sum()), "n_gt95": int((Pmx > 0.95).sum()),
                                "fused_all": m_all, "fused_excl95": m_ex,
                                "image_all": mi_all, "image_excl95": mi_ex}
    # 7. permutation sanity: shuffle meta+D rows
    rng = np.random.RandomState(1)
    P_perm = 0.5 * P_img19 + 0.5 * P_metaD[rng.permutation(len(P_metaD))]
    out["dermacon_perm_fused"] = mets(P_perm, y_sh)
    print("\n[e46] (7) DermaCon meta+D row-permutation sanity: fused w=.5 %s (real %.4f acc)" % (
        out["dermacon_perm_fused"], m_all["acc"]))

    json.dump(out, open(os.path.join(args.padout, "e46_audit_pad_dermacon.json"), "w"), indent=2)
    print("\n[e46] wrote e46_audit_pad_dermacon.json")


if __name__ == "__main__":
    main()
