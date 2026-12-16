"""E23 - apply taxonomy v3 (tinea corporis -> tinea) and score it against v2.

Trains the default combined-x5 probe with labels_v3:
  - in-domain (Derm1M sealed test): v3 37-class; and active core 34 (quarantine excluded)
  - DermaCon-IN official test: all-mapped accuracy + shared-19 classes (tinea merged)
    acc/balanced/macro-F1 + per-class P/R/F1
  - MILK10k locked test: 37-class head accuracy (label set unchanged)

Reference v2 (E17/E21): in-domain 0.4308 / 0.4908 / 0.4382; DermaCon all 0.5815;
shared-20 0.5893 / 0.4553 / 0.4527; MILK head 0.5853.

    python e23_v3_apply.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def mets(y, pred):
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
            "balanced": round(float(balanced_accuracy_score(y, pred)), 4),
            "macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--min-n", type=int, default=15)
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    # ---- our rows with v3 labels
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
    print("[e23] v3 classes in train: %d (expected 37)" % len(classes))
    ytr = np.array([c2i[c] for c in y3[tr]])
    yte = np.array([c2i[c] for c in y3[te]])
    core = [c for c in classes if LV3.status_of(c) != "QUARANTINE"]
    core_mask = np.array([c in set(core) for c in y3[te]])
    print("[e23] active core classes: %d" % len(core))

    # ---- DermaCon (v2 -> v3 merge)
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
    print("[e23] DermaCon v3 mapped rows %d; shared classes (n>=%d): %d" % (len(d), args.min_n, len(shared)))
    print("   " + ", ".join("%s:%d" % (c, vc[c]) for c in shared))

    # ---- fit combined x5 (37 classes)
    Xc = np.vstack([X[tr], Fd[dc_tr]])
    yc = np.concatenate([ytr, np.array([c2i[c] for c in d.loc[dc_tr, "v3"]])])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0)])
    print("[e23] fitting 37-class combined x5 (ours %d + DermaCon %d) ..." % (int(tr.sum()), int(dc_tr.sum())))
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(Xc, yc, sample_weight=sw)

    out = {}

    # in-domain all + core
    pte = clf.predict(X[te])
    out["in_domain_all37"] = mets(yte, pte)
    out["in_domain_core34"] = mets(yte[core_mask], pte[core_mask])
    print("\n(1) IN-DOMAIN sealed test (v3, n=%d): all37 acc %.4f bal %.4f f1 %.4f | core34 acc %.4f bal %.4f f1 %.4f" % (
        len(yte), out["in_domain_all37"]["acc"], out["in_domain_all37"]["balanced"],
        out["in_domain_all37"]["macro_f1"], out["in_domain_core34"]["acc"],
        out["in_domain_core34"]["balanced"], out["in_domain_core34"]["macro_f1"]))

    # DermaCon official test
    pnames = np.array(classes)[clf.predict(Fd[dc_te])]
    v3te = d.loc[dc_te, "v3"].reset_index(drop=True)
    acc_all = float((pnames == v3te.values).mean())
    msk = v3te.isin(shared).values
    yy = np.array([p2i[c] for c in v3te[msk]])
    pp = np.array([p2i.get(c, -1) for c in pnames[msk]])
    out["dermacon_all_mapped_acc"] = round(acc_all, 4)
    out["dermacon_shared"] = {"n": int(msk.sum()), "acc": round(float(accuracy_score(yy, pp)), 4),
                              "balanced": round(float(balanced_accuracy_score(yy, pp)), 4),
                              "macro_f1": round(float(f1_score(yy, pp, average="macro",
                                                               labels=list(range(len(shared))),
                                                               zero_division=0)), 4)}
    print("\n(2) DERMACON official test (v3): all-mapped acc %.4f (n=%d) | shared-%d acc %.4f bal %.4f f1 %.4f (n=%d)" % (
        acc_all, int(dc_te.sum()), len(shared), out["dermacon_shared"]["acc"],
        out["dermacon_shared"]["balanced"], out["dermacon_shared"]["macro_f1"], out["dermacon_shared"]["n"]))

    # per-class on shared v3
    print("   per-class shared-%d:" % len(shared))
    rows = []
    for c, i in p2i.items():
        tm = yy == i
        tp = int(((yy == i) & (pp == i)).sum())
        rec = tp / int(tm.sum()) if tm.sum() else 0.0
        prec = tp / int((pp == i).sum()) if (pp == i).sum() else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        rows.append({"class": c, "n": int(tm.sum()), "recall": round(rec, 4),
                     "precision": round(prec, 4), "f1": round(f1, 4)})
    pc = pd.DataFrame(rows).sort_values("f1")
    print(pc.to_string(index=False))
    pc.to_csv(os.path.join(args.out, "v3_dermacon_per_class.csv"), index=False)

    # MILK head accuracy (unchanged classes)
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    y_m = np.array([c2i[c] for c in mo["ours"]])
    out["milk_head37_acc"] = round(float((clf.predict(Fm) == y_m).mean()), 4)
    print("\n(3) MILK locked test: 37-class head accuracy %.4f" % out["milk_head37_acc"])
    print("   reference v2 (E17): in-domain .4308/.4908/.4382 | DermaCon all .5815 shared-20 .5893/.4553/.4527 | MILK head .5853")

    json.dump(out, open(os.path.join(args.out, "e23_results.json"), "w"), indent=2)
    print("\n[e23] wrote e23_results.json, v3_dermacon_per_class.csv")


if __name__ == "__main__":
    main()
