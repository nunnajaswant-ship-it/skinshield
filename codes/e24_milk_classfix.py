"""E24 - targeted class fixes on the MILK 7-class probe (cached features).

Base = E21/E17 recipe: our 7-class rows (11,369) + DermaCon-IN 7-class rows (35) x5,
balanced logistic (C=3), scored on MILK clinical close-ups (n=4,635).

Variants (one change at a time, then combinations):
  - dermatofibroma sample weight x 0.5 / 0.25 / 0.1   (DF precision 0.090, the sink)
  - melanoma sample weight x 2 / 3                    (clinically lift recall 0.342)
  - + DERM12345 train rows x1 (9,612 rows)            (E18 recipe, per-class view)
  - DERM x1 + DF x0.25 / x0.1

    python e24_milk_classfix.py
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


def cls_stats(y, pred, i):
    tp = int(((y == i) & (pred == i)).sum())
    fp = int(((y != i) & (pred == i)).sum())
    fn = int(((y == i) & (pred != i)).sum())
    rec = tp / (tp + fn) if (tp + fn) else 0.0
    prec = tp / (tp + fp) if (tp + fp) else 0.0
    f1 = 2 * prec * rec / (prec + rec) if (prec + rec) else 0.0
    return {"rec": round(rec, 3), "prec": round(prec, 3), "f1": round(f1, 3),
            "tp": tp, "fp": fp, "pred_n": tp + fp}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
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

    # ---- MILK
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    print("[e24] MILK rows %d  classes %s" % (len(Fm), present))
    df_i = pmap["dermatofibroma"]
    mel_i = pmap["melanoma"]

    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])
    print("[e24] our 7-class rows %d" % len(yo7))

    # ---- DermaCon 7-class train rows
    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    dd = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    d7 = (dd["split"].astype(str) == "train") & dd["v2"].isin(present)
    Xd7 = Fd[d7.values]
    yd7 = np.array([pmap[c] for c in dd.loc[d7.values, "v2"]])
    print("[e24] DermaCon 7-class train rows %d" % len(yd7))

    # ---- DERM12345 7-class train rows (optional)
    Xde = yde = None
    op = os.path.join(args.derm, "derm12345_order.csv")
    cp = os.path.join(args.derm, "derm12345_cls12.npy")
    if os.path.exists(op) and os.path.exists(cp):
        do = pd.read_csv(op)
        Fde = l2(np.load(cp).astype(np.float32))
        mde = (do["split"].astype(str) == "train") & do["v2"].isin(present)
        Xde = Fde[mde.values]
        yde = np.array([pmap[c] for c in do.loc[mde.values, "v2"]])
        print("[e24] DERM12345 7-class train rows %d" % len(yde))
    else:
        print("[e24] DERM12345 cache not found - DERM variants skipped")

    def run(tag, df_mult=1.0, mel_mult=1.0, use_derm=False):
        X = np.vstack([Xo7, Xd7])
        y = np.concatenate([yo7, yd7])
        sw = np.concatenate([np.ones(len(yo7)), np.full(len(yd7), 5.0)])
        if use_derm and Xde is not None:
            X = np.vstack([X, Xde])
            y = np.concatenate([y, yde])
            sw = np.concatenate([sw, np.ones(len(yde))])
        if df_mult != 1.0:
            sw[y == df_i] *= df_mult
        if mel_mult != 1.0:
            sw[y == mel_i] *= mel_mult
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(X, y, sample_weight=sw)
        p = clf.predict(Fm)
        stats = {c: cls_stats(y_m, p, i) for c, i in pmap.items()}
        agg = {"acc": round(float(accuracy_score(y_m, p)), 4),
               "bal": round(float(balanced_accuracy_score(y_m, p)), 4),
               "f1": round(float(f1_score(y_m, p, average="macro", zero_division=0)), 4)}
        d = stats["dermatofibroma"]
        m = stats["melanoma"]
        print("  %-24s acc %.4f bal %.4f f1 %.4f | DF r%.2f p%.2f f%.3f (pred %4d) | MEL r%.2f p%.2f f%.3f | SCC f%.3f hem f%.3f SK r%.2f" % (
            tag, agg["acc"], agg["bal"], agg["f1"], d["rec"], d["prec"], d["f1"], d["pred_n"],
            m["rec"], m["prec"], m["f1"], stats["squamous cell carcinoma"]["f1"],
            stats["hemangioma"]["f1"], stats["seborrheic keratosis"]["rec"]))
        return {"agg": agg, "df": d, "mel": m, "per_class": stats}

    out = {}
    print("\nbaseline and variants (MILK 7-class):")
    out["base"] = run("base (E21)")
    out["df_0.5"] = run("DF x0.5", df_mult=0.5)
    out["df_0.25"] = run("DF x0.25", df_mult=0.25)
    out["df_0.1"] = run("DF x0.1", df_mult=0.1)
    out["mel_2"] = run("MEL x2", mel_mult=2.0)
    out["mel_3"] = run("MEL x3", mel_mult=3.0)
    if Xde is not None:
        out["derm"] = run("+ DERM x1", use_derm=True)
        out["derm_df_0.25"] = run("+ DERM x1, DF x0.25", df_mult=0.25, use_derm=True)
        out["derm_df_0.1"] = run("+ DERM x1, DF x0.1", df_mult=0.1, use_derm=True)

    # best by MILK macro-F1
    best = max(out.items(), key=lambda kv: kv[1]["agg"]["f1"])
    print("\nbest by MILK macro-F1: %s -> %s" % (best[0], best[1]["agg"]))
    print("  per-class:", {c: (s["rec"], s["prec"], s["f1"]) for c, s in best[1]["per_class"].items()})

    json.dump(out, open(os.path.join(args.out, "e24_results.json"), "w"), indent=2)
    print("\n[e24] wrote e24_results.json")


if __name__ == "__main__":
    main()
