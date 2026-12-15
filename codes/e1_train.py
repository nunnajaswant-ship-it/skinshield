"""E1 - train and compare probes on the sealed split, including a hierarchy head.

Variants compared (all on the same sealed train/test rows):

    A  cls12 only            512-d   the current baseline
    B  cls6 + cls9 + cls12   2048-d  multi-layer
    C  B + patch mean/std    3584-d  adds texture and layout statistics
    D  C + de-leaked text    4096-d  reference only, not the shipped path

Plus, for the best variant, a hierarchy head: a coarse parent model whose
log-probability is added to the fine-class logits, with the mixing weight chosen
on a held-out slice of TRAIN only.

Run from E:\\SkinShield (after e1_extract.py):
    python e1_train.py --feat E:\\SkinShield\\e1 --split E:\\SkinShield\\e0\\split_sealed.csv \
        --manifest E:\\SkinShield\\manifest.csv
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import train_test_split


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def load_block(feat_dir, name, n):
    p = os.path.join(feat_dir, name + ".npy")
    a = np.load(p).astype(np.float32)
    if a.shape[0] < n:
        raise SystemExit("%s has %d rows, index has %d - extraction incomplete?" % (name, a.shape[0], n))
    return a[:n]


def fit_probe(Xtr, ytr, Xva, yva, seed=0):
    best = None
    for C in (0.03, 0.1, 0.3, 1.0, 3.0):
        clf = LogisticRegression(max_iter=3000, C=C, class_weight="balanced", n_jobs=-1)
        clf.fit(Xtr, ytr)
        f1 = f1_score(yva, clf.predict(Xva), average="macro", zero_division=0)
        if best is None or f1 > best[0]:
            best = (f1, C, clf)
    return best[2], best[1]


def evaluate(clf, Xte, yte, label):
    pred = clf.predict(Xte)
    acc = accuracy_score(yte, pred)
    bal = balanced_accuracy_score(yte, pred)
    f1 = f1_score(yte, pred, average="macro", zero_division=0)
    print("  %-26s acc %.4f   balanced %.4f   macro-F1 %.4f" % (label, acc, bal, f1))
    return {"acc": round(float(acc), 4), "balanced": round(float(bal), 4),
            "macro_f1": round(float(f1), 4)}, pred


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--seed", type=int, default=0)
    args = ap.parse_args()

    idx_path = os.path.join(args.feat, "index.csv")
    if not os.path.exists(idx_path):
        raise SystemExit("index.csv missing - run e1_extract.py first")
    idx = pd.read_csv(idx_path)
    n = len(idx)
    print("[e1t] rows:", n)

    spl = pd.read_csv(args.split)
    m = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(m).values
    if pd.isna(split).any():
        raise SystemExit("some feature rows are not in the sealed split")

    man = pd.read_csv(args.manifest, low_memory=False)
    cls_col = "condition" if "condition" in man.columns else "disease_label"

    def parent_of(h):
        parts = [p.strip() for p in str(h).split(",") if p.strip()]
        return parts[-2] if len(parts) >= 2 else parts[-1]

    meta = man[["filename", cls_col, "hierarchical_disease_label"]].drop_duplicates("filename")
    meta["parent"] = meta["hierarchical_disease_label"].map(parent_of)
    meta = idx[["filename"]].merge(meta, on="filename", how="left")
    y_str = meta[cls_col].astype(str).values
    p_str = meta["parent"].astype(str).values
    classes = sorted(set(y_str))
    parents = sorted(set(p_str))
    c2i = {c: i for i, c in enumerate(classes)}
    p2i = {p: i for i, p in enumerate(parents)}
    y = np.array([c2i[c] for c in y_str])
    yp = np.array([p2i[p] for p in p_str])
    print("[e1t] classes:", len(classes), " parents:", len(parents))

    tr = split == "train"
    te = split == "test"
    print("[e1t] sealed train %d  test %d" % (tr.sum(), te.sum()))

    feats = {}
    for name in ("cls12_proj", "cls6", "cls9", "pmean", "pstd", "txt"):
        feats[name] = l2(load_block(args.feat, name, n))

    variants = {
        "A_cls12": np.hstack([feats["cls12_proj"]]),
        "B_multilayer": np.hstack([feats["cls6"], feats["cls9"], feats["cls12_proj"]]),
        "C_plus_patch": np.hstack([feats["cls6"], feats["cls9"], feats["cls12_proj"],
                                   feats["pmean"], feats["pstd"]]),
        "D_plus_text": np.hstack([feats["cls6"], feats["cls9"], feats["cls12_proj"],
                                  feats["pmean"], feats["pstd"], feats["txt"]]),
    }

    # held-out slice of TRAIN for C and lambda selection
    tr_idx = np.where(tr)[0]
    sub_tr, sub_va = train_test_split(tr_idx, test_size=0.1, stratify=y[tr_idx],
                                      random_state=args.seed)
    results = {}
    best = (None, -1, None)
    for name, X in variants.items():
        Xs = l2(X)
        clf, C = fit_probe(Xs[sub_tr], y[sub_tr], Xs[sub_va], y[sub_va], args.seed)
        res, pred = evaluate(clf, Xs[te], y[te], name + " (C=%.2f)" % C)
        res["C"] = C
        results[name] = res
        if name != "D_plus_text" and res["macro_f1"] > best[1]:
            best = (name, res["macro_f1"], clf)

    # hierarchy head on the best frozen variant
    name = best[0]
    Xs = l2(variants[name])
    fine, C = fit_probe(Xs[sub_tr], y[sub_tr], Xs[sub_va], y[sub_va], args.seed)
    coarse = LogisticRegression(max_iter=3000, C=C, class_weight="balanced", n_jobs=-1)
    coarse.fit(Xs[sub_tr], yp[sub_tr])
    parent_of_class = np.array([p2i[p_str[np.where(y == i)[0][0]]] for i in range(len(classes))])
    # the coarse model only knows parents present in TRAIN; map to its own column order
    coarse_cols = {int(c): j for j, c in enumerate(coarse.classes_)}

    def coarse_logprob(X):
        pr = coarse.predict_proba(X)
        pr = np.hstack([pr, np.ones((pr.shape[0], 1), dtype=pr.dtype)])  # last col = unknown parent
        cols = np.array([coarse_cols.get(int(p), pr.shape[1] - 1) for p in parent_of_class])
        return np.log(np.clip(pr[:, cols], 1e-9, 1))

    best_lam, best_f1 = 0.0, -1
    for lam in (0.0, 0.25, 0.5, 1.0):
        sc = np.log(np.clip(fine.predict_proba(Xs[sub_va]), 1e-9, 1)) + \
             lam * coarse_logprob(Xs[sub_va])
        f1 = f1_score(y[sub_va], sc.argmax(1), average="macro", zero_division=0)
        if f1 > best_f1:
            best_f1, best_lam = f1, lam
    sc = np.log(np.clip(fine.predict_proba(Xs[te]), 1e-9, 1)) + \
         best_lam * coarse_logprob(Xs[te])
    pred_h = sc.argmax(1)
    acc = accuracy_score(y[te], pred_h)
    bal = balanced_accuracy_score(y[te], pred_h)
    f1 = f1_score(y[te], pred_h, average="macro", zero_division=0)
    print("  %-26s acc %.4f   balanced %.4f   macro-F1 %.4f" % ("hierarchy (lam=%.2f)" % best_lam, acc, bal, f1))
    results["E_hierarchy"] = {"acc": round(float(acc), 4), "balanced": round(float(bal), 4),
                              "macro_f1": round(float(f1), 4), "lambda": best_lam,
                              "base_variant": name}

    # per-class dump for the hierarchy model
    rows = []
    for i, c in enumerate(classes):
        msk = y[te] == i
        if msk.sum():
            rows.append({"condition": c, "test_n": int(msk.sum()),
                         "recall": round(float((pred_h[msk] == i).mean()), 4)})
    pd.DataFrame(rows).to_csv(os.path.join(args.feat, "per_class_e1.csv"), index=False)
    json.dump({"results": results, "best_variant": name},
              open(os.path.join(args.feat, "e1_results.json"), "w"), indent=2)
    print("\n[e1t] wrote e1_results.json and per_class_e1.csv in", args.feat)
    print("[e1t] headline delta vs A: %+.4f macro-F1" %
          (results["E_hierarchy"]["macro_f1"] - results["A_cls12"]["macro_f1"]))


if __name__ == "__main__":
    main()
