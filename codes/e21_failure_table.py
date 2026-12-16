"""E21 - per-class precision / recall / F1 of the current default model.

Outputs the per-class table we use to decide which diseases need work:
  (1) DermaCon-IN official test, shared 20 classes (n=750):
      - default 38-class combined-x5 head
      - shared-20 restricted combined-x5 probe
      - top wrong predictions per class
  (2) MILK10k locked test, 7 classes (n=4,635):
      - 7-class combined-x5 probe (same recipe as E17)

Cached features only. Writes E:\\SkinShield\\dermacon\\failure_dermacon.csv,
failure_milk.csv and e21_failure.json.

    python e21_failure_table.py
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


def per_class(y_true, y_pred, names, K):
    """y_true: int array; y_pred: int array (may contain -1 = prediction outside set)."""
    rows = []
    for i, c in enumerate(names):
        m = y_true == i
        n = int(m.sum())
        tp = int(((y_true == i) & (y_pred == i)).sum())
        fp = int(((y_true != i) & (y_pred == i)).sum())
        fn = n - tp
        rec = tp / n if n else 0.0
        prec = tp / (tp + fp) if (tp + fp) else 0.0
        f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
        rows.append({"class": c, "n": n, "tp": tp, "fp": fp, "fn": fn,
                     "recall": round(rec, 4), "precision": round(prec, 4), "f1": round(f1, 4)})
    return pd.DataFrame(rows)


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

    # ---- DermaCon cached
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    m = d["v2"].isin(classes38).values
    d = d[m].reset_index(drop=True)
    Fd = Fd[m]
    dc_tr = d["split"].astype(str).eq("train").values
    dc_te = d["split"].astype(str).eq("test").values
    ydc = np.array([c2i[c] for c in d["v2"]])
    vc = d["v2"].value_counts()
    shared = sorted(vc[vc >= args.min_n].index)
    p2i = {c: i for i, c in enumerate(shared)}
    K20 = len(shared)

    v2te = d.loc[dc_te, "v2"].reset_index(drop=True)
    Fte = Fd[dc_te]
    shared_mask = v2te.isin(shared).values
    y20 = np.array([p2i[c] for c in v2te[shared_mask]])
    print("[e21] DermaCon official test: all mapped %d | shared-20 %d" % (int(dc_te.sum()), int(shared_mask.sum())))

    # ---- default 38-class combined x5
    Xtr38 = X[tr]
    ytr38 = np.array([c2i[c] for c in y2[tr]])
    Xc = np.vstack([Xtr38, Fd[dc_tr]])
    yc = np.concatenate([ytr38, ydc[dc_tr]])
    sw = np.concatenate([np.ones(len(ytr38)), np.full(int(dc_tr.sum()), 5.0)])
    print("[e21] fitting default 38-class combined x5 ...")
    comb38 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    comb38.fit(Xc, yc, sample_weight=sw)

    pred_names38 = np.array(classes38)[comb38.predict(Fte)]
    acc_all = float((pred_names38 == v2te.values).mean())
    pred38_20 = np.array([p2i.get(c, -1) for c in pred_names38[shared_mask]])
    t38 = per_class(y20, pred38_20, shared, K20)
    print("  all-mapped accuracy %.4f | shared-20 acc %.4f balanced %.4f f1 %.4f" % (
        acc_all, accuracy_score(y20, pred38_20), balanced_accuracy_score(y20, pred38_20),
        f1_score(y20, pred38_20, average="macro", labels=list(range(K20)), zero_division=0)))

    # top wrong predictions per class (38-class head, shared-20 rows)
    print("\n  top wrong predictions, 38-class head (DermaCon official test shared-20):")
    conf = {}
    for ci, c in enumerate(shared):
        msk = (y20 == ci) & (pred38_20 != ci)
        if msk.sum():
            vals, cnt = np.unique(pred_names38[shared_mask][msk], return_counts=True)
            top = sorted(zip(vals.tolist(), cnt.tolist()), key=lambda x: -x[1])[:3]
            conf[c] = "; ".join("%s:%d" % (a, b) for a, b in top)
            print("    %-30s %s" % (c, conf[c]))
        else:
            conf[c] = ""

    # ---- shared-20 restricted combined x5 probe (E16 recipe)
    tr20 = tr & np.isin(y2, shared)
    Xo20 = X[tr20]
    yo20 = np.array([p2i[c] for c in y2[tr20]])
    d20 = dc_tr & d["v2"].isin(shared).values
    ydc20 = np.array([p2i.get(c, -1) for c in d["v2"]])  # 20-class indices (not the 38-class ydc)
    print("\n[e21] fitting shared-20 restricted combined x5 probe (ours %d + DermaCon %d) ..." % (
        int(tr20.sum()), int(d20.sum())))
    Xc20 = np.vstack([Xo20, Fd[d20]])
    yc20 = np.concatenate([yo20, ydc20[d20]])
    sw20 = np.concatenate([np.ones(len(yo20)), np.full(int(d20.sum()), 5.0)])
    comb20 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    comb20.fit(Xc20, yc20, sample_weight=sw20)
    pred20 = comb20.predict(Fte[shared_mask])
    t20 = per_class(y20, pred20, shared, K20)
    print("  shared-20 acc %.4f balanced %.4f f1 %.4f" % (
        accuracy_score(y20, pred20), balanced_accuracy_score(y20, pred20),
        f1_score(y20, pred20, average="macro", labels=list(range(K20)), zero_division=0)))

    # ---- merge tables
    tab = t38[["class", "n", "recall", "precision", "f1"]].rename(
        columns={"recall": "rec38", "precision": "prec38", "f1": "f1_38"}).merge(
        t20[["class", "recall", "precision", "f1"]].rename(
            columns={"recall": "rec20", "precision": "prec20", "f1": "f1_20"}), on="class")
    tab["top_wrong_38head"] = tab["class"].map(conf)
    tab = tab.sort_values("f1_20")
    tab.to_csv(os.path.join(args.out, "failure_dermacon.csv"), index=False)
    print("\nDERMACON-IN official test per-class (sorted by 20-class probe F1):")
    print(tab[["class", "n", "rec38", "prec38", "f1_38", "rec20", "prec20", "f1_20"]].to_string(index=False))

    # ---- MILK 7-class combined x5 probe
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])
    d7 = dc_tr & d["v2"].isin(present).values
    ydc7 = np.array([pmap.get(c, -1) for c in d["v2"]])  # 7-class indices (not the 38-class ydc)
    print("\n[e21] fitting 7-class combined x5 probe (ours %d + DermaCon %d) ..." % (
        int(tr7.sum()), int(d7.sum())))
    Xc7 = np.vstack([Xo7, Fd[d7]])
    yc7 = np.concatenate([yo7, ydc7[d7]])
    sw7 = np.concatenate([np.ones(len(yo7)), np.full(int(d7.sum()), 5.0)])
    comb7 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    comb7.fit(Xc7, yc7, sample_weight=sw7)
    pm = comb7.predict(Fm)
    print("  MILK 7-class: acc %.4f balanced %.4f f1 %.4f" % (
        accuracy_score(y_m, pm), balanced_accuracy_score(y_m, pm),
        f1_score(y_m, pm, average="macro", zero_division=0)))
    tm = per_class(y_m, pm, present, 7).sort_values("f1")
    tm.to_csv(os.path.join(args.out, "failure_milk.csv"), index=False)
    print("\nMILK 7-class per-class (sorted by F1):")
    print(tm[["class", "n", "recall", "precision", "f1"]].to_string(index=False))

    json.dump({"dermacon_all_mapped_acc": round(acc_all, 4),
               "dermacon_table": tab.to_dict(orient="records"),
               "milk_table": tm.to_dict(orient="records")},
              open(os.path.join(args.out, "e21_failure.json"), "w"), indent=2)
    print("\n[e21] wrote failure_dermacon.csv, failure_milk.csv, e21_failure.json")


if __name__ == "__main__":
    main()
