"""E6 - external validation on MILK10k clinical close-ups (image-only).

Protocol:
  1. train our probe (cls12 features, v2 labels) on our SEALED TRAIN rows only
  2. map MILK10k clinical close-ups onto our v2 classes (7 overlapping classes)
  3. extract DermLIP cls12 features for those images
  4. score blind on MILK - overall, per class, and by skin_tone_class
  5. print a random baseline (1/K) alongside

Run on the college PC (has the features and the dataset):
    python e6_eval_external.py --milk E:\\SkinShield\\datasets\\MILK10k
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


def map_milk_dx(s):
    """MILK10k diagnosis_3|diagnosis_4 -> our v2 class, or None."""
    s = str(s).lower()
    if "basal cell carcinoma" in s:
        return "basal cell carcinoma"
    if "squamous cell carcinoma" in s:
        return "squamous cell carcinoma"
    if "melanoma" in s:
        return "melanoma"
    if "seborrheic keratosis" in s:
        return "seborrheic keratosis"
    if "dermatofibroma" in s:
        return "dermatofibroma"
    if "hemangioma" in s:
        return "hemangioma"
    if "nevus" in s:
        return "nevus"
    return None

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--milk", default=r"E:\SkinShield\datasets\MILK10k")
    ap.add_argument("--out", default=r"E:\SkinShield\e6")
    ap.add_argument("--batch", type=int, default=16)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    # ---- 1. our probe
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    m = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(m).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    # Map row-by-row with map_label. Do NOT use LV2.apply_map here: it filters
    # and resets the index, so its .index no longer addresses the feature rows.
    lab = [LV2.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y2 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    classes = sorted(set(y2[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    ytr = np.array([c2i[c] for c in y2[tr]])
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(X[tr], ytr)
    print("[e6] probe trained on ours: %d rows, %d classes" % (tr.sum(), len(classes)))

    # ---- 2. MILK metadata -> mapped clinical rows
    md = pd.read_csv(os.path.join(args.milk, "metadata.csv"), low_memory=False)
    ti = pd.read_csv(os.path.join(args.milk, "supplements", "training_input.csv"), low_memory=False)
    tone = ti.drop_duplicates("isic_id").set_index("isic_id")["skin_tone_class"].to_dict()
    cl = md[md["image_type"] == "clinical: close-up"].copy()
    dx = cl["diagnosis_3"].fillna("") + " | " + cl["diagnosis_4"].fillna("")
    cl["ours"] = dx.map(map_milk_dx)
    cl = cl[cl["ours"].notna()].copy()
    cl = cl[cl["ours"].isin(classes)].copy()
    cl["tone"] = cl["isic_id"].map(tone)
    print("[e6] MILK clinical close-ups mapped: %d  (classes present: %s)" %
          (len(cl), ", ".join(sorted(cl["ours"].unique()))))
    print("[e6] tone distribution:", cl["tone"].value_counts().sort_index().to_dict())

    # ---- 3. features for MILK images
    cache = os.path.join(args.out, "milk_cls12.npy")
    order = os.path.join(args.out, "milk_order.csv")
    img_dir = os.path.join(args.milk, "images")
    if os.path.exists(cache) and os.path.exists(order) and len(pd.read_csv(order)) == len(cl):
        F = np.load(cache)
    else:
        import open_clip
        model, _, preprocess = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
        model.eval()
        dev = "cuda" if torch.cuda.is_available() else "cpu"
        model = model.to(dev)
        paths = [os.path.join(img_dir, i + ".jpg") for i in cl["isic_id"]]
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
                    print("  milk %d/%d" % (min(k + args.batch, len(paths)), len(paths)), flush=True)
        F = np.concatenate(feats)
        np.save(cache, F.astype(np.float16))
        cl[["isic_id", "ours", "tone"]].to_csv(order, index=False)
    F = l2(F.astype(np.float32))

    # ---- 4. scoring
    present = sorted(set(cl["ours"]))

    # (a) the deployed 38-class head scored against a 7-class subset - reference only
    pred38 = clf.predict(F)
    ytrue38 = np.array([c2i[c] for c in cl["ours"]])
    acc38 = accuracy_score(ytrue38, pred38)
    print("[e6] (a) deployed 38-class head on this subset: acc %.4f" % acc38)

    # (b) fair test: probe restricted to the classes both taxonomies share
    p2i = {c: i for i, c in enumerate(present)}
    sel = tr & np.isin(y2, present)
    clf7 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf7.fit(X[sel], np.array([p2i[c] for c in y2[sel]]))
    print("[e6] (b) restricted probe on the %d shared classes: %d of our rows" % (len(present), int(sel.sum())))

    pred = clf7.predict(F)
    ytrue = np.array([p2i[c] for c in cl["ours"]])
    acc = accuracy_score(ytrue, pred)
    bal = balanced_accuracy_score(ytrue, pred)
    f1 = f1_score(ytrue, pred, average="macro", zero_division=0)
    print("\n================ EXTERNAL TEST: MILK10k clinical close-ups ================")
    print(" n = %d   classes = %d   random chance = %.4f" % (len(cl), len(present), 1.0 / len(present)))
    print(" accuracy %.4f   balanced %.4f   macro-F1 %.4f" % (acc, bal, f1))
    print("===========================================================================")

    rows = []
    for c, i in p2i.items():
        msk = ytrue == i
        if msk.sum():
            rows.append({"class": c, "n": int(msk.sum()),
                         "recall": round(float((pred[msk] == i).mean()), 4)})
    per = pd.DataFrame(rows).sort_values("n", ascending=False)
    print("\nper-class recall:\n" + per.to_string(index=False))

    print("\nby skin tone class (0 = very dark ... 5 = very light):")
    for t, g in cl.assign(pred=pred).groupby("tone"):
        msk = np.array([p2i[x] for x in g["ours"]])
        print("  tone %s: n=%4d  acc %.4f  macroF1 %.4f" %
              (t, len(g), accuracy_score(msk, g["pred"]), f1_score(msk, g["pred"], average="macro", zero_division=0)))

    json.dump({"acc": round(float(acc), 4), "balanced": round(float(bal), 4), "macro_f1": round(float(f1), 4),
               "n": len(cl), "classes": len(present), "chance": round(1.0 / len(present), 4),
               "deployed38_acc_on_subset": round(float(acc38), 4), "per_class": rows},
              open(os.path.join(args.out, "e6_results.json"), "w"), indent=2)
    print("\n[e6] wrote e6_results.json")


if __name__ == "__main__":
    main()
