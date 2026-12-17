"""E41 - DermaCon-IN structured-clinical fusion (Indian cohort, 19 shared v3 classes).

DermaCon-IN official split; shared-19 classes (n=750 test / 3,093 train rows).
Metadata tokens (from Skin_Metadata-1.csv):
  meta   : Age, Sex, Body_part tokens, Fitzpatrick, Monk skin tone
  meta+D : meta + 47 dermatologist Descriptors (concept upper bound, not collectible at triage)
LR C=1 balanced on the official train rows -> test probabilities.

Image probabilities: final 37-class v3 model (E28-B recipe: ours 53,800 + DermaCon
official-train x5 + DERM12345 7-class train x1; no offsets needed for these classes),
restricted to the 19 shared classes -> softmax -> P_img19.
Fusion: (1-w)*P_img19 + w*P_meta, w sweep 0..1.

    python e41_dermacon_meta_fusion.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score

MAP_ROOT = r"E:\SkinShield\datasets\DermaCon-IN"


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
    od0 = pd.read_csv(args.order)
    vc = dm["v3"].value_counts()
    shared = sorted(vc[vc >= 15].index)
    p2i = {c: i for i, c in enumerate(shared)}
    K = len(shared)
    trm = dm["split"].astype(str).eq("train").values & dm["v3"].isin(shared).values
    tem = dm["split"].astype(str).eq("test").values & dm["v3"].isin(shared).values
    ytr = np.array([p2i[c] for c in dm.loc[trm, "v3"]])
    yte = np.array([p2i[c] for c in dm.loc[tem, "v3"]])
    print("[e41] DermaCon shared-%d: train %d test %d" % (K, int(trm.sum()), int(tem.sum())))

    # ---- metadata tokens
    def row_tokens(r, with_desc=False):
        t = {"age=%s" % clean_val(r.get("Age", "")): 1.0,
             "sex=%s" % clean_val(r.get("Sex", "")): 1.0,
             "fst=%s" % clean_val(r.get("Fitzpatrick", "")): 1.0,
             "mst=%s" % clean_val(r.get("Monk_skin_tone", "")): 1.0}
        bp = str(r.get("Body_part", ""))
        for part in bp.split(","):
            p = clean_val(part)
            if p != "UNK":
                t["site=%s" % p] = 1.0
        if with_desc:
            ds = str(r.get("Descriptors", ""))
            for part in ds.split(","):
                p = clean_val(part)
                if p != "UNK":
                    t["desc=%s" % p] = 1.0
        return t

    recs = dm.to_dict(orient="records")
    dicts_meta = [row_tokens(r, with_desc=False) for r in recs]
    dicts_metaD = [row_tokens(r, with_desc=True) for r in recs]
    P_meta_all = P_metaD_all = None
    for name, dicts in (("meta", dicts_meta), ("meta+D", dicts_metaD)):
        vec = DictVectorizer(sparse=True)
        Xall = vec.fit_transform(dicts)
        clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(Xall[trm], ytr)
        P_all = clf.predict_proba(Xall)
        P = P_all[tem]
        print("[e41] %-8s dim %d  test %s" % (name, Xall.shape[1], mets(P, yte)))
        if name == "meta":
            P_meta_all = P_all
        else:
            P_metaD_all = P_all

    # ---- image side: final 37-class v3 model (E28-B), restricted to shared-19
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

    od = od0.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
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
    print("[e41] fitting final 37-class model (%d rows) ..." % len(yc), flush=True)
    clf37 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf37.fit(Xc, yc, sample_weight=sw)

    # test rows in shared-19
    te_sh = dc_te & od["v3"].isin(shared).values
    v3te_sh = od.loc[te_sh, "v3"].reset_index(drop=True)
    P37 = clf37.predict_proba(Fd[te_sh])
    assert list(clf37.classes_) == list(range(len(classes)))
    cols = [c2i[c] for c in shared]
    S19 = np.log(np.clip(P37[:, cols], 1e-12, 1.0))
    S19 = S19 - S19.max(1, keepdims=True)
    P_img19 = np.exp(S19) / np.exp(S19).sum(1, keepdims=True)
    y_sh = np.array([p2i[c] for c in v3te_sh])
    print("[e41] image-only restricted-19 test:", mets(P_img19, y_sh))

    # align metadata probabilities to the od (te_sh) row order
    name_pos = {str(nm): i for i, nm in enumerate(dm["Image_name"].astype(str))}
    pos_te = np.array([name_pos[str(nm)] for nm in od.loc[te_sh, "Image_name"]])
    P_meta = P_meta_all[pos_te]
    P_metaD = P_metaD_all[pos_te]
    assert (dm.loc[pos_te, "v3"].map(p2i).values == y_sh).all(), "row order mismatch"
    # 37-class protocol reference (argmax over 37 then map, same as E28)
    pnames = np.array(classes)[P37.argmax(1)]
    acc37 = float((pnames == v3te_sh.values).mean())
    print("[e41] image-only 37-class-head accuracy on shared-19 rows (E28 protocol): %.4f" % acc37)

    # ---- fusion sweep
    print("\n[e41] fusion (1-w)*P_img19 + w*P_meta:")
    res = {}
    for tag, Pm in (("meta", P_meta), ("meta+D", P_metaD)):
        rows = []
        for w in (0.0, 0.1, 0.2, 0.3, 0.4, 0.5, 0.6, 0.75, 1.0):
            m = mets((1 - w) * P_img19 + w * Pm, y_sh)
            rows.append({"w": w, **m})
            print("  %-7s w=%.2f acc %.4f bal %.4f F1 %.4f" % (tag, w, m["acc"], m["bal"], m["f1"]))
        res[tag] = rows
        best = max(rows, key=lambda r: r["f1"])
        Pbest = (1 - best["w"]) * P_img19 + best["w"] * Pm
        pb = Pbest.argmax(1)
        print("  best %s w=%.2f -> %s per-class recall: %s" % (
            tag, best["w"], best, {c: round(float((pb[y_sh == i] == i).mean()), 3) for c, i in p2i.items()}))
        res[tag + "_best_per_class"] = {c: round(float((pb[y_sh == i] == i).mean()), 3) for c, i in p2i.items()}

    out = {"shared": shared, "n_test": int(len(yte)), "image_only": mets(P_img19, y_sh),
           "image_only_37head_acc": round(acc37, 4),
           "meta_only": mets(P_meta_all[tem], yte),
           "metaD_only": mets(P_metaD_all[tem], yte), "fusion": res}
    json.dump(out, open(os.path.join(args.out, "e41_dermacon_meta_fusion.json"), "w"), indent=2)
    print("\n[e41] wrote e41_dermacon_meta_fusion.json")


if __name__ == "__main__":
    main()
