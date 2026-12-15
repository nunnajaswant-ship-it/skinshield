"""E16 - two cached-feature tests on DermaCon-IN.

(A) taxonomy: merge tinea + tinea corporis -> 19 classes, repeat the E15
    DermaCon-trained subject-grouped 5-fold OOF with the merged label.
(B) combined training: our sealed Derm1M train rows (shared classes) + DermaCon
    official train rows, DermaCon rows weighted x1/x3/x5/x10, scored on the
    DermaCon official test rows. References: Derm1M-only and DermaCon-only.

    python e16_dermacon_combined.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedGroupKFold


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def mets(y, pred, K):
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
            "balanced": round(float(balanced_accuracy_score(y, pred)), 4),
            "macro_f1": round(float(f1_score(y, pred, average="macro",
                                             labels=list(range(K)), zero_division=0)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DermaCon-IN")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--min-n", type=int, default=15)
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
    classes38 = sorted(set(y2[tr]))

    # ---- DermaCon features + metadata
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    F = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    if "Subject_ID" not in mp.columns:
        import glob
        hits = (glob.glob(os.path.join(args.root, "METADATA", "Skin_Metadata*.csv")) or
                glob.glob(os.path.join(args.root, "Skin_Metadata*.csv")))
        raw = pd.read_csv(hits[0], usecols=["Image_name", "Subject_ID"], low_memory=False)
        mp = mp.merge(raw.drop_duplicates("Image_name"), on="Image_name", how="left")
    d = od.merge(mp[["Image_name", "Subject_ID", "split"]].drop_duplicates("Image_name"),
                 on="Image_name", how="left")
    assert len(d) == len(F)
    vc = d["v2"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    keep_d = d["v2"].isin(shared).values
    d = d[keep_d].reset_index(drop=True)
    F = F[keep_d]
    K = len(shared)
    p2i = {c: i for i, c in enumerate(shared)}
    y_d = np.array([p2i[c] for c in d["v2"]])
    groups = d["Subject_ID"].astype(str).values
    print("[e16] DermaCon rows %d  classes %d  subjects %d" % (len(d), K, len(set(groups))))

    out = {}

    # ================= (A) tinea merge =================
    print("\n" + "=" * 78)
    print("(A) TAXONOMY: merge tinea + tinea corporis")
    print("=" * 78)

    def merged(c):
        return "tinea" if c in ("tinea", "tinea corporis") else c

    shared19 = sorted(set(merged(c) for c in shared))
    p19 = {c: i for i, c in enumerate(shared19)}
    y19 = np.array([p19[merged(c)] for c in d["v2"]])
    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    oof = np.full(len(y19), -1, dtype=int)
    for a, b in skf.split(F, y19, groups):
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(F[a], y19[a])
        oof[b] = clf.predict(F[b])
    out["tinea_merge_19"] = mets(y19, oof, len(shared19))
    print("  19-class merged OOF (n=%d): acc %.4f  balanced %.4f  macro-F1 %.4f" % (
        len(y19), out["tinea_merge_19"]["acc"], out["tinea_merge_19"]["balanced"],
        out["tinea_merge_19"]["macro_f1"]))
    p15 = os.path.join(args.out, "e15_results.json")
    if os.path.exists(p15):
        g = json.load(open(p15))["group_cv"]
        print("  20-class baseline OOF (E15): acc %.4f  balanced %.4f  macro-F1 %.4f" % (
            g["acc"], g["balanced"], g["macro_f1"]))
    cm = confusion_matrix(y19, oof, labels=list(range(len(shared19))))
    print("  per-class recall (merged, OOF):")
    for c, i in p19.items():
        msk = y19 == i
        print("    %-30s %5d %7.3f" % (c, int(msk.sum()), float((oof[msk] == i).mean())))
    # save merged results detail
    out["tinea_merge_per_class"] = {c: {"n": int((y19 == i).sum()),
                                        "recall": round(float((oof[y19 == i] == i).mean()), 4)}
                                    for c, i in p19.items()}

    # ================= (B) combined training =================
    print("\n" + "=" * 78)
    print("(B) COMBINED TRAINING: Derm1M train + DermaCon official train -> DermaCon official test")
    print("=" * 78)
    trm = d["split"].astype(str).eq("train").values
    tem = d["split"].astype(str).eq("test").values
    our_tr = tr & np.isin(y2, shared)
    Xo = X[our_tr]
    yo = np.array([p2i[c] for c in y2[our_tr]])
    print("  our train rows %d | DermaCon train %d | DermaCon test %d" % (
        len(yo), int(trm.sum()), int(tem.sum())))
    out["sizes"] = {"our_train": int(len(yo)), "dermacon_train": int(trm.sum()),
                    "dermacon_test": int(tem.sum())}

    def fit_eval(tag, Xtr, ytr, sw=None):
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(Xtr, ytr, sample_weight=sw)
        pr = clf.predict(F[tem])
        mm = mets(y_d[tem], pr, K)
        print("  %-34s acc %.4f  balanced %.4f  macro-F1 %.4f" % (
            tag, mm["acc"], mm["balanced"], mm["macro_f1"]))
        return mm, pr

    out["derm1m_only"], _ = fit_eval("Derm1M-only (reference)", Xo, yo)
    out["dermacon_only"], _ = fit_eval("DermaCon-only (reference)", F[trm], y_d[trm])
    best = None
    for w in (1.0, 3.0, 5.0, 10.0):
        Xc = np.vstack([Xo, F[trm]])
        yc = np.concatenate([yo, y_d[trm]])
        sw = np.concatenate([np.ones(len(yo)), np.full(int(trm.sum()), float(w))])
        mm, pr = fit_eval("comb w=%.0f (%d rows)" % (w, len(yc)), Xc, yc, sw)
        out["comb_w%d" % int(w)] = mm
        if best is None or mm["balanced"] > best[0]["balanced"]:
            best = (mm, w, pr)
    mm, w, pr = best
    print("\n  best combined w=%.0f - per-class recall on official test:" % w)
    for c, i in p2i.items():
        msk = y_d[tem] == i
        if msk.sum():
            print("    %-30s %4d %7.3f" % (c, int(msk.sum()), float((pr[msk] == i).mean())))
    out["best_combined_w"] = w

    json.dump(out, open(os.path.join(args.out, "e16_results.json"), "w"), indent=2)
    print("\n[e16] wrote e16_results.json")


if __name__ == "__main__":
    main()
