"""E14 - external validation on DermaCon-IN (Indian clinical images, image-only).

Protocol (same idea as E6/E7):
  1. map DermaCon-IN Disease_label -> v2 classes via e13_dermacon_map.py
  2. train our probe on our sealed train rows only (never on DermaCon-IN)
  3. extract DermLIP cls12 features for the mapped DermaCon-IN images (cached)
  4. score:
       (a) deployed 38-class head, accuracy on the mapped subset (reference)
       (b) shared-class probe: classes with >= --min-n mapped images; train
           restricted to them, score blind on DermaCon-IN
       (c) per-class recall + top wrong prediction
       (d) by Fitzpatrick and Monk skin tone
       (e) official DermaCon-IN test split only (1,051 images)
  5. in-domain sealed-test reference for the same shared classes

    python e14_dermacon_eval.py --root E:\\SkinShield\\datasets\\DermaCon-IN
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix

IMG_EXT = (".jpg", ".jpeg", ".png", ".bmp", ".webp")


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def metrics(y, pred, k):
    return {"n": int(len(y)), "acc": round(float(accuracy_score(y, pred)), 4),
            "balanced": round(float(balanced_accuracy_score(y, pred)), 4),
            "macro_f1": round(float(f1_score(y, pred, average="macro",
                                             labels=list(range(k)), zero_division=0)), 4)}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DermaCon-IN")
    ap.add_argument("--mapcsv", default=r"E:\SkinShield\dermacon\dermacon_v2.csv")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--min-n", type=int, default=15)
    ap.add_argument("--batch", type=int, default=16)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    # ---- our rows (same construction as E6/E7)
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
    y38 = np.array([c2i[c] for c in y2[tr]])

    # ---- DermaCon-IN mapped rows
    m = pd.read_csv(args.mapcsv, low_memory=False)
    m["v2"] = m["v2"].astype(str).str.strip()
    m = m[m["v2"].isin(classes38)].reset_index(drop=True)
    cnt = m["v2"].value_counts()
    shared = sorted([c for c in cnt.index if cnt[c] >= args.min_n])
    print("[e14] mapped rows %d  classes %d" % (len(m), m["v2"].nunique()))
    print("[e14] shared classes (n >= %d): %d" % (args.min_n, len(shared)))
    print("   " + ", ".join("%s:%d" % (c, cnt[c]) for c in shared))

    # ---- image paths
    img = {}
    for dirpath, dirs, files in os.walk(args.root):
        for f in files:
            if f.lower().endswith(IMG_EXT):
                img[f] = os.path.join(dirpath, f)
    paths = [img.get(str(nm)) for nm in m["Image_name"]]
    missing = sum(p is None for p in paths)
    print("[e14] images found %d / %d  missing %d" % (len(paths) - missing, len(paths), missing))
    if missing:
        raise SystemExit("missing images - fix paths first")

    # ---- features (cached)
    cache = os.path.join(args.out, "dermacon_cls12.npy")
    order = os.path.join(args.out, "dermacon_order.csv")
    ok_cache = False
    if os.path.exists(cache) and os.path.exists(order):
        od = pd.read_csv(order)
        ok_cache = len(od) == len(m) and (od["Image_name"].astype(str).values ==
                                          m["Image_name"].astype(str).values).all()
    if ok_cache:
        F = np.load(cache)
        print("[e14] loaded cached features", F.shape)
    else:
        import open_clip
        model, _, preprocess = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
        model.eval()
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        model = model.to(dev)
        feats = []
        with torch.no_grad():
            for k in range(0, len(paths), args.batch):
                imgs = []
                for p in paths[k:k + args.batch]:
                    try:
                        imgs.append(preprocess(Image.open(p).convert("RGB")))
                    except Exception:
                        imgs.append(torch.zeros(3, 224, 224))
                feats.append(model.encode_image(torch.stack(imgs).to(dev)).float().cpu().numpy())
                if (k // args.batch) % 30 == 0:
                    print("  dermacon %d/%d" % (min(k + args.batch, len(paths)), len(paths)), flush=True)
        F = np.concatenate(feats).astype(np.float16)
        np.save(cache, F)
        m[["Image_name", "v2"]].to_csv(order, index=False)
        print("[e14] saved features cache", F.shape)
    F = l2(F.astype(np.float32))

    out = {"mapped_rows": int(len(m)), "shared_classes": shared,
           "shared_counts": {c: int(cnt[c]) for c in shared}}

    # ---- (a) deployed 38-class head
    clf38 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf38.fit(X[tr], y38)
    y_m38 = np.array([c2i[c] for c in m["v2"]])
    p38 = clf38.predict(F)
    out["deployed_38_head_acc"] = round(float(accuracy_score(y_m38, p38)), 4)
    print("\n(a) deployed 38-class head on all mapped DermaCon-IN rows: acc %.4f (n=%d)" %
          (out["deployed_38_head_acc"], len(m)))

    # ---- shared-class probe
    tr_sh = tr & np.isin(y2, shared)
    te_sh = te & np.isin(y2, shared)
    p2i = {c: i for i, c in enumerate(shared)}
    K = len(shared)
    ytr_sh = np.array([p2i[c] for c in y2[tr_sh]])
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(X[tr_sh], ytr_sh)
    print("[e14] shared probe trained on our rows:", int(tr_sh.sum()), "across", K, "classes")

    # in-domain reference
    y_te_sh = np.array([p2i[c] for c in y2[te_sh]])
    p_te_sh = clf.predict(X[te_sh])
    out["in_domain_ref"] = metrics(y_te_sh, p_te_sh, K)
    print("\nIN-DOMAIN reference (our sealed test, same %d classes):" % K)
    print("  n=%d acc %.4f balanced %.4f macro-F1 %.4f" % (
        out["in_domain_ref"]["n"], out["in_domain_ref"]["acc"],
        out["in_domain_ref"]["balanced"], out["in_domain_ref"]["macro_f1"]))

    # DermaCon-IN evaluation
    msub = m[m["v2"].isin(shared)].reset_index(drop=True)
    Fsub = F[m["v2"].isin(shared).values]
    y_d = np.array([p2i[c] for c in msub["v2"]])
    p_d = clf.predict(Fsub)
    out["dermacon"] = metrics(y_d, p_d, K)
    print("\n================ EXTERNAL TEST: DermaCon-IN (Indian clinical images) ================")
    print(" n = %d   classes = %d   random chance (balanced) = %.4f" % (len(y_d), K, 1.0 / K))
    print(" accuracy %.4f   balanced %.4f   macro-F1 %.4f" % (
        out["dermacon"]["acc"], out["dermacon"]["balanced"], out["dermacon"]["macro_f1"]))
    print("=====================================================================================")

    # per-class recall + top wrong prediction
    cm = confusion_matrix(y_d, p_d, labels=list(range(K)))
    rows = {}
    print("\nper-class recall (DermaCon-IN):")
    print("  %-30s %5s %7s   %s" % ("class", "n", "recall", "top wrong -> count"))
    for c, i in p2i.items():
        msk = y_d == i
        rec = float((p_d[msk] == i).mean()) if msk.sum() else float("nan")
        wrong = cm[i].copy()
        wrong[i] = 0
        tops = []
        for j in np.argsort(-wrong)[:3]:
            if wrong[j] > 0:
                tops.append("%s:%d" % (shared[j], int(wrong[j])))
        rows[c] = {"n": int(msk.sum()), "recall": round(rec, 4), "top_wrong": "; ".join(tops)}
        print("  %-30s %5d %7.3f   %s" % (c, int(msk.sum()), rec, "; ".join(tops)))
    out["per_class"] = rows

    # tone strata
    print("\nby Fitzpatrick (FST) and Monk skin tone (MST):")
    tone_tables = {}
    for col in ("Fitzpatrick", "Monk_skin_tone"):
        if col not in msub.columns:
            continue
        tt = {}
        for g in sorted(msub[col].astype(str).unique()):
            msk = (msub[col].astype(str) == g).values
            if msk.sum() == 0:
                continue
            tt[g] = metrics(y_d[msk], p_d[msk], K)
            print("  %-16s %-6s n=%4d acc %.4f balanced %.4f macro-F1 %.4f" % (
                col, g, tt[g]["n"], tt[g]["acc"], tt[g]["balanced"], tt[g]["macro_f1"]))
        tone_tables[col] = tt
    out["tone"] = tone_tables

    # official test split only
    if "split" in msub.columns:
        msk = (msub["split"].astype(str) == "test").values
        if msk.sum():
            out["dermacon_test_split"] = metrics(y_d[msk], p_d[msk], K)
            print("\nofficial DermaCon-IN test split only: n=%d acc %.4f balanced %.4f macro-F1 %.4f" % (
                out["dermacon_test_split"]["n"], out["dermacon_test_split"]["acc"],
                out["dermacon_test_split"]["balanced"], out["dermacon_test_split"]["macro_f1"]))

    json.dump(out, open(os.path.join(args.out, "e14_results.json"), "w"), indent=2)
    print("\n[e14] wrote e14_results.json in", args.out)


if __name__ == "__main__":
    main()
