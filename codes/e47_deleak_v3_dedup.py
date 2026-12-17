"""E47 - de-leak v3 + exact caption-near-duplicate audit for the in-domain text branch.

E45 showed the in-domain caption-fusion headline (E36/E44, de-leak v2) is not clean:
  * v2 top features still contain residual diagnosis words / plurals / Chinese label
    names / treatment words and template junk (dermatofibromas, hemangiomas, carcinomas,
    sarcoma, eczema, psoriasis Chinese names, isotretinoin, propranolol, acyclovir, ...)
  * 6,888/14,170 test captions have SVD-128 caption cosine >0.95 to a train caption and
    fused accuracy is .904 there vs .756 elsewhere (the SVD number is approximate).
  * image-similarity bands show the 0.95-0.99 band is still inflated (image acc .655 vs
    .377 in <=0.90); dedup at >0.95 alone is not strict enough.

E47 builds a stricter de-leak v3, then re-scores text-only and fused with exact sparse
caption similarity and clean-subset masks:
  1. de-leak v3: ASCII-normalise (drops CJK etc.), remove numbers; replace ALL v3 class
     names + all E36 class-specific synonyms globally + residual disease/treatment words
     with "lesion"; drop stopwords/template boilerplate tokens; keep morphology/symptoms.
  2. exact word-TF-IDF cosine test->train for captions (no SVD approximation), 1-NN label
     agreement, counts at >.95/>.90/>.85, accuracy by caption-similarity band.
  3. raw-caption normalised exact duplicate count.
  4. full metrics (n, top1, top3, top5, balanced, macro-F1) for image-only, text-v3,
     fused-v3 on: full test; image-cos <=.95; image-cos <=.90; cap-cos <=.95;
     cap-cos <=.90; clean = image-cos <=.90 AND cap-cos <=.90; clean minus raw dup rows.
  5. top word features of the de-leak v3 model (confirm residual diagnosis words are gone).
  6. per-source accuracy on full and clean masks.

    python e47_deleak_v3_dedup.py

Needs labels_v3.py and e36_deleak_v2.py beside this script (already downloaded for E45).
"""
import argparse
import json
import os
import re
import sys
import unicodedata
from functools import lru_cache

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score

# ---------------------------------------------------------------------------
# de-leak v3
# ---------------------------------------------------------------------------
# Residual explicit diagnosis / subtype / treatment terms seen in E45 top features.
EXTRA_LEAK_TERMS = [
    # plurals / derivations of class names not caught by E36 boundary matching
    "acneiform", "acnes", "alopecic", "baldness", "hair loss", "traction",
    "cancers", "skin cancer", "skin cancers", "carcinomas", "carcinoma", "malignant",
    "in situ", "situ", "sarcomas", "sarcoma", "dermatofibromas", "histiocytoma",
    "histiocytomas", "hemangiomas", "haemangiomas", "folliculitides", "eczemas",
    "erysipeloid", "impetigo", "melanomas", "keratoses", "keratosis", "warts",
    "verruca", "verrucae", "molluscum", "mollusca", "ichthyotic", "vulgaris",
    "acquisita", "iga", "eb", "bullosa", "epidermolysis", "pemphigoid", "pemphigus",
    "psoriasiform", "psoriatic", "lichenoid", "planopilaris", "planus",
    "neurofibromas", "neurofibroma", "plexiform", "au lait", "cafe", "recklinghausen",
    "erythemas", "exanthem", "exanthems", "drug rash", "drug-induced", "drug induced",
    "eruptions", "eruption", "bullous", "bcc", "bccs", "scc", "sccs",
    # other disease names / subtype cues seen as top features
    "melasma", "scarlet fever", "scarlet", "hiv", "aids", "cafe au lait",
    "solar", "simplex", "systemic", "endemic", "cherry", "strawberry",
    "kaposi", "ks", "hhv-8", "hhv8", "herald", "herald patch",
    "dermatophytosis", "ringworm", "tinea", "dermatophyte", "dermatophytes",
    "mite", "mites", "sarcoptes", "scabietic",
    # treatment / procedure / test words
    "isotretinoin", "propranolol", "acyclovir", "antiviral", "antivirals",
    "antibiotic", "antibiotics", "chemotherapy", "cryotherapy", "excision",
    "iodine", "antihistamine", "antihistamines", "biopsy", "surgery", "laser",
    "phototherapy", "steroid", "steroids", "corticosteroid", "corticosteroids",
    "topical", "methotrexate", "cyclosporine", "biologics", "hydroxychloroquine",
    "dapsone", "ivermectin", "permethrin", "griseofulvin", "terbinafine",
    "fluconazole", "minoxidil", "finasteride", "doxycycline", "tetracycline",
    "tretinoin", "benzoyl", "salicylic", "emollient", "emollients",
    "antifungal", "antifungals", "vaccine", "vaccines", "tppa", "vdrl", "rpr",
]

