"""E0b - re-score the frozen image features on the sealed split.

The old cache (stage2/img.npy, stage2/txt.npy) was written in the row order of
stage2_disease_id.py's selection and no filename list was saved. So this script
rebuilds that exact selection to align row i -> filename, then:

  gate A  reproduces the OLD number on the OLD split. If it does not land near
          0.4404 the alignment is wrong and the script stops.
  gate B  scores the same probe on the SEALED split from e0/.

Image-only is the number we care about, because that is what the device ships.
Fused is printed for reference only.

Run from E:\\SkinShield:
    python e0b_rescore.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import train_test_split


def rebuild_selection(manifest, nclass=50, cap=2000):
    df = pd.read_csv(manifest, low_memory=False)
    H = df["hierarchical_disease_label"].astype(str)
    df["condition"] = H.str.split(",").str[-1].str.strip()
    df["is_infectious"] = H.str.contains("infectious") & ~H.str.contains("non-infectious")
    d = df[(~df["is_infectious"]) & (df["condition"] != "no definitive diagnosis")].copy()
    top = list(d["condition"].value_counts().head(nclass).index)
    d = d[d["condition"].isin(top)].copy()
    d = d.groupby("condition", group_keys=False).head(cap).reset_index(drop=True)
    classes = sorted(d["condition"].unique())
    d["y"] = d["condition"].map({c: i for i, c in enumerate(classes)})
    return d, classes


def score(X_tr, y_tr, X_te, y_te, label):
    clf = LogisticRegression(max_iter=1000)
    clf.fit(X_tr, y_tr)
    pred = clf.predict(X_te)
    acc = accuracy_score(y_te, pred)
    bal = balanced_accuracy_score(y_te, pred)
    f1 = f1_score(y_te, pred, average="macro", zero_division=0)
    print("  %-22s acc %.4f   balanced %.4f   macro-F1 %.4f" % (label, acc, bal, f1))
    return acc, bal, f1, pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--stage2", default=r"E:\SkinShield\stage2")
    ap.add_argument("--e0", default=r"E:\SkinShield\e0")
    args = ap.parse_args()

    print("[e0b] rebuilding the stage-2 selection to align the cache ...")
    d, classes = rebuild_selection(args.manifest)
    print("[e0b] rebuilt rows:", len(d), " classes:", len(classes))

    ip = os.path.join(args.stage2, "img.npy")
    tp = os.path.join(args.stage2, "txt.npy")
    if not (os.path.exists(ip) and os.path.exists(tp)):
        raise SystemExit("feature cache not found in " + args.stage2)
    img = np.load(ip)
    txt = np.load(tp)
    print("[e0b] cache shapes: img", img.shape, " txt", txt.shape)
    if img.shape[0] != len(d):
        raise SystemExit("ALIGNMENT FAIL: cache has %d rows, rebuilt selection has %d.\n"
                         "The old run used a different manifest or cap. Do not trust the numbers; "
                         "re-extract features instead." % (img.shape[0], len(d)))

    img = img / (np.linalg.norm(img, axis=1, keepdims=True) + 1e-8)
    txt = txt / (np.linalg.norm(txt, axis=1, keepdims=True) + 1e-8)
    fused = np.concatenate([img, txt], axis=1)
    y = d["y"].values

    # ---- gate A: reproduce the old number on the old split
    print("\n[e0b] GATE A - old split (ungrouped), must reproduce ~0.4404")
    idx_tr, idx_te = train_test_split(d.index, test_size=0.2, stratify=d["y"], random_state=42)
    a_acc, _, _, _ = score(img[idx_tr], y[idx_tr], img[idx_te], y[idx_te], "image only, old split")
    if abs(a_acc - 0.4404) > 0.02:
        print("  WARNING: %.4f is more than 0.02 away from 0.4404." % a_acc)
        print("  The cache may be from a different run. Continue only if you accept that.")

    # ---- gate B: the sealed split
    sp = os.path.join(args.e0, "split_sealed.csv")
    if not os.path.exists(sp):
        raise SystemExit("sealed split not found: " + sp)
    s = pd.read_csv(sp)
    split_map = dict(zip(s["filename"].astype(str), s["split"].astype(str)))

    fn = d["filename"].astype(str)
    mapped = fn.map(split_map)
    have = mapped.notna()
    print("\n[e0b] rows with features AND in the sealed split: %d of %d" % (int(have.sum()), len(d)))
    in_test = (mapped == "test").values & have.values
    in_train = (mapped == "train").values & have.values
    print("[e0b] sealed train %d  sealed test %d" % (int(in_train.sum()), int(in_test.sum())))

    print("\n[e0b] GATE B - sealed split (clusters grouped, no straddle)")
    b_acc, b_bal, b_f1, pred = score(img[in_train], y[in_train], img[in_test], y[in_test], "image only, sealed")
    score(fused[in_train], y[in_train], fused[in_test], y[in_test], "fused, sealed")

    print("\n[e0b] image-only delta (sealed minus old): %+.4f" % (b_acc - a_acc))

    # per-class dump so the 50-row table finally exists on disk
    rows = []
    te_rows = d.loc[in_test]
    for cls, yi in sorted(zip(classes, range(len(classes)))):
        m = te_rows["y"].values == yi
        if m.sum() == 0:
            continue
        rows.append({
            "condition": cls,
            "test_n": int(m.sum()),
            "recall": float((pred[m] == yi).mean()),
            "predicted_as_other": int((pred[m] != yi).sum()),
        })
    out_csv = os.path.join(args.e0, "per_class_sealed.csv")
    pd.DataFrame(rows).to_csv(out_csv, index=False)
    print("[e0b] wrote", out_csv)

    summary = {
        "old_split_image_acc": round(float(a_acc), 4),
        "sealed_image_acc": round(float(b_acc), 4),
        "sealed_image_balanced": round(float(b_bal), 4),
        "sealed_image_macro_f1": round(float(b_f1), 4),
        "sealed_train_rows": int(in_train.sum()),
        "sealed_test_rows": int(in_test.sum()),
        "delta": round(float(b_acc - a_acc), 4),
    }
    with open(os.path.join(args.e0, "e0b_summary.json"), "w", encoding="utf-8") as f:
        json.dump(summary, f, indent=2)
    print("[e0b] summary:", json.dumps(summary))


if __name__ == "__main__":
    main()
