"""E17 - full 38-class combined model: Derm1M sealed train + DermaCon official train (x5).

Scores three things for the baseline Derm1M-only probe and the combined probe:
  1. in-domain sealed test (38 classes) - sanity
  2. DermaCon-IN official test rows: shared-20 metrics + all-mapped accuracy
  3. MILK locked test: deployed 38-class head accuracy + restricted 7-class probe
     (baseline vs combined with DermaCon train rows weighted x5)

    python e17_full_combined.py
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


def m38(y, pred):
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
    ap.add_argument("--w", type=float, default=5.0)
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    # ---- our rows
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    lab = [LV2.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes38 = sorted(set(y2[tr]))
    c2i = {c: i for i, c in enumerate(classes38)}
    ytr38 = np.array([c2i[c] for c in y2[tr]])
    yte38 = np.array([c2i[c] for c in y2[te]])
    print("[e17] our train %d  test %d  classes %d" % (int(tr.sum()), int(te.sum()), len(classes38)))

    # ---- DermaCon cached features + labels + official split
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    mask = d["v2"].isin(classes38).values
    d = d[mask].reset_index(drop=True)
    Fd = Fd[mask]
    dc_tr = d["split"].astype(str).eq("train").values
    dc_te = d["split"].astype(str).eq("test").values
    ydc = np.array([c2i[c] for c in d["v2"]])
    Xdc, ydc_tr = Fd[dc_tr], ydc[dc_tr]
    vc = d["v2"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    p2i_sh = {c: i for i, c in enumerate(shared)}
    print("[e17] DermaCon train %d  test %d  shared classes %d" % (
        int(dc_tr.sum()), int(dc_te.sum()), len(shared)))

    # ---- MILK cached features
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    y_m38 = np.array([c2i[c] for c in mo["ours"]])
    print("[e17] MILK rows %d  classes %d" % (len(Fm), len(present)))

    # ---- probes
    print("\n[e17] fitting baseline 38-class probe ...")
    base38 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    base38.fit(X[tr], ytr38)

    print("[e17] fitting combined 38-class probe (DermaCon train x%.0f) ..." % args.w)
    Xc = np.vstack([X[tr], Xdc])
    yc = np.concatenate([ytr38, ydc_tr])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(len(ydc_tr), float(args.w))])
    comb38 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    comb38.fit(Xc, yc, sample_weight=sw)

    out = {"w": args.w}

    def dermacon_scores(clf):
        pn = np.array(classes38)[clf.predict(Fd[dc_te])]
        v2te = d.loc[dc_te, "v2"].reset_index(drop=True)
        all_acc = float((pn == v2te.values).mean())
        msk = v2te.isin(shared).values
        yy = np.array([p2i_sh[c] for c in v2te[msk]])
        pp = np.array([p2i_sh.get(c, -1) for c in pn[msk]])
        return {"all_mapped_acc": round(all_acc, 4),
                "all_mapped_n": int(dc_te.sum()),
                "shared20_acc": round(float(accuracy_score(yy, pp)), 4),
                "shared20_balanced": round(float(balanced_accuracy_score(yy, pp)), 4),
                "shared20_macro_f1": round(float(f1_score(yy, pp, average="macro",
                                                          labels=list(range(len(shared))),
                                                          zero_division=0)), 4),
                "shared20_n": int(msk.sum())}

    # ---- 1. in-domain sanity
    print("\n(1) IN-DOMAIN sealed test (38 classes, n=%d):" % len(yte38))
    for tag, clf in (("Derm1M-only", base38), ("combined x%.0f" % args.w, comb38)):
        mm = m38(yte38, clf.predict(X[te]))
        out["in_domain_" + tag] = mm
        print("  %-16s acc %.4f balanced %.4f macro-F1 %.4f" % (
            tag, mm["acc"], mm["balanced"], mm["macro_f1"]))

    # ---- 2. DermaCon official test
    print("\n(2) DERMACON official test:")
    for tag, clf in (("Derm1M-only", base38), ("combined x%.0f" % args.w, comb38)):
        mm = dermacon_scores(clf)
        out["dermacon_" + tag] = mm
        print("  %-16s all-mapped acc %.4f (n=%d) | shared-20 acc %.4f balanced %.4f macro-F1 %.4f (n=%d)" % (
            tag, mm["all_mapped_acc"], mm["all_mapped_n"], mm["shared20_acc"],
            mm["shared20_balanced"], mm["shared20_macro_f1"], mm["shared20_n"]))

    # ---- 3. MILK locked test
    print("\n(3) MILK locked test (7 classes, n=%d):" % len(Fm))
    for tag, clf in (("Derm1M-only", base38), ("combined x%.0f" % args.w, comb38)):
        pn = clf.predict(Fm)
        print("  %-16s 38-class head accuracy %.4f" % (tag, float((pn == y_m38).mean())))
        out["milk_head38_acc_" + tag] = round(float((pn == y_m38).mean()), 4)

    # restricted 7-class probes
    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])
    dc7 = dc_tr & d["v2"].isin(present).values
    Xd7 = Fd[dc7]
    yd7 = np.array([pmap[c] for c in d.loc[dc7, "v2"]])
    print("  restricted 7-class rows: ours %d + DermaCon %d (%s)" % (
        int(tr7.sum()), int(dc7.sum()),
        ", ".join("%s:%d" % (c, int((d.loc[dc7, "v2"] == c).sum())) for c in present)))

    def m7(y, pred):
        return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
                "balanced": round(float(balanced_accuracy_score(y, pred)), 4),
                "macro_f1": round(float(f1_score(y, pred, average="macro", zero_division=0)), 4)}

    b7 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    b7.fit(Xo7, yo7)
    mm = m7(y_m, b7.predict(Fm))
    out["milk7_baseline"] = mm
    print("  %-28s acc %.4f balanced %.4f macro-F1 %.4f" % ("7-class probe Derm1M-only", mm["acc"], mm["balanced"], mm["macro_f1"]))

    if len(yd7):
        c7 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        X7 = np.vstack([Xo7, Xd7])
        y7 = np.concatenate([yo7, yd7])
        sw7 = np.concatenate([np.ones(len(yo7)), np.full(len(yd7), float(args.w))])
        c7.fit(X7, y7, sample_weight=sw7)
        mm = m7(y_m, c7.predict(Fm))
        out["milk7_combined"] = mm
        print("  %-28s acc %.4f balanced %.4f macro-F1 %.4f" % ("7-class probe combined x%.0f" % args.w, mm["acc"], mm["balanced"], mm["macro_f1"]))
        pred = c7.predict(Fm)
        print("     per-class recall:", {c: round(float((pred[y_m == i] == i).mean()), 3)
                                          for c, i in pmap.items()})

    json.dump(out, open(os.path.join(args.out, "e17_results.json"), "w"), indent=2)
    print("\n[e17] wrote e17_results.json")


if __name__ == "__main__":
    main()
