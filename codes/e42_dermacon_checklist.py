"""E42 - DermaCon checklist design: how many descriptors does a deployable form need?

DermaCon-IN shared-19 official split (train 3,093 / test 750). Fixed metadata tokens
(age, sex, body-site tokens, FST, Monk) + top-k dermatologist descriptors selected on
train by (a) frequency or (b) mutual information with the class.
k in {0, 5, 10, 15, 25, 47}. LR C=1 balanced on train; test acc / balanced / macro-F1;
fusion with the final image model (E28-B restricted-19 softmax, refit) at w=0.5.

    python e42_dermacon_checklist.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score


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

    raw = pd.read_csv(args.meta, low_memory=False)
    keepc = [c for c in ("Image_name", "Body_part", "Descriptors") if c in raw.columns]
    raw = raw[keepc].drop_duplicates("Image_name")
    mp = pd.read_csv(args.mapping, low_memory=False)
    dm = mp.merge(raw, on="Image_name", how="left").reset_index(drop=True)
    dm["v3"] = dm["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    vc = dm["v3"].value_counts()
    shared = sorted(vc[vc >= 15].index)
    p2i = {c: i for i, c in enumerate(shared)}
    trm = dm["split"].astype(str).eq("train").values & dm["v3"].isin(shared).values
    tem = dm["split"].astype(str).eq("test").values & dm["v3"].isin(shared).values
    ytr = np.array([p2i[c] for c in dm.loc[trm, "v3"]])
    yte = np.array([p2i[c] for c in dm.loc[tem, "v3"]])

    # descriptor tokens
    def desc_list(r):
        ds = str(r.get("Descriptors", ""))
        out = []
        for part in ds.split(","):
            p = clean_val(part)
            if p != "UNK":
                out.append(p)
        return out

    recs = dm.to_dict(orient="records")
    descs = [desc_list(r) for r in recs]
    dv = DictVectorizer(sparse=True)
    D_all = dv.fit_transform([{"d=%s" % d: 1.0 for d in ds} for ds in descs])
    dnames = dv.get_feature_names_out()
    D_bin = (D_all[trm] > 0).astype(np.int8).toarray()
    freq = D_bin.sum(0)
    mi = mutual_info_classif(D_bin, ytr, discrete_features=True, random_state=0)
    # strip the "d=" prefix for readable lists
    clean_names = np.array([n[2:] for n in dnames])
    print("[e42] descriptors: %d; top-12 by frequency: %s" % (
        len(clean_names), ", ".join(clean_names[np.argsort(-freq)[:12]])))
    print("[e42] top-12 by MI: %s" % (", ".join(clean_names[np.argsort(-mi)[:12]])))

    def base_tokens(r):
        t = {"age=%s" % clean_val(r.get("Age", "")): 1.0,
             "sex=%s" % clean_val(r.get("Sex", "")): 1.0,
             "fst=%s" % clean_val(r.get("Fitzpatrick", "")): 1.0,
             "mst=%s" % clean_val(r.get("Monk_skin_tone", "")): 1.0}
        for part in str(r.get("Body_part", "")).split(","):
            p = clean_val(part)
            if p != "UNK":
                t["site=%s" % p] = 1.0
        return t

    base_all = [base_tokens(r) for r in recs]

    # ---- image probabilities (final 37-class v3 model, E28-B recipe) restricted to shared-19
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

    od = pd.read_csv(args.order).merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"),
                                       on="Image_name", how="left")
    od["v3"] = od["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    msk = od["v3"].isin(classes).values
    od = od[msk].reset_index(drop=True)
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))[msk]
    dc_tr = od["split"].astype(str).eq("train").values
    dc_te = od["split"].astype(str).eq("test").values
    ydc_tr = np.array([c2i[c] for c in od.loc[dc_tr, "v3"]])
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train").values & do["v2"].isin(classes).values
    Xde = Fde[mde]
    yde = np.array([c2i[c] for c in do.loc[mde, "v2"]])
    Xc = np.vstack([X[tr], Fd[dc_tr], Xde])
    yc = np.concatenate([ytr37, ydc_tr, yde])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0), np.ones(len(yde))])
    print("[e42] fitting final 37-class model (%d rows) ..." % len(yc), flush=True)
    clf37 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced").fit(Xc, yc, sample_weight=sw)

    te_sh = dc_te & od["v3"].isin(shared).values
    v3te_sh = od.loc[te_sh, "v3"].reset_index(drop=True)
    P37 = clf37.predict_proba(Fd[te_sh])
    cols = [c2i[c] for c in shared]
    S19 = np.log(np.clip(P37[:, cols], 1e-12, 1.0))
    S19 = S19 - S19.max(1, keepdims=True)
    P_img19 = np.exp(S19) / np.exp(S19).sum(1, keepdims=True)
    y_sh = np.array([p2i[c] for c in v3te_sh])
    print("[e42] image-only restricted-19:", mets(P_img19, y_sh))
    name_pos = {str(nm): i for i, nm in enumerate(dm["Image_name"].astype(str))}
    pos_te = np.array([name_pos[str(nm)] for nm in od.loc[te_sh, "Image_name"]])
    assert (dm.loc[pos_te, "v3"].map(p2i).values == y_sh).all()

    # ---- sweep k for frequency and MI selection
    print("\n[e42] top-k descriptors + meta: (test) metadata-only | fusion w=0.5 with image")
    out = {}
    for method, order_idx in (("freq", np.argsort(-freq)), ("mi", np.argsort(-mi))):
        for k in (0, 5, 10, 15, 25, 47):
            sel = set(clean_names[order_idx[:k]]) if k > 0 else set()
            dicts = []
            for i, r in enumerate(recs):
                t = dict(base_all[i])
                if sel:
                    for d in descs[i]:
                        if d in sel:
                            t["desc=%s" % d] = 1.0
                dicts.append(t)
            Xv = DictVectorizer(sparse=True).fit_transform(dicts)
            clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Xv[trm], ytr)
            Pa = clf.predict_proba(Xv)
            mm = mets(Pa[tem], yte)
            fused = mets(0.5 * P_img19 + 0.5 * Pa[pos_te], y_sh)
            out["%s_k%d" % (method, k)] = {"meta": mm, "fused": fused}
            print("  %-4s k=%2d | meta acc %.4f bal %.4f F1 %.4f | fused acc %.4f bal %.4f F1 %.4f" % (
                method, k, mm["acc"], mm["bal"], mm["f1"], fused["acc"], fused["bal"], fused["f1"]))
        print("  %s top-10 descriptors: %s" % (method, ", ".join(clean_names[order_idx[:10]])))

    json.dump(out, open(os.path.join(args.out, "e42_dermacon_checklist.json"), "w"), indent=2)
    print("\n[e42] wrote e42_dermacon_checklist.json")


if __name__ == "__main__":
    main()
