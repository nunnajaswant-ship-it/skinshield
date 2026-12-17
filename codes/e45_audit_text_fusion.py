"""E45 - red-team audit of the in-domain caption-fusion result (E36/E44: top-1 80.84% dedup).

Checks aimed at the ways the image+text union result could be inflated:
  1. Accuracy by IMAGE similarity band to train: >0.99, 0.95-0.99, 0.90-0.95, <=0.90
     for image-only, text-only (union TF-IDF de-leak v2), fused (E36 recipe).
     (If fused accuracy is still much higher in the 0.95-0.99 / 0.90-0.95 bands, residual
      near-duplicates are still inflating the number.)
  2. Top word features of the de-leak v2 model - residual diagnosis synonyms/treatment/template words?
  3. Accuracy by SOURCE (youtube / public / IIYI / textbook / pubmed / ...) for all 3 models:
     does the fusion gain survive outside the caption-richest sources?
  4. CAPTION near-duplicate check: max cosine of each test caption to train captions
     (word-TF-IDF SVD-128 approx): count >0.90 / >0.95, accuracy on those rows, 1-NN label agreement.

    python e45_audit_text_fusion.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.decomposition import TruncatedSVD
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def acc_of(S, y):
    return float((S.argmax(1) == y).mean())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\text")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    import sys
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3
    from e36_deleak_v2 import deleak_v2

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    cap_col = "caption" if "caption" in man.columns else "truncated_caption"
    man_u = man.drop_duplicates("filename")
    cols = [c for c in ("filename", "condition", cap_col, "source") if c in man_u.columns]
    meta = idx[["filename"]].merge(man_u[cols].rename(columns={cap_col: "_cap"}), on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes)}

    sel = np.where(tr | te)[0]
    tr_s, te_s = tr[sel], te[sel]
    y = np.array([c2i.get(c, -1) for c in y3[sel]])
    y_te = y[te_s]
    Xs = X[sel]
    cap_vals = meta["_cap"].values
    src_vals = meta["source"].astype(str).values if "source" in meta.columns else np.array([""] * n)
    src_te = src_vals[sel][te_s]
    caps2 = [deleak_v2(cap_vals[i], y3[i]) for i in sel]
    tr_texts = [caps2[i] for i in np.where(tr_s)[0]]

    print("[e45] fitting vectorizers + 3 probes (image, text union, fused) ...", flush=True)
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=60000, sublinear_tf=True)
    wv.fit(tr_texts)
    Aw = wv.transform(caps2)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000, sublinear_tf=True)
    cv.fit(tr_texts)
    Ac = cv.transform(caps2)
    Au = sparse.hstack([Aw, Ac]).tocsr()
    F = sparse.hstack([sparse.csr_matrix(Xs), Au]).tocsr()

    clf_i = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(Xs[tr_s], y[tr_s])
    clf_t = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(Au[tr_s], y[tr_s])
    clf_f = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(F[tr_s], y[tr_s])
    S_img, S_txt, S_fus = clf_i.predict_proba(Xs[te_s]), clf_t.predict_proba(Au[te_s]), clf_f.predict_proba(F[te_s])
    print("[e45] overall accuracy: image %.4f | text %.4f | fused %.4f" % (
        acc_of(S_img, y_te), acc_of(S_txt, y_te), acc_of(S_fus, y_te)), flush=True)

    out = {}
    # 1. image-similarity bands
    mx = np.empty(len(y_te), dtype=np.float32)
    Xtr_s, Xte_s = Xs[tr_s], Xs[te_s]
    for i in range(0, len(mx), 512):
        mx[i:i + 512] = (Xte_s[i:i + 512] @ Xtr_s.T).max(1)
    print("\n[e45] (1) accuracy by IMAGE-similarity band (test->train max cosine):")
    print("  %-12s %6s %9s %9s %9s" % ("band", "n", "image", "text", "fused"))
    bands = [(">0.99", mx > 0.99), ("0.95-0.99", (mx > 0.95) & (mx <= 0.99)),
             ("0.90-0.95", (mx > 0.90) & (mx <= 0.95)), ("<=0.90", mx <= 0.90)]
    rows = {}
    for nm, m in bands:
        if m.sum():
            r = {"n": int(m.sum()), "image": round(acc_of(S_img[m], y_te[m]), 4),
                 "text": round(acc_of(S_txt[m], y_te[m]), 4), "fused": round(acc_of(S_fus[m], y_te[m]), 4)}
            rows[nm] = r
            print("  %-12s %6d %9.4f %9.4f %9.4f" % (nm, r["n"], r["image"], r["text"], r["fused"]))
    out["bands_image_sim"] = rows

    # 2. top word features of the de-leak v2 word model
    print("\n[e45] (2) top word features per class, de-leak v2 (word TF-IDF -> LR):", flush=True)
    clf_w = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(Aw[tr_s], y[tr_s])
    names = wv.get_feature_names_out()
    coef = clf_w.coef_
    feat_rows = []
    for i, c in enumerate(classes):
        top = np.argsort(-coef[i])[:8]
        toks = ", ".join("%s(%.2f)" % (names[j], coef[i, j]) for j in top)
        feat_rows.append({"class": c, "top_features": " | ".join(names[j] for j in top)})
        print("  %-30s %s" % (c, toks), flush=True)
    pd.DataFrame(feat_rows).to_csv(os.path.join(args.out, "e45_word_top_features_v2.csv"), index=False)

    # 3. accuracy by source
    print("\n[e45] (3) accuracy by source (n>=100):")
    src_rows = {}
    for s in sorted(set(src_te)):
        m = src_te == s
        if m.sum() >= 100:
            r = {"n": int(m.sum()), "image": round(acc_of(S_img[m], y_te[m]), 4),
                 "text": round(acc_of(S_txt[m], y_te[m]), 4), "fused": round(acc_of(S_fus[m], y_te[m]), 4)}
            src_rows[str(s)] = r
            print("  %-22s n=%5d  image %.4f  text %.4f  fused %.4f  (fused-image %+.4f)" % (
                s, r["n"], r["image"], r["text"], r["fused"], r["fused"] - r["image"]))
    out["by_source"] = src_rows

    # 4. caption near-duplicates (word TF-IDF -> SVD-128 approx cosine)
    print("\n[e45] (4) caption similarity test->train (word TF-IDF SVD-128 approx):", flush=True)
    svd = TruncatedSVD(n_components=128, random_state=0)
    Ztr = l2(svd.fit_transform(Aw[tr_s]).astype(np.float32))
    Zte = l2(svd.transform(Aw[te_s]).astype(np.float32))
    mx_cap = np.empty(len(Zte), dtype=np.float32)
    nn_idx = np.empty(len(Zte), dtype=np.int64)
    for i in range(0, len(Zte), 1024):
        S = Zte[i:i + 1024] @ Ztr.T
        j = S.argmax(1)
        nn_idx[i:i + 1024] = j
        mx_cap[i:i + 1024] = S[np.arange(len(j)), j]
    y_tr_s = y[tr_s]
    nn_agree = float((y_tr_s[nn_idx] == y_te).mean())
    print("  caption max-cos: median %.3f  p99 %.3f  max %.3f | >0.95: %d  >0.90: %d | 1-NN label agreement %.3f" % (
        np.median(mx_cap), np.quantile(mx_cap, .99), mx_cap.max(),
        int((mx_cap > 0.95).sum()), int((mx_cap > 0.90).sum()), nn_agree))
    for th in (0.95, 0.90):
        m = mx_cap > th
        print("  rows with caption-sim >%.2f: n=%d  fused acc %.4f | rest fused acc %.4f" % (
            th, int(m.sum()), acc_of(S_fus[m], y_te[m]) if m.sum() else float("nan"),
            acc_of(S_fus[~m], y_te[~m]) if (~m).sum() else float("nan")))
    out["caption_sim"] = {"median": round(float(np.median(mx_cap)), 4),
                          "p99": round(float(np.quantile(mx_cap, .99)), 4),
                          "n_gt95": int((mx_cap > 0.95).sum()),
                          "n_gt90": int((mx_cap > 0.90).sum()),
                          "nn_label_agree": round(nn_agree, 4)}

    json.dump(out, open(os.path.join(args.out, "e45_audit_text_fusion.json"), "w"), indent=2)
    print("\n[e45] wrote e45_audit_text_fusion.json, e45_word_top_features_v2.csv")


if __name__ == "__main__":
    main()
