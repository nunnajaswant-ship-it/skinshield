"""E36 - de-leak v2: strip class synonyms / abbreviations too, then re-score the text branch.

E35 showed the lexical text model reads real clinical vocabulary, but a large share of its
top features are residual diagnosis synonyms/abbreviations the E1 de-leak missed (bcc, scc,
bowen, shingles, hives, ringworm, pityriasis, nevi, lentigines, molluscum, kaposi,
erysipelas, pemphigus, ...), plus source is predictable from caption text (91%) and
per-source accuracy varies (youtube .85 / IIYI .87 / public .24).

This script builds de-leak v2 captions (replace class-name phrase + curated synonyms /
abbreviations per v3 class with "lesion"), then evaluates:
  - union word+char TF-IDF + LR: text-only, fused with image cls12 (full test & dedup>0.95)
  - DermLIP text tower on the v2 captions: text-only, fused
and prints the comparison with the E33/E35 v1 numbers.

    python e36_deleak_v2.py
"""
import argparse
import json
import os
import re

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import balanced_accuracy_score, f1_score

# synonyms / abbreviations / sub-type names to strip in addition to the v3 class phrase
EXTRA_SYNONYMS = {
    "acne": ["acne vulgaris", "pimples", "pimple"],
    "alopecia": ["areata", "androgenetic", "alopecia totalis", "alopecia universalis"],
    "basal cell carcinoma": ["bccs", "bcc", "basal cell", "rodent ulcer"],
    "bullous disease": ["pemphigoid", "pemphigus", "pemphigus vulgaris", "bullous pemphigoid", "bullous"],
    "cellulitis": ["erysipelas"],
    "dermatitis / eczema": ["eczema", "dermatitis", "eczematous", "atopic", "neurodermatitis",
                            "dyshidrotic", "nummular", "pompholyx", "seborrheic dermatitis",
                            "contact dermatitis", "allergic contact dermatitis", "discoid eczema"],
    "dermatofibroma": ["dermatofibrosarcoma", "dfsp", "protuberans"],
    "drug eruption": ["drug rash", "drug-induced", "drug induced", "drug-related"],
    "epidermolysis bullosa": ["epidermolysis", "bullosa", "dystrophic", "simplex", "junctional"],
    "erythema multiforme": ["stevens-johnson", "sjs", "toxic epidermal necrolysis"],
    "folliculitis": ["malassezia", "pityrosporum", "hot tub"],
    "hemangioma": ["haemangioma", "cherry angioma", "strawberry", "infantile hemangioma"],
    "herpes simplex virus": ["herpes simplex", "hsv", "herpes labialis", "herpes genitalis",
                             "cold sore", "cold sores", "herpetic", "herpes"],
    "herpes zoster": ["shingles", "zoster", "zona", "varicella zoster"],
    "ichthyosis": ["ichthyotic", "lamellar", "epidermolytic", "harlequin", "x-linked ichthyosis"],
    "impetigo": ["impetiginized", "ecthyma", "bullous impetigo"],
    "kaposi sarcoma": ["kaposi", "ks", "hhv-8", "hhv8"],
    "lentigo": ["lentigines", "lentiginosis", "solar lentigo"],
    "lichen planus": ["lichenoid", "pigmentosus", "planopilaris", "lichen"],
    "lupus erythematosus": ["lupus", "sle", "dle", "discoid", "discoid lupus", "systemic lupus"],
    "melanoma": ["mel", "melanomas", "malignant melanoma", "lentigo maligna", "superficial spreading",
                 "acral lentiginous", "amelanotic"],
    "molluscum contagiosum": ["molluscum", "mollusca"],
    "neurofibromatosis": ["neurofibroma", "neurofibromas", "nf1", "nf2", "plexiform", "au lait"],
    "nevus": ["naevus", "nevi", "naevi", "nevocellular", "melanocytic nevus", "dysplastic nevus", "nevocytic"],
    "pityriasis rosea": ["pityriasis", "herald patch", "herald"],
    "psoriasis": ["psoriatic", "psoriasiform", "guttate", "pustular psoriasis", "plaque psoriasis", "erythrodermic"],
    "rosacea": ["papulopustular", "erythematotelangiectatic", "phymatous"],
    "scabies": ["scabietic", "sarcoptes"],
    "scar": ["scars", "scarring", "scarred", "keloid", "keloids", "hypertrophic scar"],
    "seborrheic keratosis": ["seborrheic keratoses", "seborrhoeic keratosis", "seborrhoeic keratoses",
                             "seborrhoeic", "seborrheic", "keratoses", "keratosis", "isk", "sk",
                             "stucco", "dermatosis papulosa nigra", "dpn"],
    "skin diseases caused by warts": ["warts", "wart", "verruca", "verrucae", "hpv", "papillomavirus",
                                       "condyloma", "condylomata"],
    "squamous cell carcinoma": ["scc", "sccs", "bowen", "keratoacanthoma", "carcinoma"],
    "syphilis": ["syphilitic", "chancre", "chancres", "treponema", "treponemal", "vdrl", "rpr"],
    "tinea": ["ringworm", "dermatophyte", "dermatophytosis", "dermatophytes", "tinea corporis",
              "tinea cruris", "tinea capitis", "tinea faciei", "tinea manuum", "tinea pedis",
              "fungal", "antifungal"],
    "urticaria": ["hives", "wheals", "wheal", "angioedema", "urticarial"],
    "vasculitis": ["vasculitic", "leukocytoclastic", "henoch-schonlein", "henoch", "purpura", "purpuric"],
    "vitiligo": ["vitiliginous"],
}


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