# Stopwords + template/source boilerplate. Morphology/symptom words are kept.
STOP_BOILER = set("""
a an the of and or with in on to for from by at as is are was were be been being
this that these those it its their they them we you your our has have had do does did
not no nor but if then so than too very can could may might will would should which
who whom whose what when where why how all any both each few more most other some such
only own same just now image images photo photos picture pictures clinical presentation
case cases patient patients skin lesion lesions disease diseases condition conditions
disorder disorders nos type types common shows showing shown seen see view close closeup
area site body form forms variant variants called known also often usually caused cause
causes causing affect affects affected affecting associated due after before during
including include includes via using used use left right unk treated treatment treatments
therapy therapies medication medications drug drugs vs chinese english typical classic
classical commonly rare rarely multiple
""".split())


def ascii_norm(s):
    s = unicodedata.normalize("NFKD", str(s))
    return s.encode("ascii", "ignore").decode("ascii")


def _build_global_terms(EXTRA_SYNONYMS):
    terms = set(EXTRA_SYNONYMS.keys())
    for vals in EXTRA_SYNONYMS.values():
        terms.update(vals)
    terms.update(EXTRA_LEAK_TERMS)
    terms = {ascii_norm(t).lower().strip() for t in terms if t and str(t).strip()}
    return sorted(terms, key=len, reverse=True)


_GLOBAL_CACHE = {}


def global_terms(EXTRA_SYNONYMS):
    key = id(EXTRA_SYNONYMS)
    if key not in _GLOBAL_CACHE:
        _GLOBAL_CACHE[key] = _build_global_terms(EXTRA_SYNONYMS)
    return _GLOBAL_CACHE[key]


@lru_cache(maxsize=None)
def _compiled_terms(terms_tuple):
    pattern = r"(?<!\w)(?:" + "|".join(re.escape(t) for t in terms_tuple) + r")(?!\w)"
    return re.compile(pattern, flags=re.I)


def _replace_terms(s, terms):
    if not terms:
        return s
    return _compiled_terms(tuple(terms)).sub(" lesion ", s)


def deleak_v3(text, cls, EXTRA_SYNONYMS, target_terms=None):
    """Stricter de-leak: ASCII only, no digits, global disease/treatment strip, boilerplate."""
    s = "" if pd.isna(text) else str(text)
    s = ascii_norm(s)
    s = re.sub(r"\d+(?:\.\d+)?", " ", s)
    # class-specific synonyms (E36) + ALL class names/synonyms globally (v3)
    if target_terms:
        s = _replace_terms(s, target_terms)
    s = _replace_terms(s, global_terms(EXTRA_SYNONYMS))
    toks = re.findall(r"[a-z]+", s.lower())
    toks = [t for t in toks if t not in STOP_BOILER and len(t) > 1]
    out = " ".join(toks)
    return out if len(out) > 1 else "unk"


