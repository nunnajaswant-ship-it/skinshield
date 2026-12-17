"""E44 - top-1/3/5 (and full metrics) for the COMBINED image+text models on the three beds.

A. In-domain v3 sealed test (37 classes): image cls12 + union word+char TF-IDF of
   de-leak v2 captions (E36 recipe), LR C=3 balanced; full test & dedup>0.95.
   (needs e36_deleak_v2.py beside this script for deleak_v2)
B. PAD-UFES-20 (5 classes, patient-grouped): symptom-B OOF probs + combined image probe;
   fused at w=0.4 (nested choice from E40); image / symptom / fused top-k.
C. DermaCon-IN shared-19 official test (n=750): image P_img19 from E43 cache
   (e43_pimg19_test.npy) + meta+D descriptor LR probs (E41 recipe), fused w=0.5.

    python e44_combined_topk.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_extraction.text import TfidfVectorizer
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


def topk(S, y, ks=(1, 3, 5)):
    order = np.argsort(-S, axis=1)
    return {"top%d" % k: round(float(np.any(order[:, :k] == y[:, None], axis=1).mean()), 4) for k in ks}


def mets(S, y):
    p = S.argmax(1)
    return {"n": int(len(y)), **topk(S, y),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def show(tag, S, y):
    m = mets(S, y)
    print("  %-40s n=%5d  top1 %.2f%%  top3 %.2f%%  top5 %.2f%%  bal %.4f  F1 %.4f" % (
        tag, m["n"], 100 * m["top1"], 100 * m["top3"], 100 * m["top5"], m["bal"], m["f1"]), flush=True)
    return m


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--padmeta", default=r"E:\SkinShield\datasets\PAD-UFES-20\padufes_meta.csv")
    ap.add_argument("--padcache", default=r"E:\SkinShield\padufes\padufes_cls12.npy")
    ap.add_argument("--padout", default=r"E:\SkinShield\padufes")
    ap.add_argument("--skinmeta", default=r"E:\SkinShield\datasets\DermaCon-IN\METADATA\Skin_Metadata-1.csv")
    ap.add_argument("--mapping", default=r"E:\SkinShield\dermacon\dermacon_v2.csv")
    ap.add_argument("--order", default=r"E:\SkinShield\dermacon\dermacon_order.csv")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    try:
        from e36_deleak_v2 import deleak_v2
    except Exception as e:
        raise SystemExit("need e36_deleak_v2.py beside this script (deleak_v2): %s" % e)

    out = {}

    # ---------------- shared: our e1 data ----------------
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    cap_col = "caption" if "caption" in man.columns else "truncated_caption"
    man_u = man.drop_duplicates("filename")
    meta = idx[["filename"]].merge(man_u[["filename", "condition", cap_col]].rename(
        columns={cap_col: "_cap"}), on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes37 = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes37)}

    # ================ A. in-domain: image + union TF-IDF (de-leak v2) ================
    print("\n[A] IN-DOMAIN v3 sealed test - image cls12 + union word/char TF-IDF (de-leak v2)", flush=True)
    sel = np.where(tr | te)[0]
    tr_s, te_s = tr[sel], te[sel]
    y = np.array([c2i.get(c, -1) for c in y3[sel]])
    Xs = X[sel]
    cap_vals = meta["_cap"].values
    caps2 = [deleak_v2(cap_vals[i], y3[i]) for i in sel]
    tr_texts = [caps2[i] for i in np.where(tr_s)[0]]
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=60000, sublinear_tf=True)
    wv.fit(tr_texts)
    Aw = wv.transform(caps2)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000, sublinear_tf=True)
    cv.fit(tr_texts)
    Ac = cv.transform(caps2)
    Au = sparse.hstack([Aw, Ac]).tocsr()
    F = sparse.hstack([sparse.csr_matrix(Xs), Au]).tocsr()
    print("  fitting union TF-IDF + image LR (%d dims) ..." % F.shape[1], flush=True)
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
    clf.fit(F[tr_s], y[tr_s])
    S = clf.predict_proba(F[te_s])
    # dedup mask (image cos test->train)
    Xtr_s, Xte_s = Xs[tr_s], Xs[te_s]
    mx = np.empty(len(Xte_s), dtype=np.float32)
    for i in range(0, len(mx), 512):
        mx[i:i + 512] = (Xte_s[i:i + 512] @ Xtr_s.T).max(1)
    mask95 = mx <= 0.95
    out["indomain_full"] = show("image+text union (de-leak v2) - full", S, y[te_s])
    out["indomain_dedup95"] = show("image+text union - dedup>0.95 (n=%d)" % int(mask95.sum()), S[mask95], y[te_s][mask95])

    # ================ B. PAD-UFES-20 (5 classes) ================
    print("\n[B] PAD-UFES-20 (5 classes, patient-grouped CV) - image + symptom-B fusion w=0.4", flush=True)
    md = pd.read_csv(args.padmeta, low_memory=False)
    md["v3"] = md["diagnostic"].astype(str).map(PAD_MAP)
    mask5 = md["v3"].notna().values
    d = md[mask5].reset_index(drop=True)
    c5 = sorted(d["v3"].unique())
    c5i = {c: i for i, c in enumerate(c5)}
    y5 = np.array([c5i[c] for c in d["v3"]])
    groups = d["patient_id"].astype(str).values
    Fpad = l2(np.load(args.padcache).astype(np.float32))[mask5]
    folds = list(StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42).split(
        np.zeros(len(y5)), y5, groups))
    def diam_bin(x):
        try:
            dd = float(x)
        except Exception:
            return "UNK"
        if np.isnan(dd):
            return "UNK"
        return "<5" if dd < 5 else "5-9" if dd < 10 else "10-14" if dd < 15 else "15-19" if dd < 20 else ">=20"

    def age_bin(x):
        try:
            a = float(x)
        except Exception:
            return "UNK"
        if np.isnan(a):
            return "UNK"
        return "<30" if a < 30 else "30-44" if a < 45 else "45-59" if a < 60 else "60-74" if a < 75 else "75+"

    d["age_bin"] = d["age"].map(age_bin)
    d["d1_bin"] = d["diameter_1"].map(diam_bin)
    d["d2_bin"] = d["diameter_2"].map(diam_bin)
    dicts = [{("%s=%s" % (c, clean_val(d[c].iloc[i]))): 1.0 for c in SYMPTOMS + DEMO} for i in range(len(d))]
    Xsym = DictVectorizer(sparse=True).fit_transform(dicts)
    P_sym = np.zeros((len(y5), 5))
    for a, b in folds:
        c_ = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Xsym[a], y5[a])
        P_sym[b] = c_.predict_proba(Xsym[b])

    # combined image probe (ours + DermaCon x5 + DERM x1)
    tr5 = tr & np.isin(y3, c5)
    X5, yy5 = X[tr5], np.array([c5i[c] for c in y3[tr5]])
    od_m = pd.read_csv(args.order).merge(pd.read_csv(args.mapping, low_memory=False)[
        ["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    od_m["v3"] = od_m["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    mm = od_m["v3"].isin(c5).values
    Fd_m = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))[mm]
    od_mf = od_m[mm].reset_index(drop=True)
    dcm = od_mf["split"].astype(str).eq("train").values
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train").values & do["v2"].isin(c5).values
    Xc = np.vstack([X5, Fd_m[dcm], Fde[mde]])
    yc = np.concatenate([yy5, np.array([c5i[c] for c in od_mf.loc[dcm, "v3"]]),
                         np.array([c5i[c] for c in do.loc[mde, "v2"]])])
    sw = np.concatenate([np.ones(len(yy5)), np.full(int(dcm.sum()), 5.0), np.ones(int(mde.sum()))])
    clf_c = LogisticRegression(C=3.0, class_weight="balanced", max_iter=3000).fit(Xc, yc, sample_weight=sw)
    P_comb = clf_c.predict_proba(Fpad)
    P_fuse = 0.6 * P_comb + 0.4 * P_sym
    out["pad_image"] = show("image-only (combined probe)", P_comb, y5)
    out["pad_symptom"] = show("symptom-only (B, OOF)", P_sym, y5)
    out["pad_fused"] = show("fused image+symptom w=0.4", P_fuse, y5)

    # ================ C. DermaCon-IN shared-19 ================
    print("\n[C] DermaCon-IN official test shared-19 (n=750) - image + meta+D descriptors fusion w=0.5", flush=True)
    raw = pd.read_csv(args.skinmeta, low_memory=False)
    rkeep = [c for c in ("Image_name", "Body_part", "Descriptors") if c in raw.columns]
    raw = raw[rkeep].drop_duplicates("Image_name")
    mp = pd.read_csv(args.mapping, low_memory=False)
    dm = mp.merge(raw, on="Image_name", how="left").reset_index(drop=True)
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

    recs = dm.to_dict(orient="records")
    Xall = DictVectorizer(sparse=True).fit_transform([row_tokens(r) for r in recs])
    clf_m = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Xall[trm], ytr_sh)
    P_all = clf_m.predict_proba(Xall)
    od = pd.read_csv(args.order).merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"),
                                       on="Image_name", how="left")
    od["v3"] = od["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    te_sh = od["split"].astype(str).eq("test").values & od["v3"].isin(shared).values
    y_sh = np.array([p2i[c] for c in od.loc[te_sh, "v3"]])
    name_pos = {str(nm): i for i, nm in enumerate(dm["Image_name"].astype(str))}
    pos = np.array([name_pos[str(nm)] for nm in od.loc[te_sh, "Image_name"]])
    P_metaD = P_all[pos]
    assert (dm.loc[pos, "v3"].map(p2i).values == y_sh).all()
    P_img19 = np.load(os.path.join(args.out, "e43_pimg19_test.npy")).astype(np.float32)
    assert P_img19.shape == P_metaD.shape, (P_img19.shape, P_metaD.shape)
    P_f = 0.5 * P_img19 + 0.5 * P_metaD
    out["dermacon_image"] = show("image-only (final 37-class model, restricted-19)", P_img19, y_sh)
    out["dermacon_metaD"] = show("meta+D descriptors only", P_metaD, y_sh)
    out["dermacon_fused"] = show("fused image + meta+D w=0.5", P_f, y_sh)

    json.dump(out, open(os.path.join(args.padout, "e44_combined_topk.json"), "w"), indent=2)
    print("\n[e44] wrote e44_combined_topk.json")


if __name__ == "__main__":
    main()
