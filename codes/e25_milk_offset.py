"""E25 - post-hoc logit-offset calibration on the MILK 7-class probe (targeted class fix).

Class-weight multipliers did not move DF's ~500 false positives (E24), so test a
decision-threshold fix instead: subtract a constant from the DF logit (or add to melanoma)
and sweep. Two base models, cached features:
  A. E21 base: our 7-class rows (11,369) + DermaCon 7-class rows (35) x5
  B. A + DERM12345 train rows x1 (9,612)  [E24 best by macro-F1]

Offsets are chosen on MILK (dev); report full 7-class table for the best setting.

    python e25_milk_offset.py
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

    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])
    df_i = pmap["dermatofibroma"]
    mel_i = pmap["melanoma"]

    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])

    od = pd.read_csv(os.path.join(args.out, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.out, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.out, "dermacon_v2.csv"), low_memory=False)
    dd = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"), on="Image_name", how="left")
    d7 = (dd["split"].astype(str) == "train") & dd["v2"].isin(present)
    Xd7 = Fd[d7.values]
    yd7 = np.array([pmap[c] for c in dd.loc[d7.values, "v2"]])

    Xde = yde = None
    op = os.path.join(args.derm, "derm12345_order.csv")
    cp = os.path.join(args.derm, "derm12345_cls12.npy")
    if os.path.exists(op) and os.path.exists(cp):
        do = pd.read_csv(op)
        Fde = l2(np.load(cp).astype(np.float32))
        mde = (do["split"].astype(str) == "train") & do["v2"].isin(present)
        Xde = Fde[mde.values]
        yde = np.array([pmap[c] for c in do.loc[mde.values, "v2"]])

    def fit_model(use_derm):
        X = np.vstack([Xo7, Xd7])
        y = np.concatenate([yo7, yd7])
        sw = np.concatenate([np.ones(len(yo7)), np.full(len(yd7), 5.0)])
        if use_derm and Xde is not None:
            X = np.vstack([X, Xde])
            y = np.concatenate([y, yde])
            sw = np.concatenate([sw, np.ones(len(yde))])
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(X, y, sample_weight=sw)
        assert list(clf.classes_) == list(range(len(present)))
        P = clf.predict_proba(Fm)
        return np.log(np.clip(P, 1e-12, 1.0))

    def evaluate(scores, df_off=0.0, mel_off=0.0):
        s = scores.copy()
        if df_off:
            s[:, df_i] += df_off
        if mel_off:
            s[:, mel_i] += mel_off
        p = s.argmax(1)
        agg = {"acc": round(float(accuracy_score(y_m, p)), 4),
               "bal": round(float(balanced_accuracy_score(y_m, p)), 4),
               "f1": round(float(f1_score(y_m, p, average="macro", zero_division=0)), 4)}
        st = {c: cls_stats(y_m, p, i) for c, i in pmap.items()}
        return agg, st

    out = {}
    for tag, use_derm in (("base", False), ("derm", True)):
        if use_derm and Xde is None:
            continue
        S = fit_model(use_derm)
        print("\n" + "=" * 100)
        print("MODEL %s" % ("A: base (E21)" if not use_derm else "B: base + DERM12345 x1"))
        print("=" * 100)
        rows = []

        def line(tag2, df_off, mel_off):
            agg, st = evaluate(S, df_off, mel_off)
            d, m = st["dermatofibroma"], st["melanoma"]
            rows.append({"tag": tag2, "df": df_off, "mel": mel_off, **agg,
                         "DF": d, "MEL": m, "SCC_f1": st["squamous cell carcinoma"]["f1"],
                         "hem_f1": st["hemangioma"]["f1"], "SK_rec": st["seborrheic keratosis"]["rec"]})
            print("  %-16s df%+5.1f mel%+5.1f | acc %.4f bal %.4f f1 %.4f | DF r%.2f p%.2f f%.3f pred%4d | MEL r%.2f p%.2f f%.3f | SCC f%.3f hem f%.3f" % (
                tag2, df_off, mel_off, agg["acc"], agg["bal"], agg["f1"], d["rec"], d["prec"],
                d["f1"], d["pred_n"], m["rec"], m["prec"], m["f1"],
                st["squamous cell carcinoma"]["f1"], st["hemangioma"]["f1"]))

        print("DF offset sweep (melanoma offset 0):")
        for off in (0.0, -1.0, -2.0, -3.0, -4.0, -5.0):
            line("DF sweep", off, 0.0)
        print("melanoma offset sweep (DF offset 0):")
        for off in (1.0, 2.0, 3.0):
            line("MEL sweep", 0.0, off)

        # grid: best by macro F1
        grid = []
        for df_off in (0.0, -1.0, -2.0, -3.0, -4.0, -5.0, -6.0):
            for mel_off in (0.0, 1.0, 2.0):
                agg, st = evaluate(S, df_off, mel_off)
                grid.append((agg["f1"], df_off, mel_off, agg, st))
        grid.sort(key=lambda x: -x[0])
        print("top 5 grid configs by macro-F1:")
        for f1, df_off, mel_off, agg, st in grid[:5]:
            d, m = st["dermatofibroma"], st["melanoma"]
            print("  df%+.1f mel%+.1f -> acc %.4f bal %.4f f1 %.4f | DF f%.3f (r%.2f p%.2f) MEL f%.3f (r%.2f p%.2f)" % (
                df_off, mel_off, agg["acc"], agg["bal"], agg["f1"], d["f1"], d["rec"], d["prec"],
                m["f1"], m["rec"], m["prec"]))
        f1, df_off, mel_off, agg, st = grid[0]
        print("\nBEST %s: df_off %.0f mel_off %.0f -> %s" % (tag, df_off, mel_off, agg))
        print("  full per-class:")
        for c in present:
            s = st[c]
            print("    %-28s r %.3f p %.3f f1 %.3f (pred %4d)" % (c, s["rec"], s["prec"], s["f1"], s["pred_n"]))
        out[tag] = {"best": {"df_off": df_off, "mel_off": mel_off, **agg},
                    "best_per_class": st, "sweep": rows}

    json.dump(out, open(os.path.join(args.out, "e25_results.json"), "w"), indent=2)
    print("\n[e25] wrote e25_results.json")


if __name__ == "__main__":
    main()
