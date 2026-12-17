"""E35 - lexical text audit: is the TF-IDF caption boost clinical vocabulary or
source/template leakage?

E34: char_wb 3-5 TF-IDF + LR beat every dense encoder on de-leaked captions
(text-only dedup95 F1 0.7362 vs best neural 0.6365; +image 0.7777 vs 0.6989).
Before trusting it, check what the lexical model reads and whether the caption
distribution lets a text model predict `source` (classes differ by source).

Checks (same sealed v3 rows / same de-leak / same dedup>0.95 test mask as E34):
  1. word (1,2)-gram TF-IDF, char_wb (3,5), and their union; text-only + fused with image
  2. top positive word features per class (are they clinical descriptors or template tokens?)
  3. source predictability from caption text (LR on word TF-IDF, balanced) vs majority source
  4. class x source Cramer's V on the test rows; per-source test accuracy of the text model

    python e35_text_lexical_audit.py
"""
import argparse
import json
import os
import re

import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import chi2_contingency
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score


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
    s = "" if pd.isna(caption) else str(caption)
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
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    cap_col = "caption" if "caption" in man.columns else "truncated_caption"
    have_src = "source" in man.columns
    cols = ["filename", "condition", "hierarchical_disease_label", cap_col] + (["source"] if have_src else [])
    man = man.drop_duplicates("filename")
    meta = idx[["filename"]].merge(man[cols].rename(columns={cap_col: "_cap"}), on="filename", how="left")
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
    fn_sel = idx["filename"].astype(str).values[sel]
    # captions via the id->row map (meta is aligned to idx order, so direct iloc works)
    caps_all = [deleak(meta["_cap"].iloc[i], str(meta["condition"].iloc[i]),
                       parent_of(meta["hierarchical_disease_label"].iloc[i])) for i in sel]
    src_s = meta["source"].astype(str).values[sel] if have_src else np.array([""] * len(sel))

    # dedup>0.95 mask
    Xtr_s, Xte_s = X_s[tr_s], X_s[te_s]
    mx = np.empty(len(Xte_s), dtype=np.float32)
    for i in range(0, len(mx), 512):
        mx[i:i + 512] = (Xte_s[i:i + 512] @ Xtr_s.T).max(1)
    mask95 = mx <= 0.95
    print("[e35] rows %d train %d test %d kept>0.95 %d" % (len(sel), len(ytr), len(yte), int(mask95.sum())), flush=True)

    tr_texts = [caps_all[i] for i in np.where(tr_s)[0]]

    def eval_text(tag, A, do_fused=True, extra=""):
        res = {}
        clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
        clf.fit(A[tr_s], ytr)
        S = clf.predict_proba(A[te_s])
        m_full = mets_from_scores(S, yte)
        m_d = mets_from_scores(S[mask95], yte[mask95])
        res["full"] = m_full
        res["dedup95"] = m_d
        line = "  %-26s text full top1 %.4f F1 %.4f | dedup95 top1 %.4f F1 %.4f" % (
            tag, m_full["top1"], m_full["f1"], m_d["top1"], m_d["f1"])
        if do_fused:
            F = sparse.hstack([sparse.csr_matrix(X_s), A]).tocsr()
            cf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
            cf.fit(F[tr_s], ytr)
            SF = cf.predict_proba(F[te_s])
            mf = mets_from_scores(SF, yte)
            md = mets_from_scores(SF[mask95], yte[mask95])
            res["fused_full"] = mf
            res["fused_dedup95"] = md
            line += " | +img dedup95 top1 %.4f F1 %.4f" % (md["top1"], md["f1"])
        print(line + extra, flush=True)
        return res, clf, S

    # 1. word / char / union
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=60000, sublinear_tf=True)
    wv.fit(tr_texts)
    Aw = wv.transform(caps_all)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000, sublinear_tf=True)
    cv.fit(tr_texts)
    Ac = cv.transform(caps_all)
    Au = sparse.hstack([Aw, Ac]).tocsr()
    out = {}
    out["word"], clf_w, S_w = eval_text("word 1-2 TF-IDF", Aw)
    out["char"], _, _ = eval_text("char_wb 3-5 TF-IDF", Ac)
    out["union"], _, _ = eval_text("word+char union", Au)

    # 2. top positive features per class (word model)
    names = wv.get_feature_names_out()
    coef = clf_w.coef_
    rows = []
    print("\n[e35] top 8 positive word features per class (from the word TF-IDF model):", flush=True)
    for i, c in enumerate(classes):
        top = np.argsort(-coef[i])[:8]
        toks = ", ".join("%s(%.2f)" % (names[j], coef[i, j]) for j in top)
        rows.append({"class": c, "top_features": ", ".join(names[j] for j in top)})
        print("  %-30s %s" % (c, toks), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(args.out, "e35_top_word_features.csv"), index=False)

    # 3. can source be predicted from the caption text?
    if have_src and len(set(src_s[tr_s])) > 1:
        svals = sorted(set(src_s[tr_s]) | set(src_s[te_s]))
        smap2 = {s: i for i, s in enumerate(svals)}
        ys = np.array([smap2[s] for s in src_s])
        clf_s = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
        clf_s.fit(Aw[tr_s], ys[tr_s])
        ps = clf_s.predict(Aw[te_s])
        maj = pd.Series(src_s[te_s]).value_counts(normalize=True).max()
        src_res = {"sources": len(svals), "acc": round(float(accuracy_score(ys[te_s], ps)), 4),
                   "balanced": round(float(balanced_accuracy_score(ys[te_s], ps)), 4),
                   "majority_baseline": round(float(maj), 4)}
        print("\n[e35] source prediction from caption text (word TF-IDF): acc %.4f balanced %.4f (majority %.4f)" % (
            src_res["acc"], src_res["balanced"], src_res["majority_baseline"]), flush=True)
        out["source_pred"] = src_res

        # 4. class x source association on test rows
        tab = pd.crosstab(yte, src_s[te_s])
        if tab.shape[0] > 1 and tab.shape[1] > 1:
            chi2 = chi2_contingency(tab.values)[0]
            N = tab.values.sum()
            V = float(np.sqrt(chi2 / (N * (min(tab.shape) - 1) + 1e-9)))
            out["cramers_v_test"] = round(V, 4)
            print("[e35] class x source Cramer's V on test rows: %.4f" % V)

        # per-source test accuracy of the word text model
        pw = S_w.argmax(1)
        rows = []
        for s in sorted(set(src_s[te_s])):
            m = src_s[te_s] == s
            if m.sum() >= 60:
                rows.append({"source": s, "n": int(m.sum()),
                             "acc": round(float(accuracy_score(yte[m], pw[m])), 4)})
        if rows:
            print("\n[e35] word text model accuracy by source (n>=60):", flush=True)
            for r in sorted(rows, key=lambda x: -x["n"]):
                print("  %-24s n=%5d acc=%.4f" % (r["source"], r["n"], r["acc"]), flush=True)
            out["per_source_acc"] = rows

    json.dump(out, open(os.path.join(args.out, "e35_text_lexical_audit.json"), "w"), indent=2)
    print("\n[e35] wrote e35_text_lexical_audit.json, e35_top_word_features.csv")


if __name__ == "__main__":
    main()