_TERMS_CACHE = {}


def terms_for(cls):
    if cls not in _TERMS_CACHE:
        ts = [cls] + EXTRA_SYNONYMS.get(cls, [])
        _TERMS_CACHE[cls] = sorted({t.lower().strip() for t in ts if t and t.strip()}, key=len, reverse=True)
    return _TERMS_CACHE[cls]


def deleak_v2(text, cls):
    s = "" if pd.isna(text) else str(text)
    for term in terms_for(cls):
        s = re.sub(r"(?<!\w)" + re.escape(term) + r"(?!\w)", " lesion ", s, flags=re.I)
    s = re.sub(r"\s+", " ", s).strip()
    return s if len(s) > 3 else "skin lesion"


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
    man = man.drop_duplicates("filename")
    meta = idx[["filename"]].merge(
        man[["filename", "condition", cap_col]].rename(columns={cap_col: "_cap"}),
        on="filename", how="left")
    cond_raw = meta["condition"].astype(str).values
    lab = [LV3.map_label(c) for c in cond_raw]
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
    caps2 = [deleak_v2(meta["_cap"].iloc[i], y3[i]) for i in sel]
    print("[e36] de-leak v2 captions built for %d rows; %d contain 'lesion'" % (
        len(caps2), sum("lesion" in c for c in caps2)), flush=True)
    print("\n[e36] samples (before -> after):")
    shown = 0
    for i in range(len(sel)):
        if shown >= 8:
            break
        raw = str(meta["_cap"].iloc[sel[i]])
        if len(raw) > 60 and ("lesion" in caps2[i]):
            print("  [%s]" % y3[sel[i]])
            print("    B:", raw[:150])
            print("    A:", caps2[i][:150])
            shown += 1

    Xtr_s, Xte_s = X_s[tr_s], X_s[te_s]
    mx = np.empty(len(Xte_s), dtype=np.float32)
    for i in range(0, len(mx), 512):
        mx[i:i + 512] = (Xte_s[i:i + 512] @ Xtr_s.T).max(1)
    mask95 = mx <= 0.95

    tr_texts = [caps2[i] for i in np.where(tr_s)[0]]
    wv = TfidfVectorizer(ngram_range=(1, 2), min_df=3, max_features=60000, sublinear_tf=True)
    wv.fit(tr_texts)
    Aw = wv.transform(caps2)
    cv = TfidfVectorizer(analyzer="char_wb", ngram_range=(3, 5), min_df=2, max_features=60000, sublinear_tf=True)
    cv.fit(tr_texts)
    Ac = cv.transform(caps2)
    Au = sparse.hstack([Aw, Ac]).tocsr()

    out = {}

    def report(tag, scores):
        mf = mets_from_scores(scores, yte)
        md = mets_from_scores(scores[mask95], yte[mask95])
        print("  %-34s full top1 %.4f F1 %.4f | dedup95 top1 %.4f F1 %.4f" % (
            tag, mf["top1"], mf["f1"], md["top1"], md["f1"]), flush=True)
        return {"full": mf, "dedup95": md}

    print("\n[e36] de-leak v2 - union word+char TF-IDF + LR")
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
    clf.fit(Au[tr_s], ytr)
    out["union_text"] = report("union TF-IDF text-only", clf.predict_proba(Au[te_s]))
    F = sparse.hstack([sparse.csr_matrix(X_s), Au]).tocsr()
    cf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
    cf.fit(F[tr_s], ytr)
    out["union_fused"] = report("union TF-IDF + image", cf.predict_proba(F[te_s]))

    # DermLIP text tower on v2 captions (cached)
    path = os.path.join(args.out, "enc_dermlip_v2.npy")
    if os.path.exists(path):
        D = l2(np.load(path).astype(np.float32))
    else:
        import torch
        import open_clip
        model, _, _ = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
        model.eval()
        tok = open_clip.get_tokenizer("hf-hub:redlessone/DermLIP_ViT-B-16")
        embs = []
        with torch.no_grad():
            for i in range(0, len(caps2), 256):
                e = model.encode_text(tok(caps2[i:i + 256])).float().numpy()
                embs.append(e)
                if (i // 256) % 20 == 0:
                    print("  dermlip text v2 %d/%d" % (min(i + 256, len(caps2)), len(caps2)), flush=True)
        D = l2(np.concatenate(embs).astype(np.float32))
        np.save(path, D.astype(np.float16))
    print("\n[e36] de-leak v2 - DermLIP text tower")
    clf2 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
    clf2.fit(D[tr_s], ytr)
    out["dermlip_text"] = report("dermlip text-only", clf2.predict_proba(D[te_s]))
    Fd = l2(np.hstack([X_s, D]))
    cf2 = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced", n_jobs=-1)
    cf2.fit(Fd[tr_s], ytr)
    out["dermlip_fused"] = report("dermlip text + image", cf2.predict_proba(Fd[te_s]))

    print("\n[e36] reference v1 (E33/E35, dedup95 top1/F1): dermlip text 0.5930/0.5958, fused 0.6485/0.6553; union text 0.7687/0.7691, fused 0.8099/0.8037")
    json.dump(out, open(os.path.join(args.out, "e36_deleak_v2.json"), "w"), indent=2)
    print("\n[e36] wrote e36_deleak_v2.json")


if __name__ == "__main__":
    main()
