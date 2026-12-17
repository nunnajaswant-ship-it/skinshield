"""E34 - text-encoder bake-off on de-leaked Derm1M captions (sealed v3 split).

Baseline text encoder: DermLIP text tower (E1 cached `txt.npy`, de-leaked captions).
Candidate frozen sentence encoders (sentence-transformers, CPU), each l2-normalised:
  - sentence-transformers/all-MiniLM-L6-v2        (general, small/fast)
  - BAAI/bge-small-en-v1.5                        (general retrieval)
  - pritamdeka/S-PubMedBert-MS-MARCO              (biomedical)
  - intfloat/multilingual-e5-small                (multilingual; 'query: ' prefix)
  - TF-IDF char 3-5 grams                         (lexical sanity baseline)

For each encoder:
  - text-only probe: LogisticRegression(C=3, class_weight=balanced) on sealed-train rows
  - fusion probe: l2([image cls12, text]) concat -> same probe
  - scores on in-domain v3 sealed test: full and E30/E31 dedup mask (excl >0.95):
    top-1/3/5, balanced, macro-F1
Embeddings are cached per encoder under E:\\SkinShield\\text\\enc_<key>.npy (float16,
rows = the tr|te subset in index.csv order). Reruns are instant once cached.

    pip install -U sentence-transformers      (if not already installed)
    python e34_text_encoder_bakeoff.py
"""
import argparse
import json
import os
import re
import time

import numpy as np
import pandas as pd
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.feature_extraction.text import TfidfVectorizer
from scipy import sparse

ENCODERS = [
    ("minilm", "sentence-transformers/all-MiniLM-L6-v2", None),
    ("bge_small", "BAAI/bge-small-en-v1.5", None),
    ("pubmedbert", "pritamdeka/S-PubMedBert-MS-MARCO", None),
    ("me5_small", "intfloat/multilingual-e5-small", "query: "),
]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def topk(scores, y, ks=(1, 3, 5)):
    order = np.argsort(-scores, axis=1)
    return {"top%d" % k: round(float(np.any(order[:, :k] == y[:, None], axis=1).mean()), 4) for k in ks}


