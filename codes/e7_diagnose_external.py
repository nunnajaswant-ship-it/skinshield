"""E7 - dissect the MILK10k external result.

E6 showed 0.125 accuracy vs 0.143 chance on the 7 shared classes. This script
separates four possible causes using the E6 feature cache (no image work):

  (a) in-domain reference  - same probe, our own sealed test, 7 classes
  (b) within-MILK CV       - can DermLIP features separate these 7 classes on
                             MILK clinical close-ups at all? (clean labels,
                             same domain; the ceiling a supervised model could
                             reach with this encoder)
  (c) zero-shot text       - DermLIP text encoder, class-name prompt ensemble
  (d) feature-space shift  - MILK features vs our per-class centroids

Run after e6_eval_external.py (needs E:\\SkinShield\\e6\\milk_cls12.npy):
    python e7_diagnose_external.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score, confusion_matrix
from sklearn.model_selection import StratifiedKFold


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def report(tag, y, pred, classes):
    acc = accuracy_score(y, pred)
    bal = balanced_accuracy_score(y, pred)
    f1 = f1_score(y, pred, average="macro", zero_division=0)
    print("  %-28s n=%4d  acc %.4f  balanced %.4f  macro-F1 %.4f" % (tag, len(y), acc, bal, f1))
    return {"acc": round(float(acc), 4), "balanced": round(float(bal), 4),
            "macro_f1": round(float(f1), 4), "n": int(len(y))}


def show_confusion(y, pred, classes, title):
    cm = confusion_matrix(y, pred, labels=list(range(len(classes))))
    df = pd.DataFrame(cm, index=["true:" + c for c in classes],
                      columns=["pred:" + c for c in classes])
    print("\n" + title)
    print(df.to_string())
    print("\nprediction counts:", {classes[i]: int((pred == i).sum()) for i in range(len(classes))})
    return df


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\e6")
    args = ap.parse_args()

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v2 as LV2

    # ---- our data (identical to E6)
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
    te = (split == "test") & keep

    # ---- MILK cached features
    F = np.load(os.path.join(args.out, "milk_cls12.npy")).astype(np.float32)
    F = l2(F)
    od = pd.read_csv(os.path.join(args.out, "milk_order.csv"))
    present = sorted(od["ours"].unique())
    p2i = {c: i for i, c in enumerate(present)}
    y_m = np.array([p2i[c] for c in od["ours"]])

    print("[e7] our rows %d; MILK rows %d; classes %d" % (int(tr.sum()), len(F), len(present)))
    print("[e7] our train counts (7 classes):",
          {c: int((tr & (y2 == c)).sum()) for c in present})
    print("[e7] MILK counts:", {c: int((y_m == p2i[c]).sum()) for c in present})

    out = {}

    # ---- (a) in-domain reference, same probe, 7 classes
    tr7 = tr & np.isin(y2, present)
    te7 = te & np.isin(y2, present)
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(X[tr7], np.array([p2i[c] for c in y2[tr7]]))
    pred_our = clf.predict(X[te7])
    y_our = np.array([p2i[c] for c in y2[te7]])
    print("\n(a) IN-DOMAIN reference (our sealed test, 7 classes):")
    out["in_domain"] = report("our sealed test", y_our, pred_our, present)

    # ---- (b) MILK: probe-trained confusion
    pred_m = clf.predict(F)
    print("\n(b) MILK with our probe:")
    out["milk_probe"] = report("MILK clinical", y_m, pred_m, present)
    cm = show_confusion(y_m, pred_m, present, "confusion matrix, our probe on MILK:")
    out["confusion"] = cm.values.tolist()

    # ---- (c) within-MILK 5-fold CV
    print("\n(c) WITHIN-MILK 5-fold CV (DermLIP features, clean labels):")
    skf = StratifiedKFold(n_splits=5, shuffle=True, random_state=42)
    oof = np.zeros(len(F), dtype=int)
    fold_scores = []
    for k, (a, b) in enumerate(skf.split(F, y_m)):
        c2 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
        c2.fit(F[a], y_m[a])
        oof[b] = c2.predict(F[b])
        fold_scores.append((accuracy_score(y_m[b], oof[b]),
                            balanced_accuracy_score(y_m[b], oof[b]),
                            f1_score(y_m[b], oof[b], average="macro", zero_division=0)))
    fs = np.array(fold_scores)
    print("  fold acc      : %.4f +- %.4f" % (fs[:, 0].mean(), fs[:, 0].std()))
    print("  fold balanced : %.4f +- %.4f" % (fs[:, 1].mean(), fs[:, 1].std()))
    print("  fold macro-F1 : %.4f +- %.4f" % (fs[:, 2].mean(), fs[:, 2].std()))
    out["within_milk_cv"] = report("pooled OOF", y_m, oof, present)
    out["within_milk_cv"]["fold_acc_mean"] = round(float(fs[:, 0].mean()), 4)
    out["within_milk_cv"]["fold_balanced_mean"] = round(float(fs[:, 1].mean()), 4)
    print("\nWITHIN-MILK per-class recall (pooled OOF):")
    for c, i in p2i.items():
        msk = y_m == i
        print("  %-26s n=%4d recall %.3f" % (c, int(msk.sum()), float((oof[msk] == i).mean())))
    show_confusion(y_m, oof, present, "confusion matrix, within-MILK OOF:")

    # ---- (d) zero-shot text prototypes
    print("\n(d) ZERO-SHOT text prototype (DermLIP text encoder, prompt ensemble):")
    import torch
    import open_clip
    model, _, _ = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
    model.eval()
    tok = open_clip.get_tokenizer("hf-hub:redlessone/DermLIP_ViT-B-16")
    TEMPLATES = [
        "{}",
        "a photo of {}",
        "a clinical photo of {}",
        "a close-up photo of {}",
        "a dermatology photo of {}",
        "a skin image of {}",
    ]
    T = []
    with torch.no_grad():
        for c in present:
            e = model.encode_text(tok([t.format(c) for t in TEMPLATES])).float()
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            e = e / e.norm()
            T.append(e.numpy())
    T = np.stack(T)
    zs = F @ T.T
    pred_zs = zs.argmax(1)
    out["zero_shot"] = report("MILK zero-shot", y_m, pred_zs, present)
    print("  zero-shot per-class recall:")
    for c, i in p2i.items():
        msk = y_m == i
        print("  %-26s n=%4d recall %.3f  mean-sim %.3f" %
              (c, int(msk.sum()), float((pred_zs[msk] == i).mean()), float(zs[msk, i].mean())))
    print("  zero-shot prediction counts:",
          {present[i]: int((pred_zs == i).sum()) for i in range(len(present))})

    # ---- (e) feature-space shift
    print("\n(e) FEATURE-SPACE SHIFT (cosine to our train class centroids):")
    C = []
    for c in present:
        sel = tr & (y2 == c)
        C.append(l2(X[sel].mean(0, keepdims=True))[0])
    C = np.stack(C)
    sim_m = F @ C.T
    sim_o = X[te7] @ C.T
    own_m = sim_m[np.arange(len(F)), y_m].mean()
    own_o = sim_o[np.arange(len(y_our)), y_our].mean()
    max_m = sim_m.max(1).mean()
    max_o = sim_o.max(1).mean()
    print("  mean cosine to TRUE-class centroid : MILK %.4f   our test %.4f" % (own_m, own_o))
    print("  mean cosine to BEST centroid       : MILK %.4f   our test %.4f" % (max_m, max_o))
    print("  mean cosine overall (dataset mean)  : %.4f" %
          float(l2(F.mean(0, keepdims=True))[0] @ l2(X[tr7].mean(0, keepdims=True))[0]))
    out["shift"] = {"own_centroid_milk": round(float(own_m), 4),
                    "own_centroid_ours": round(float(own_o), 4),
                    "best_centroid_milk": round(float(max_m), 4),
                    "best_centroid_ours": round(float(max_o), 4)}
    print("  nearest-centroid accuracy on MILK: %.4f" %
          accuracy_score(y_m, sim_m.argmax(1)))

    json.dump(out, open(os.path.join(args.out, "e7_diag.json"), "w"), indent=2)
    print("\n[e7] wrote e7_diag.json")


if __name__ == "__main__":
    main()