# ---------------------------------------------------------------------------
# metrics / similarity helpers
# ---------------------------------------------------------------------------
def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def topk(S, y, ks=(1, 3, 5)):
    order = np.argsort(-S, axis=1)
    return {"top%d" % k: round(float(np.any(order[:, :k] == y[:, None], axis=1).mean()), 4) for k in ks}


def mets(S, y):
    p = S.argmax(1)
    return {"n": int(len(y)), **topk(S, y),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def acc(S, y):
    if len(y) == 0:
        return float("nan")
    return round(float((S.argmax(1) == y).mean()), 4)


def max_sparse_cos(Aq, B, block=256):
    """Exact cosine max of each row of L2-normalised sparse Aq against sparse B."""
    n = Aq.shape[0]
    mx = np.zeros(n, dtype=np.float32)
    ix = np.full(n, -1, dtype=np.int64)
    Bt = B.T.tocsr()
    for i in range(0, n, block):
        S = (Aq[i:i + block] @ Bt)
        S = S.toarray() if sparse.issparse(S) else np.asarray(S)
        j = S.argmax(1)
        ix[i:i + block] = j
        mx[i:i + block] = S[np.arange(len(j)), j]
    return mx, ix


def norm_raw_caption(s):
    s = ascii_norm(s).lower()
    s = re.sub(r"[^a-z0-9]+", " ", s)
    return " ".join(s.split())


def show_mask(name, mask, img, txt, fus, y):
    rows = {"n": int(mask.sum())}
    for tag, S in (("image", img), ("text", txt), ("fused", fus)):
        rows[tag] = mets(S[mask], y[mask])
    print("\n[%s] n=%d" % (name, rows["n"]), flush=True)
    for tag in ("image", "text", "fused"):
        r = rows[tag]
        print("  %-6s top1 %.4f  top3 %.4f  top5 %.4f  bal %.4f  F1 %.4f" % (
            tag, r["top1"], r["top3"], r["top5"], r["bal"], r["f1"]), flush=True)
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\text")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3
    from e36_deleak_v2 import EXTRA_SYNONYMS, terms_for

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

    # ---------------- de-leak v3 captions ----------------
    caps3 = []
    for i in sel:
        cls = y3[i]
        caps3.append(deleak_v3(cap_vals[i], cls, EXTRA_SYNONYMS, target_terms=terms_for(cls)))
    caps3 = np.array(caps3, dtype=object)
    n_empty = int(sum(1 for c in caps3 if c == "unk"))
    print("[e47] de-leak v3: %d rows, %d global terms, %d captions -> 'unk'" % (
        len(sel), len(global_terms(EXTRA_SYNONYMS)), n_empty), flush=True)
    print("[e47] samples (raw -> v3):")
    shown = 0
    for j in range(len(sel)):
        raw = "" if pd.isna(cap_vals[sel[j]]) else str(cap_vals[sel[j]])
        if len(raw) > 50 and caps3[j] != "unk" and shown < 10:
            print("  [%s]" % y3[sel[j]])
            print("    R:", ascii_norm(raw)[:140])
            print("    V3:", caps3[j][:140])
            shown += 1

    raw_caps = ["" if pd.isna(cap_vals[i]) else str(cap_vals[i]) for i in sel]
    raw_tr_norm = {norm_raw_caption(raw_caps[i]) for i in np.where(tr_s)[0] if norm_raw_caption(raw_caps[i])}
    raw_te_norm = [norm_raw_caption(raw_caps[i]) for i in np.where(te_s)[0]]
    raw_exact = np.array([bool(s) and (s in raw_tr_norm) for s in raw_te_norm], dtype=bool)
    clean_tr = set(caps3[tr_s]) - {"unk"}
    clean_exact = np.array([(c in clean_tr) and c != "unk" for c in caps3[te_s]], dtype=bool)
    print("[e47] raw normalized caption exact duplicate in train: %d test rows; v3-cleaned exact dup: %d" % (
        int(raw_exact.sum()), int(clean_exact.sum())), flush=True)

    # ---------------- vectorizers + probes ----------------
    tr_texts = [caps3[i] for i in np.where(tr_s)[0]]
    print("[e47] fitting word + char TF-IDF on v3 captions ...", flush=True)
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=60000, sublinear_tf=True)
    wv.fit(tr_texts)
    Aw = wv.transform(caps3)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000, sublinear_tf=True)
    cv.fit(tr_texts)
    Ac = cv.transform(caps3)
    Au = sparse.hstack([Aw, Ac]).tocsr()

    print("[e47] fitting image, text-v3, fused-v3 probes ...", flush=True)
    clf_i = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(Xs[tr_s], y[tr_s])
    clf_t = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(Au[tr_s], y[tr_s])
    F = sparse.hstack([sparse.csr_matrix(Xs), Au]).tocsr()
    clf_f = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(F[tr_s], y[tr_s])
    P_img = clf_i.predict_proba(Xs[te_s])
    P_txt = clf_t.predict_proba(Au[te_s])
    P_fus = clf_f.predict_proba(F[te_s])
    print("[e47] overall acc: image %.4f | text-v3 %.4f | fused-v3 %.4f" % (
        acc(P_img, y_te), acc(P_txt, y_te), acc(P_fus, y_te)), flush=True)

    out = {"rows": int(len(sel)), "test_rows": int(len(y_te)),
           "global_terms": int(len(global_terms(EXTRA_SYNONYMS))), "unk_captions": n_empty}

    # ---------------- top word features of v3 ----------------
    print("\n[e47] top word features per class, de-leak v3 (word TF-IDF -> LR):", flush=True)
    clf_w = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1).fit(Aw[tr_s], y[tr_s])
    names = wv.get_feature_names_out()
    coef = clf_w.coef_
    feat_rows = []
    for i, c in enumerate(classes):
        top = np.argsort(-coef[i])[:8]
        toks = ", ".join("%s(%.2f)" % (names[j], coef[i, j]) for j in top)
        feat_rows.append({"class": c, "top_features": " | ".join(names[j] for j in top),
                          "top_weights": " | ".join("%.2f" % coef[i, j] for j in top)})
        print("  %-30s %s" % (c, toks), flush=True)
    top_csv = os.path.join(args.out, "e47_word_top_features_v3.csv")
    pd.DataFrame(feat_rows).to_csv(top_csv, index=False)

    # ---------------- similarities (exact) ----------------
    Xtr_s, Xte_s = Xs[tr_s], Xs[te_s]
    mx_img = np.empty(len(y_te), dtype=np.float32)
    for i in range(0, len(mx_img), 512):
        mx_img[i:i + 512] = (Xte_s[i:i + 512] @ Xtr_s.T).max(1)

    print("\n[e47] exact word-TF-IDF caption cosine test->train (v3, no SVD) ...", flush=True)
    Atr_w, Ate_w = Aw[tr_s].tocsr(), Aw[te_s].tocsr()
    mx_cap, nn_cap = max_sparse_cos(Ate_w, Atr_w)
    y_tr = y[tr_s]
    nn_agree = float((y_tr[nn_cap] == y_te).mean())
    print("  caption max-cos: median %.3f  p99 %.3f  max %.3f | >.95 %d  >.90 %d  >.85 %d | 1-NN agree %.3f" % (
        np.median(mx_cap), np.quantile(mx_cap, .99), mx_cap.max(),
        int((mx_cap > .95).sum()), int((mx_cap > .90).sum()), int((mx_cap > .85).sum()), nn_agree))
    print("  raw exact-dup test rows: %d | v3-cleaned exact-dup: %d" % (
        int(raw_exact.sum()), int(clean_exact.sum())))
    out["caption_sim_exact"] = {
        "median": round(float(np.median(mx_cap)), 4), "p99": round(float(np.quantile(mx_cap, .99)), 4),
        "max": round(float(mx_cap.max()), 4), "n_gt95": int((mx_cap > .95).sum()),
        "n_gt90": int((mx_cap > .90).sum()), "n_gt85": int((mx_cap > .85).sum()),
        "nn_label_agree": round(nn_agree, 4), "raw_exact_dup": int(raw_exact.sum()),
        "clean_exact_dup": int(clean_exact.sum())}

    # caption similarity bands: accuracy view
    print("\n[e47] accuracy by exact CAPTION-similarity band (v3):")
    cap_band_rows = {}
    for nm, m in (("<=0.90", mx_cap <= .90), ("0.90-0.95", (mx_cap > .90) & (mx_cap <= .95)),
                  (">0.95", mx_cap > .95)):
        if m.sum():
            r = {"n": int(m.sum()), "image": acc(P_img[m], y_te[m]),
                 "text": acc(P_txt[m], y_te[m]), "fused": acc(P_fus[m], y_te[m])}
            cap_band_rows[nm] = r
            print("  %-10s n=%5d  image %.4f  text %.4f  fused %.4f" % (
                nm, r["n"], r["image"], r["text"], r["fused"]))
    out["bands_caption_sim"] = cap_band_rows

    # ---------------- masks / full metrics ----------------
    print("\n[e47] full metrics by clean-subset mask:", flush=True)
    masks = [
        ("FULL", np.ones(len(y_te), dtype=bool)),
        ("IMG<=0.95", mx_img <= .95),
        ("IMG<=0.90", mx_img <= .90),
        ("CAP<=0.95", mx_cap <= .95),
        ("CAP<=0.90", mx_cap <= .90),
        ("CLEAN(img<=.90 & cap<=.90)", (mx_img <= .90) & (mx_cap <= .90)),
        ("CLEAN_no_raw_dup", (mx_img <= .90) & (mx_cap <= .90) & (~raw_exact)),
    ]
    mask_rows = {}
    for name, m in masks:
        mask_rows[name] = show_mask(name, m, P_img, P_txt, P_fus, y_te)
    out["masks"] = mask_rows

    # ---------------- per-source ----------------
    print("\n[e47] accuracy by source, FULL (n>=100):")
    src_full = {}
    for s in sorted(set(src_te)):
        m = src_te == s
        if m.sum() >= 100:
            r = {"n": int(m.sum()), "image": acc(P_img[m], y_te[m]),
                 "text": acc(P_txt[m], y_te[m]), "fused": acc(P_fus[m], y_te[m])}
            src_full[str(s)] = r
            print("  %-22s n=%5d  image %.4f  text %.4f  fused %.4f" % (
                s, r["n"], r["image"], r["text"], r["fused"]))
    out["by_source_full"] = src_full

    clean_m = (mx_img <= .90) & (mx_cap <= .90)
    print("\n[e47] accuracy by source, CLEAN(img<=.90 & cap<=.90) (n>=30):")
    src_clean = {}
    for s in sorted(set(src_te)):
        m = (src_te == s) & clean_m
        if m.sum() >= 30:
            r = {"n": int(m.sum()), "image": acc(P_img[m], y_te[m]),
                 "text": acc(P_txt[m], y_te[m]), "fused": acc(P_fus[m], y_te[m])}
            src_clean[str(s)] = r
            print("  %-22s n=%5d  image %.4f  text %.4f  fused %.4f" % (
                s, r["n"], r["image"], r["text"], r["fused"]))
    out["by_source_clean"] = src_clean

    out["top_features_csv"] = top_csv
    out_path = os.path.join(args.out, "e47_deleak_v3_dedup.json")
    json.dump(out, open(out_path, "w"), indent=2)
    print("\n[e47] wrote %s and %s" % (out_path, top_csv))


if __name__ == "__main__":
    main()
