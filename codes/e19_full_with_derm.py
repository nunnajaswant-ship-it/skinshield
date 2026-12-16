"""E19 - full 38-class combined model + DERM12345 at low weight.

Reference: E17 combined x5 = our sealed Derm1M train (53,800) + DermaCon official train
(3,156 rows) x5 -> current best 38-class model.
Variants: add DERM12345 official-train rows mapped to v2 (7 MILK classes + lentigo +
Kaposi sarcoma) with sample weights w in {0.25, 0.5, 1.0, 2.0}.

Scores (baseline E17 and each variant):
  - in-domain sealed test (38 classes)
  - DermaCon official test: all-mapped accuracy + shared-20 acc/balanced/macro-F1
  - MILK locked test: 38-class head accuracy

    python e19_full_with_derm.py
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
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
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
    te = (split == "test") & keep
    classes38 = sorted(set(y2[tr]))
    c2i = {c: i for i, c in enumerate(classes38)}
    ytr38 = np.array([c2i[c] for c in y2[tr]])
    yte38 = np.array([c2i[c] for c in y2[te]])

    # ---- DermaCon cached
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fdc = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    mask = d["v2"].isin(classes38).values
    d = d[mask].reset_index(drop=True)
    Fdc = Fdc[mask]
    dc_tr = d["split"].astype(str).eq("train").values
    dc_te = d["split"].astype(str).eq("test").values
    ydc = np.array([c2i[c] for c in d["v2"]])
    vc = d["v2"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    p2i_sh = {c: i for i, c in enumerate(shared)}

    # ---- DERM12345 cached (official train rows, v2 labels)
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    assert len(do) == len(Fde)
    trde = do["split"].astype(str).eq("train").values & do["v2"].isin(classes38).values
    Xde = Fde[trde]
    yde = np.array([c2i[c] for c in do.loc[trde, "v2"]])
    print("[e19] rows: our %d | DermaCon train %d | DERM12345 train %d | DERM labels used %s" % (
        int(tr.sum()), int(dc_tr.sum()), len(yde), sorted(set(do.loc[trde, "v2"]))))
    print("   DERM12345 train per class:",
          {c: int((do.loc[trde, "v2"] == c).sum()) for c in sorted(set(do.loc[trde, "v2"]))})

    # ---- MILK
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    y_m38 = np.array([c2i[c] for c in mo["ours"]])

    def dermacon_scores(clf):
        pn = np.array(classes38)[clf.predict(Fdc[dc_te])]
        v2te = d.loc[dc_te, "v2"].reset_index(drop=True)
        all_acc = float((pn == v2te.values).mean())
        msk = v2te.isin(shared).values
        yy = np.array([p2i_sh[c] for c in v2te[msk]])
        pp = np.array([p2i_sh.get(c, -1) for c in pn[msk]])
        return {"all_mapped_acc": round(all_acc, 4),
                "shared20_acc": round(float(accuracy_score(yy, pp)), 4),
                "shared20_balanced": round(float(balanced_accuracy_score(yy, pp)), 4),
                "shared20_macro_f1": round(float(f1_score(yy, pp, average="macro",
                                                          labels=list(range(len(shared))),
                                                          zero_division=0)), 4)}

    out = {}
    p17 = os.path.join(args.out, "e17_results.json")
    if os.path.exists(p17):
        e = json.load(open(p17))
        b = e.get("dermacon_combined x5", {})
        print("\nREFERENCE E17 combined x5 (no DERM12345): in-domain acc %.4f bal %.4f F1 %.4f | "
              "DermaCon all %s shared20 bal %s F1 %s | MILK head acc %s" % (
                  e.get("in_domain_combined x5", {}).get("acc", float("nan")),
                  e.get("in_domain_combined x5", {}).get("balanced", float("nan")),
                  e.get("in_domain_combined x5", {}).get("macro_f1", float("nan")),
                  b.get("all_mapped_acc"), b.get("shared20_balanced"), b.get("shared20_macro_f1"),
                  e.get("milk_head38_acc_combined x5")))
        out["reference_e17"] = e

    # combined base arrays
    Xbase = np.vstack([X[tr], Fdc[dc_tr]])
    ybase = np.concatenate([ytr38, ydc[dc_tr]])
    swbase = np.concatenate([np.ones(int(tr.sum())), np.full(int(dc_tr.sum()), 5.0)])

    print("\nvariants: base combined x5 + DERM12345 train x w")
    print("  %5s | in-domain acc  bal  F1 | DermaCon all  sh20 acc bal F1 | MILK head acc" % "w")
    for w in (0.25, 0.5, 1.0, 2.0):
        Xa = np.vstack([Xbase, Xde])
        ya = np.concatenate([ybase, yde])
        swa = np.concatenate([swbase, np.full(len(yde), float(w))])
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(Xa, ya, sample_weight=swa)
        ind = m38(yte38, clf.predict(X[te]))
        dc = dermacon_scores(clf)
        mh = round(float((clf.predict(Fm) == y_m38).mean()), 4)
        out["w=%.2f" % w] = {"in_domain": ind, "dermacon": dc, "milk_head38_acc": mh}
        print("  %5.2f | %.4f %.4f %.4f | %.4f  %.4f %.4f %.4f | %.4f" % (
            w, ind["acc"], ind["balanced"], ind["macro_f1"],
            dc["all_mapped_acc"], dc["shared20_acc"], dc["shared20_balanced"],
            dc["shared20_macro_f1"], mh))

    json.dump(out, open(os.path.join(args.out, "e19_results.json"), "w"), indent=2)
    print("\n[e19] wrote e19_results.json")


if __name__ == "__main__":
    main()