def mets_from_scores(scores, y):
    p = scores.argmax(1)
    tk = topk(scores, y)
    return {"n": int(len(y)), "top1": tk["top1"], "top3": tk["top3"], "top5": tk["top5"],
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def parent_of(h):
    parts = [p.strip() for p in str(h).split(",") if p.strip()]
    return parts[-2] if len(parts) >= 2 else parts[-1]


def deleak(caption, class_name, parent_name):
    """Same de-leak as e1_extract.py (so the new encoders see the same text as DermLIP)."""
    s = str(caption)
    low = s.lower()
    for term in (class_name, parent_name):
        if not term:
            continue
        t = str(term).lower().replace("_", " ")
        low = low.replace(t, "lesion")
    low = re.sub(r"(diagnosed as|diagnosis of|this is a?( clinical)?( skin)? (image|photo) of)\s*[^.,;]*",
                 " ", low)
    low = re.sub(r"\s+", " ", low).strip()
    return low if low else "skin lesion"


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

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    txt_base = l2(np.load(os.path.join(args.feat, "txt.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values

    man = pd.read_csv(args.manifest, low_memory=False)
    cap_col = "caption" if "caption" in man.columns else "truncated_caption"
    man = man.drop_duplicates("filename")
    meta = idx[["filename"]].merge(
        man[["filename", "condition", "hierarchical_disease_label", cap_col]].rename(columns={cap_col: "_cap"}),
        on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    y = np.array([c2i.get(c, -1) for c in y3])

    sel = np.where(tr | te)[0]
    tr_s, te_s = tr[sel], te[sel]
    ytr, yte = y[sel][tr_s], y[sel][te_s]
    X_s = X[sel]
    print("[e34] sel rows %d  train %d  test %d  classes %d" % (len(sel), len(ytr), len(yte), len(classes)), flush=True)

    # dedup mask (>0.95) on test rows
    Xtr_s, Xte_s = X_s[tr_s], X_s[te_s]
    mx = np.empty(len(Xte_s), dtype=np.float32)
    for i in range(0, len(mx), 512):
        mx[i:i + 512] = (Xte_s[i:i + 512] @ Xtr_s.T).max(1)
    mask95 = mx <= 0.95
    print("[e34] dedup>0.95 test rows kept: %d / %d" % (int(mask95.sum()), len(mx)), flush=True)

    # captions (built for sel rows)
    man_idx = man.set_index("filename")
    caps = []
    for f in idx["filename"].astype(str).values[sel]:
        if f in man_idx.index:
            row = man_idx.loc[f]
            caps.append(deleak(row["_cap"] if "_cap" in man_idx.columns else row[cap_col],
                               str(row["condition"]), parent_of(row["hierarchical_disease_label"])))
        else:
            caps.append("skin lesion")
    print("[e34] captions sample:", caps[0][:120], flush=True)

    def report(tag, S, extra=""):
        m_full = mets_from_scores(S, yte)
        m_d = mets_from_scores(S[mask95], yte[mask95])
        print("  %-28s full  top1 %.4f top3 %.4f top5 %.4f bal %.4f F1 %.4f | dedup95 top1 %.4f F1 %.4f %s" % (
            tag, m_full["top1"], m_full["top3"], m_full["top5"], m_full["bal"], m_full["f1"],
            m_d["top1"], m_d["f1"], extra), flush=True)
        return {"full": m_full, "dedup95": m_d}

    def fit_eval(Ftr, Fte):
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
        clf.fit(Ftr, ytr)
        return clf.predict_proba(Fte)

    out = {}
    # image-only reference
    S_img = fit_eval(X_s[tr_s], X_s[te_s])
    out["image_only"] = report("image-only (cls12)", S_img)

    # ---- baseline text encoder (DermLIP, cached)
    Tb = txt_base[sel]
    out["dermlip_text"] = report("dermlip_text (baseline)", fit_eval(Tb[tr_s], Tb[te_s]))
    Fb = l2(np.hstack([X_s, Tb]))
    out["dermlip_text_fused"] = report("dermlip_text + image", fit_eval(Fb[tr_s], Fb[te_s]))

    # ---- sentence-transformers candidates
    try:
        from sentence_transformers import SentenceTransformer
    except Exception:
        SentenceTransformer = None
        print("[e34] sentence-transformers NOT installed -> skipping neural encoders (pip install -U sentence-transformers)", flush=True)

    if SentenceTransformer is not None:
        for key, model_id, prefix in ENCODERS:
            path = os.path.join(args.out, "enc_%s.npy" % key)
            E = None
            if os.path.exists(path):
                try:
                    E = l2(np.load(path).astype(np.float32))
                    if E.shape[0] != len(sel):
                        E = None
                except Exception:
                    E = None
            if E is None:
                t0 = time.time()
                try:
                    st = SentenceTransformer(model_id, device="cpu")
                    texts = ([prefix + t for t in caps] if prefix else caps)
                    emb = st.encode(texts, batch_size=256, show_progress_bar=False,
                                    convert_to_numpy=True, normalize_embeddings=True)
                    np.save(path, emb.astype(np.float16))
                    E = l2(emb.astype(np.float32))
                    print("[e34] encoded %s in %.1f min -> %s" % (key, (time.time() - t0) / 60, path), flush=True)
                except Exception as e:
                    print("[e34] encoder %s failed: %s" % (key, str(e)[:200]), flush=True)
                    continue
            out[key] = report(key, fit_eval(E[tr_s], E[te_s]), "(dim %d)" % E.shape[1])
            Ff = l2(np.hstack([X_s, E]))
            out[key + "_fused"] = report(key + " + image", fit_eval(Ff[tr_s], Ff[te_s]))

    # ---- TF-IDF char baseline
    try:
        t0 = time.time()
        vec = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), max_features=50000,
                              sublinear_tf=True, min_df=2)
        all_cap_tr = [caps[i] for i in np.where(tr_s)[0]]
        vec.fit(all_cap_tr)
        A = vec.transform(caps)
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
        clf.fit(A[tr_s], ytr)
        S = clf.predict_proba(A[te_s])
        out["tfidf"] = report("tfidf-char 3-5", S, "(fit %.1f min)" % ((time.time() - t0) / 60))
        Af = sparse.hstack([sparse.csr_matrix(X_s), A]).tocsr()
        clf2 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
        clf2.fit(Af[tr_s], ytr)
        out["tfidf_fused"] = report("tfidf-char + image", clf2.predict_proba(Af[te_s]))
    except Exception as e:
        print("[e34] tfidf failed:", str(e)[:200], flush=True)

    json.dump(out, open(os.path.join(args.out, "e34_results.json"), "w"), indent=2)
    print("\n[e34] wrote e34_results.json in", args.out)
    print("[e34] summary (dedup95: top1 / macro-F1):")
    for k in [k for k in out if not k.endswith("_fused")]:
        v = out[k]["dedup95"]
        line = "  %-24s text %.4f / %.4f" % (k, v["top1"], v["f1"])
        fv = out.get(k + "_fused")
        if fv:
            line += "  |  +image %.4f / %.4f" % (fv["dedup95"]["top1"], fv["dedup95"]["f1"])
        print(line)


if __name__ == "__main__":
    main()
