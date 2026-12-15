"""E18 - DERM12345 (clean dermoscopy, CC BY 4.0) as a training source for the
7 MILK tumour classes.

  1. map DERM12345 labels to v2 (derm12345_labels.py); restrict to the 7 classes
  2. extract DermLIP cls12 features for the mapped DERM12345 images (cached)
  3. DERM12345 official test (dermoscopy):
       (a) probe trained on DERM12345 train only        - dermoscopy ceiling
       (b) probe trained on our 7-class Derm1M train    - cross-modal transfer
       (c) combined Derm1M 7-class + DERM12345 train x w
  4. the same probes on MILK locked clinical test (reference 0.6291 / 0.5193 / 0.4139)

    python e18_derm12345_eval.py --root E:\\SkinShield\\datasets\\DERM12345
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
from PIL import Image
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
    ap.add_argument("--root", default=r"E:\SkinShield\datasets\DERM12345")
    ap.add_argument("--out", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--batch", type=int, default=16)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2
    import derm12345_labels as DL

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

    # ---- MILK cache
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    present = sorted(mo["ours"].unique())
    pmap = {c: i for i, c in enumerate(present)}
    y_m = np.array([pmap[c] for c in mo["ours"]])

    tr7 = tr & np.isin(y2, present)
    Xo7 = X[tr7]
    yo7 = np.array([pmap[c] for c in y2[tr7]])
    print("[e18] our 7-class train rows:", int(tr7.sum()))

    # ---- DERM12345 supplemental + labels
    sp = os.path.join(args.root, "supplements", "derm12345_supplemental.csv")
    if not os.path.exists(sp):
        raise SystemExit("missing " + sp)
    sup = pd.read_csv(sp, low_memory=False)
    sup["v2"] = sup["label"].map(DL.map_label)
    k = sup["v2"].isin(present).values
    d = sup[k].reset_index(drop=True)
    print("[e18] DERM12345 mapped to the 7 classes: %d of %d rows" % (len(d), len(sup)))
    print("   by class:", d["v2"].value_counts().to_dict())
    print("   by split:", d["split"].value_counts().to_dict())
    print("   mappable labels:", sorted(sup.loc[k, "label"].astype(str).unique().tolist()))

    imgdir = os.path.join(args.root, "images")
    paths = [os.path.join(imgdir, str(i) + ".jpg") for i in d["isic_id"]]
    missing = [p for p in paths if not os.path.exists(p)]
    print("[e18] images found %d / %d (missing %d)" % (len(paths) - len(missing), len(paths), len(missing)))
    if missing:
        raise SystemExit("missing images, e.g. " + missing[0])

    # ---- features (cached)
    cache = os.path.join(args.out, "derm12345_cls12.npy")
    order = os.path.join(args.out, "derm12345_order.csv")
    ok_cache = False
    if os.path.exists(cache) and os.path.exists(order):
        od = pd.read_csv(order)
        ok_cache = len(od) == len(d) and (od["isic_id"].astype(str).values == d["isic_id"].astype(str).values).all()
    if ok_cache:
        F = np.load(cache)
        print("[e18] loaded cached features", F.shape)
    else:
        import open_clip
        model, _, preprocess = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
        model.eval()
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        model = model.to(dev)
        feats = []
        with torch.no_grad():
            for k2 in range(0, len(paths), args.batch):
                imgs = []
                for p in paths[k2:k2 + args.batch]:
                    try:
                        imgs.append(preprocess(Image.open(p).convert("RGB")))
                    except Exception:
                        imgs.append(torch.zeros(3, 224, 224))
                feats.append(model.encode_image(torch.stack(imgs).to(dev)).float().cpu().numpy())
                if (k2 // args.batch) % 40 == 0:
                    print("  derm12345 %d/%d" % (min(k2 + args.batch, len(paths)), len(paths)), flush=True)
        F = np.concatenate(feats).astype(np.float16)
        np.save(cache, F)
        d[["isic_id", "v2", "split"]].to_csv(order, index=False)
        print("[e18] saved features cache", F.shape)
    F = l2(F.astype(np.float32))

    trd = d["split"].astype(str).eq("train").values
    ted = d["split"].astype(str).eq("test").values
    y_d = np.array([pmap[c] for c in d["v2"]])
    print("[e18] DERM12345 train %d  test %d" % (int(trd.sum()), int(ted.sum())))

    out = {}

    # (a) DERM12345-only probe (dermoscopy)
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(F[trd], y_d[trd])
    p = clf.predict(F[ted])
    out["derm_only_on_derm_test"] = mets(y_d[ted], p)
    print("\n(a) DERM12345-trained probe -> DERM12345 test (dermoscopy ceiling): "
          "acc %.4f balanced %.4f macro-F1 %.4f (n=%d)" % (
              out["derm_only_on_derm_test"]["acc"], out["derm_only_on_derm_test"]["balanced"],
              out["derm_only_on_derm_test"]["macro_f1"], out["derm_only_on_derm_test"]["n"]))
    print("    per-class recall:", {c: round(float((p[y_d[ted] == i] == i).mean()), 3) for c, i in pmap.items()})

    # (b) our Derm1M 7-class probe
    clf_o = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf_o.fit(Xo7, yo7)
    p = clf_o.predict(F[ted])
    out["derm1m_on_derm_test"] = mets(y_d[ted], p)
    print("\n(b) Derm1M 7-class probe -> DERM12345 test (cross-modal): "
          "acc %.4f balanced %.4f macro-F1 %.4f" % (
              out["derm1m_on_derm_test"]["acc"], out["derm1m_on_derm_test"]["balanced"],
              out["derm1m_on_derm_test"]["macro_f1"]))
    p = clf_o.predict(Fm)
    out["derm1m_on_milk"] = mets(y_m, p)
    print("    Derm1M 7-class probe -> MILK reference: acc %.4f balanced %.4f macro-F1 %.4f" % (
        out["derm1m_on_milk"]["acc"], out["derm1m_on_milk"]["balanced"], out["derm1m_on_milk"]["macro_f1"]))

    # (c) combined: our 7-class rows + DERM12345 train rows (weight w)
    print("\n(c) combined training (Derm1M 7-class + DERM12345 train x w):")
    for w in (1.0, 3.0, 5.0):
        Xc = np.vstack([Xo7, F[trd]])
        yc = np.concatenate([yo7, y_d[trd]])
        sw = np.concatenate([np.ones(len(yo7)), np.full(int(trd.sum()), float(w))])
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        clf.fit(Xc, yc, sample_weight=sw)
        pm = clf.predict(Fm)
        pd_ = clf.predict(F[ted])
        out["comb_w%d_milk" % int(w)] = mets(y_m, pm)
        out["comb_w%d_dermtest" % int(w)] = mets(y_d[ted], pd_)
        print("  w=%.0f  MILK: acc %.4f balanced %.4f macro-F1 %.4f | DERM test: acc %.4f balanced %.4f macro-F1 %.4f" % (
            w, out["comb_w%d_milk" % int(w)]["acc"], out["comb_w%d_milk" % int(w)]["balanced"],
            out["comb_w%d_milk" % int(w)]["macro_f1"], out["comb_w%d_dermtest" % int(w)]["acc"],
            out["comb_w%d_dermtest" % int(w)]["balanced"], out["comb_w%d_dermtest" % int(w)]["macro_f1"]))
        print("     MILK per-class recall:", {c: round(float((pm[y_m == i] == i).mean()), 3) for c, i in pmap.items()})

    json.dump(out, open(os.path.join(args.out, "e18_results.json"), "w"), indent=2)
    print("\n[e18] wrote e18_results.json")


if __name__ == "__main__":
    main()
