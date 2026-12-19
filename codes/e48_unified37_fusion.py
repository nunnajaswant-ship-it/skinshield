"""E48 - ONE unified 37-class multimodal model: image + symptoms + metadata + descriptors.

Single multinomial logistic head on frozen DermLIP cls12 image features (512-d)
plus structured one-hot clinical tokens:
  - 6 PAD-UFES symptom flags: itch, grew, hurt, changed, bleed, elevation
  - metadata tokens shared across sources: age bin, sex, body-site bucket,
    Fitzpatrick type, and PAD diameter bin
  - morphology descriptors from DermaCon-IN (all 47 annotated terms; top-15 /
    top-25 MI checklists also saved for the UI and reporting)

Training sources (same v3 37-class label space):
  - Derm1M sealed train (image only, 37 classes), weight 1
  - DermaCon-IN official train (image + metadata + descriptors, mapped classes),
    full rows weight 5 + image-only fallback copy weight 1
  - DERM12345 official train (image only, mapped classes), weight 1
  - PAD-UFES-20 mapped rows (image + symptoms + metadata, 5 classes),
    full rows weight 5 + image-only fallback copy weight 1
  PAD is evaluated by patient-grouped 5-fold OOF; the final model trains on all
  PAD rows. DermaCon-IN official test, Derm1M sealed test and MILK locked test
  are evaluated after the final fit.

This is a NEW unified model, not the old image-only head37.npz. It is a
linear late-fusion head, so it keeps the validated DermLIP image encoder and
learns structured-token weights jointly across all sources.

Outputs in --out:
  unified37.npz          W_img (37x512), W_text (37xV), b, classes, vocab, top15, top25
  unified37_report.json  full metrics, ablations and supervision coverage
  unified37_schema.json  token rules / deployment notes
"""
import argparse
import json
import os
import re
import sys

import numpy as np
import pandas as pd
from scipy import sparse
from sklearn.feature_extraction import DictVectorizer
from sklearn.feature_selection import mutual_info_classif
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold

PAD_MAP = {"BCC": "basal cell carcinoma", "SCC": "squamous cell carcinoma",
           "MEL": "melanoma", "NEV": "nevus", "SEK": "seborrheic keratosis"}
SYMPTOMS = ["itch", "grew", "hurt", "changed", "bleed", "elevation"]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def clean_ws(x):
    """Return a trimmed, single-spaced string, or '' for missing values."""
    if x is None:
        return ""
    try:
        if pd.isna(x):
            return ""
    except Exception:
        pass
    s = " ".join(str(x).strip().split())
    if s.lower() in ("", "nan", "none", "na", "n/a", "unk", "unknown"):
        return ""
    return s


def truthy(x):
    return clean_ws(x).lower() in ("1", "1.0", "yes", "y", "true", "sim")


def norm_sex(x):
    s = clean_ws(x).lower()
    if not s:
        return None
    if s in ("f", "female") or "female" in s:
        return "female"
    if s in ("m", "male") or "male" in s or "masc" in s:
        return "male"
    return "other"


def norm_fst(x):
    s = clean_ws(x).upper()
    if not s:
        return None
    s = s.replace("FITZPATRICK", "").replace("SKIN", "").replace("TYPE", "").strip()
    m = {"1": "I", "2": "II", "3": "III", "4": "IV", "5": "V", "6": "VI"}
    if s in m:
        return m[s]
    for r in ("VI", "V", "IV", "III", "II", "I"):
        if s == r or s.startswith(r + " ") or s.endswith(" " + r):
            return r
    mm = re.search(r"\b([1-6])\b", s)
    return m.get(mm.group(1)) if mm else None


def age_bin(x):
    s = clean_ws(x)
    mm = re.search(r"\d+(?:\.\d+)?", s)
    if not mm:
        return None
    a = float(mm.group(0))
    if a < 30:
        return "<30"
    if a < 45:
        return "30-44"
    if a < 60:
        return "45-59"
    if a < 75:
        return "60-74"
    return "75+"


def diam_bin(x):
    s = clean_ws(x)
    mm = re.search(r"\d+(?:\.\d+)?", s)
    if not mm:
        return None
    d = float(mm.group(0))
    if d < 5:
        return "<5"
    if d < 10:
        return "5-9"
    if d < 15:
        return "10-14"
    if d < 20:
        return "15-19"
    return ">=20"


def norm_sites(x):
    s = clean_ws(x).lower()
    if not s:
        return []
    parts = [p.strip() for p in re.split(r"[,;/]", s) if p.strip()] or [s]
    out = set()
    for p in parts:
        if "scalp" in p:
            out.add("scalp")
        elif "nail" in p or "subungual" in p:
            out.add("nail")
        elif any(k in p for k in ("genital", "groin", "penis", "scrotum", "vulva", "perineum")):
            out.add("genital")
        elif any(k in p for k in ("hand", "finger", "palm", "wrist")):
            out.add("hand")
        elif any(k in p for k in ("foot", "feet", "sole", "toe", "ankle")):
            out.add("foot")
        elif any(k in p for k in ("upper limb", "upper extremity", "upper arm", "forearm", "arm", "elbow")):
            out.add("upper_limb")
        elif any(k in p for k in ("lower limb", "lower extremity", "lower leg", "leg", "thigh", "knee", "calf", "shin")):
            out.add("lower_limb")
        elif any(k in p for k in ("face", "forehead", "cheek", "nose", "lip", "ear", "chin", "head", "perioral", "temple")):
            out.add("face")
        elif "neck" in p:
            out.add("neck")
        elif any(k in p for k in ("chest", "back", "abdomen", "trunk", "torso", "breast", "flank", "buttock")):
            out.add("trunk")
        else:
            out.add("other")
    return sorted(out)


def meta_tokens(age, sex, site, fst, diam=None):
    t = {}
    a = age_bin(age)
    if a:
        t["age_bin=" + a] = 1.0
    sx = norm_sex(sex)
    if sx:
        t["sex=" + sx] = 1.0
    for s in norm_sites(site):
        t["site=" + s] = 1.0
    f = norm_fst(fst)
    if f:
        t["fst=" + f] = 1.0
    if diam is not None:
        d = diam_bin(diam)
        if d:
            t["diam_bin=" + d] = 1.0
    return t


def split_desc(x):
    s = clean_ws(x)
    if not s:
        return []
    return [p.strip() for p in s.split(",") if p.strip()]


def dermacon_tokens(row, allowed=None):
    t = meta_tokens(row.get("Age", ""), row.get("Sex", ""),
                    row.get("Body_part", ""), row.get("Fitzpatrick", ""))
    for p in split_desc(row.get("Descriptors", "")):
        if allowed is None or p in allowed:
            t["desc=" + p] = 1.0
    return t


def pad_tokens(row):
    t = {}
    for s in SYMPTOMS:
        if truthy(row.get(s, "")):
            t["sx=" + s] = 1.0
    t.update(meta_tokens(row.get("age", ""), row.get("gender", ""),
                         row.get("region", ""), row.get("fitspatrick", ""),
                         row.get("diameter_1", "")))
    return t


def without_prefix(tokens, prefixes):
    return {k: v for k, v in tokens.items()
            if not any(k.startswith(p) for p in prefixes)}


def topk(S, y, ks=(1, 3, 5)):
    order = np.argsort(-S, axis=1)
    return {"top%d" % k: round(float(np.any(order[:, :k] == y[:, None], axis=1).mean()), 4)
            for k in ks}


def metrics(S, y, subset_idx=None):
    if subset_idx is not None:
        cols = np.asarray(subset_idx)
        remap = {int(c): j for j, c in enumerate(cols)}
        m = np.array([int(v) in remap for v in y], dtype=bool)
        y = np.array([remap[int(v)] for v in y[m]])
        S = S[m][:, cols]
    p = S.argmax(1)
    return {"n": int(len(y)), **topk(S, y),
            "acc": round(float(accuracy_score(y, p)), 4),
            "bal": round(float(balanced_accuracy_score(y, p)), 4),
            "f1": round(float(f1_score(y, p, average="macro", zero_division=0)), 4)}


def decision(clf, Ximg, Xtok):
    X = sparse.hstack([sparse.csr_matrix(Ximg), Xtok]).tocsr()
    return np.asarray(clf.decision_function(X), dtype=np.float32)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--dermacon", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--skinmeta", default=r"E:\SkinShield\datasets\DermaCon-IN\METADATA\Skin_Metadata-1.csv")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--padmeta", default=r"E:\SkinShield\datasets\PAD-UFES-20\padufes_meta.csv")
    ap.add_argument("--padcache", default=r"E:\SkinShield\padufes\padufes_cls12.npy")
    ap.add_argument("--out", default=r"E:\SkinShield\unified37")
    ap.add_argument("--C", type=float, default=3.0)
    ap.add_argument("--max-iter", type=int, default=3000)
    ap.add_argument("--pad-folds", type=int, default=5)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3

    # ---------------- in-domain Derm1M ----------------
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    K = len(classes)
    assert K == 37, K
    y1 = np.array([c2i[c] for c in y3[tr]])
    X1 = X[tr]
    Xte = X[te]
    yte = np.array([c2i[c] for c in y3[te]])

    # ---------------- DermaCon-IN ----------------
    od = pd.read_csv(os.path.join(args.dermacon, "dermacon_order.csv"))
    Fd_all = l2(np.load(os.path.join(args.dermacon, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.dermacon, "dermacon_v2.csv"), low_memory=False)
    derm = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"),
                    on="Image_name", how="left")
    raw = pd.read_csv(args.skinmeta, low_memory=False)
    keep_meta = [c for c in ("Image_name", "Age", "Sex", "Body_part", "Fitzpatrick",
                             "Monk_skin_tone", "Descriptors") if c in raw.columns]
    raw = raw[keep_meta].drop_duplicates("Image_name")
    derm = derm.merge(raw, on="Image_name", how="left")
    derm["v3"] = derm["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    dvalid = derm["v3"].isin(classes).values
    derm = derm[dvalid].reset_index(drop=True)
    Fd = Fd_all[dvalid]
    dc_tr = derm["split"].astype(str).eq("train").values
    dc_te = derm["split"].astype(str).eq("test").values

    # Descriptor list + MI ranking on DermaCon shared-19 train rows
    all_desc = sorted({p for s in derm["Descriptors"].astype(str) for p in split_desc(s)})
    all_desc_set = set(all_desc)

    def desc_dict(s):
        return {("desc=" + p): 1.0 for p in split_desc(s) if p}

    dv = DictVectorizer(sparse=True)
    Dall = dv.fit_transform([desc_dict(s) for s in derm["Descriptors"].astype(str)])
    vc = derm["v3"].value_counts()
    shared = sorted(vc[vc >= 15].index)
    shared_tr_mask = dc_tr & derm["v3"].isin(shared).values
    y_sh_tr = np.array([c2i[c] for c in derm.loc[shared_tr_mask, "v3"]])
    Dbin = (Dall[shared_tr_mask] > 0).astype(np.int8).toarray()
    mi = mutual_info_classif(Dbin, y_sh_tr, discrete_features=True, random_state=0)
    desc_names = np.array([x.split("=", 1)[1] for x in dv.get_feature_names_out()])
    order = np.argsort(-mi)
    top15 = list(desc_names[order[:15]])
    top25 = list(desc_names[order[:25]])
    top15_set, top25_set = set(top15), set(top25)
    print("[e48] all descriptors: %d | shared classes: %d | shared train rows: %d" % (
        len(all_desc), len(shared), int(shared_tr_mask.sum())), flush=True)
    print("[e48] top15 MI descriptors:", ", ".join(top15), flush=True)
    print("[e48] top25 MI descriptors:", ", ".join(top25), flush=True)

    dc_records = derm.to_dict(orient="records")
    dc_tokens_all = [dermacon_tokens(r, allowed=all_desc_set) for r in dc_records]
    dc_tokens_top15 = [dermacon_tokens(r, allowed=top15_set) for r in dc_records]
    dc_tokens_top25 = [dermacon_tokens(r, allowed=top25_set) for r in dc_records]
    dc_y = np.array([c2i[c] for c in derm["v3"]])
    y_dc_tr = dc_y[dc_tr]
    y_dc_te = dc_y[dc_te]

    # ---------------- DERM12345 ----------------
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = do["split"].astype(str).eq("train").values & do["v2"].isin(classes).values
    Xde = Fde[mde]
    yde = np.array([c2i[c] for c in do.loc[mde, "v2"]])

    # ---------------- PAD-UFES ----------------
    md = pd.read_csv(args.padmeta, low_memory=False)
    md["v3"] = md["diagnostic"].astype(str).map(PAD_MAP)
    mask5 = md["v3"].notna().values
    pad = md[mask5].reset_index(drop=True)
    Fpad = l2(np.load(args.padcache).astype(np.float32))[mask5]
    ypad = np.array([c2i[c] for c in pad["v3"]])
    groups = pad["patient_id"].astype(str).values
    pad_tok_list = [pad_tokens(r) for r in pad.to_dict(orient="records")]
    pad_classes = sorted(set(pad["v3"]))
    pad_idx = [c2i[c] for c in pad_classes]

    # ---------------- token vocabulary (all descriptors) ----------------
    vec = DictVectorizer(sparse=True)
    all_tokens = list(dc_tokens_all) + list(pad_tok_list)
    vec.fit(all_tokens)
    vocab = np.asarray(vec.get_feature_names_out(), dtype=str)
    V = len(vocab)
    print("[e48] text token vocab: %d | DermaCon rows %d | PAD rows %d" % (
        V, len(derm), len(pad)), flush=True)

    def tok_mat(tokens):
        if not tokens:
            return sparse.csr_matrix((0, V))
        return vec.transform(tokens).tocsr()

    Tok_dc_all = tok_mat(dc_tokens_all)
    Tok_dc_top15 = tok_mat(dc_tokens_top15)
    Tok_dc_top25 = tok_mat(dc_tokens_top25)
    Tok_pad_all = tok_mat(pad_tok_list)

    # ---------------- model builder ----------------
    def fit_model(pad_train_idx):
        img_parts = [X1, Fd[dc_tr], Xde, Fpad[pad_train_idx]]
        tok_parts = [sparse.csr_matrix((len(X1), V)), Tok_dc_all[dc_tr],
                     sparse.csr_matrix((len(Xde), V)), Tok_pad_all[pad_train_idx]]
        y_parts = [y1, y_dc_tr, yde, ypad[pad_train_idx]]
        w_parts = [np.ones(len(X1), np.float32),
                   np.full(len(y_dc_tr), 5.0, np.float32),
                   np.ones(len(Xde), np.float32),
                   np.full(len(pad_train_idx), 5.0, np.float32)]
        # masked image-only fallback copies: same image + label, zero tokens
        img_parts += [Fd[dc_tr], Fpad[pad_train_idx]]
        tok_parts += [sparse.csr_matrix((int(dc_tr.sum()), V)),
                      sparse.csr_matrix((len(pad_train_idx), V))]
        y_parts += [y_dc_tr, ypad[pad_train_idx]]
        w_parts += [np.ones(len(y_dc_tr), np.float32),
                    np.ones(len(pad_train_idx), np.float32)]

        Ximg = np.vstack(img_parts).astype(np.float32)
        Xtok = sparse.vstack(tok_parts).tocsr()
        y = np.concatenate(y_parts)
        w = np.concatenate(w_parts)
        Xall = sparse.hstack([sparse.csr_matrix(Ximg), Xtok]).tocsr()
        print("[e48] fit rows=%d dim=%d pad_rows=%d train=%d" % (
            len(y), Xall.shape[1], len(pad_train_idx), int(tr.sum())), flush=True)
        clf = LogisticRegression(C=args.C, class_weight="balanced",
                                 max_iter=args.max_iter, solver="lbfgs")
        clf.fit(Xall, y, sample_weight=w)
        return clf

    def img_scores(clf, img):
        return (np.asarray(img, dtype=np.float32) @ clf.coef_[:, :512].T
                + clf.intercept_).astype(np.float32)

    def text_scores_only(clf, Xtok):
        return (Xtok @ clf.coef_[:, 512:].T + clf.intercept_).astype(np.float32)

    report = {
        "model": "E48 unified37 single multinomial LR: image + symptoms + metadata + descriptors",
        "C": args.C,
        "weights": {"derm1m": 1.0, "dermacon_full": 5.0, "dermacon_blank": 1.0,
                    "derm12345": 1.0, "pad_full": 5.0, "pad_blank": 1.0},
        "classes": classes, "top15": top15, "top25": top25, "all_descriptors": all_desc,
        "coverage": {
            "n_derm1m_train": int(tr.sum()),
            "n_dermacon_train": int(dc_tr.sum()),
            "n_dermacon_test": int(dc_te.sum()),
            "n_derm12345_train": int(mde.sum()),
            "n_pad_rows": int(len(pad)),
            "n_tokens": int(V),
            "dermacon_classes_train": sorted(derm.loc[dc_tr, "v3"].unique()),
            "dermacon_test_classes": sorted(derm.loc[dc_te, "v3"].unique()),
            "pad_classes": pad_classes,
            "shared19": shared,
            "classes_with_descriptor_supervision": sorted(derm.loc[dc_tr, "v3"].unique()),
            "classes_with_symptom_supervision": pad_classes,
            "classes_with_metadata_supervision": sorted(
                set(derm.loc[dc_tr, "v3"]) | set(pad["v3"])),
        },
    }
    report["coverage"]["classes_without_any_structured_supervision"] = sorted(
        set(classes) - set(report["coverage"]["classes_with_metadata_supervision"]))

    # ---------------- PAD patient-grouped OOF ----------------
    S_pad_full = np.zeros((len(pad), K), np.float32)
    S_pad_img = np.zeros((len(pad), K), np.float32)
    S_pad_nosx = np.zeros((len(pad), K), np.float32)
    folds = list(StratifiedGroupKFold(n_splits=args.pad_folds, shuffle=True,
                                      random_state=42).split(np.zeros(len(ypad)), ypad, groups))
    for fi, (a, b) in enumerate(folds):
        print("[e48] PAD fold %d/%d: train %d val %d" % (
            fi + 1, len(folds), len(a), len(b)), flush=True)
        clf = fit_model(a)
        im = Fpad[b]
        tok_full = [pad_tok_list[i] for i in b]
        tok_nosx = [without_prefix(t, ("sx=",)) for t in tok_full]
        S_pad_full[b] = decision(clf, im, tok_mat(tok_full))
        S_pad_img[b] = img_scores(clf, im)
        S_pad_nosx[b] = decision(clf, im, tok_mat(tok_nosx))

    report["pad_oof_5class"] = {
        "full": metrics(S_pad_full, ypad, pad_idx),
        "image_only": metrics(S_pad_img, ypad, pad_idx),
        "no_symptoms": metrics(S_pad_nosx, ypad, pad_idx),
    }
    report["pad_oof_37class"] = {
        "full": metrics(S_pad_full, ypad),
        "image_only": metrics(S_pad_img, ypad),
        "no_symptoms": metrics(S_pad_nosx, ypad),
    }

    # ---------------- final model: all sources, all PAD rows ----------------
    print("[e48] fitting FINAL unified37 on all sources ...", flush=True)
    final = fit_model(np.arange(len(pad)))
    assert list(final.classes_) == list(range(K)), final.classes_[:5]
    W_img = final.coef_[:, :512].astype(np.float32)
    W_text = final.coef_[:, 512:].astype(np.float32)
    b = final.intercept_.astype(np.float32)

    # DermaCon official test ablations (same trained head, mask token groups)
    te_pos = np.where(dc_te)[0]
    tok_te_full = [dc_tokens_all[i] for i in te_pos]
    tok_te_top15 = [dc_tokens_top15[i] for i in te_pos]
    tok_te_top25 = [dc_tokens_top25[i] for i in te_pos]
    tok_te_meta = [without_prefix(t, ("desc=",)) for t in tok_te_full]
    S_dc_full = decision(final, Fd[dc_te], Tok_dc_all[dc_te])
    S_dc_top15 = decision(final, Fd[dc_te], Tok_dc_top15[dc_te])
    S_dc_top25 = decision(final, Fd[dc_te], Tok_dc_top25[dc_te])
    S_dc_meta = decision(final, Fd[dc_te], tok_mat(tok_te_meta))
    S_dc_img = img_scores(final, Fd[dc_te])
    shared_idx = [c2i[c] for c in shared]
    report["dermacon_test"] = {
        "all_mapped_full": metrics(S_dc_full, y_dc_te),
        "shared19_full_all47": metrics(S_dc_full, y_dc_te, shared_idx),
        "shared19_meta_top25": metrics(S_dc_top25, y_dc_te, shared_idx),
        "shared19_meta_top15": metrics(S_dc_top15, y_dc_te, shared_idx),
        "shared19_meta_only": metrics(S_dc_meta, y_dc_te, shared_idx),
        "shared19_image_only": metrics(S_dc_img, y_dc_te, shared_idx),
        "shared_classes": shared,
    }

    # MILK locked test: image-only fallback
    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    y_m = np.array([c2i[c] for c in mo["ours"]])
    S_m = img_scores(final, Fm)
    report["milk_image_only"] = metrics(S_m, y_m)

    # In-domain Derm1M sealed test: image-only fallback (full and dedup > 0.95)
    S_in = img_scores(final, Xte)
    report["indomain_image_only"] = {"full": metrics(S_in, yte)}
    Xtr_for_dedup = X[tr]
    mx = np.empty(len(Xte), np.float32)
    for i in range(0, len(mx), 512):
        mx[i:i + 512] = (Xte[i:i + 512] @ Xtr_for_dedup.T).max(1)
    dedup = mx <= 0.95
    report["indomain_image_only"]["dedup95"] = metrics(S_in[dedup], yte[dedup])
    report["indomain_image_only"]["n_dedup95"] = int(dedup.sum())

    np.savez_compressed(
        os.path.join(args.out, "unified37.npz"),
        W_img=W_img, W_text=W_text, b=b,
        classes=np.asarray(classes, dtype=str), vocab=np.asarray(vocab, dtype=str),
        top15=np.asarray(top15, dtype=str), top25=np.asarray(top25, dtype=str),
        all_descriptors=np.asarray(all_desc, dtype=str),
        meta_json=np.array(json.dumps({
            "model": "E48_unified37", "C": args.C,
            "image_dim": 512, "n_classes": K, "n_tokens": V,
            "has_symptoms": True, "has_metadata": True, "has_descriptors": True,
            "descriptor_mode": "all47_with_top15_top25_checklists",
        })),
    )
    schema = {
        "model": "E48_unified37",
        "description": "One 37-class multinomial logistic head over frozen DermLIP cls12 image features + structured tokens (symptoms + metadata + descriptors).",
        "image_features": "L2-normalized 512-d DermLIP cls12_proj",
        "score_equation": "scores = image_l2 @ W_img.T + W_text[:, active_token_cols].sum(axis=1) + b",
        "tokens": {
            "symptoms": ["sx=" + s for s in SYMPTOMS],
            "metadata": ["age_bin=<30|30-44|45-59|60-74|75+", "sex=female|male|other",
                         "site=scalp|nail|genital|hand|foot|upper_limb|lower_limb|face|neck|trunk|other",
                         "fst=I|II|III|IV|V|VI", "diam_bin=<5|5-9|10-14|15-19|>=20"],
            "descriptors": "desc=<DermaCon-IN descriptor>",
        },
        "important_limits": [
            "Symptom tokens are supervised only by PAD-UFES-20 (5 classes: basal cell carcinoma, squamous cell carcinoma, melanoma, nevus, seborrheic keratosis).",
            "Descriptor tokens are supervised only by DermaCon-IN training rows; top-15/top-25 are MI-selected on DermaCon shared-19 train; all annotated descriptors are included in the model.",
            "Classes outside DermaCon and PAD have image-only supervision; structured tokens can shift them toward supervised classes. Evaluate before clinical use.",
            "This is a new unified research model. It is not the old 37-class image-only head37.npz and it is not a clinically validated diagnostic device.",
        ],
        "classes": classes,
        "top15": top15,
        "top25": top25,
        "all_descriptors": all_desc,
    }
    json.dump(schema, open(os.path.join(args.out, "unified37_schema.json"), "w"), indent=2)
    json.dump(report, open(os.path.join(args.out, "unified37_report.json"), "w"), indent=2)

    print("\n================ E48 UNIFIED37 REPORT ================")
    for k in ("coverage", "pad_oof_5class", "pad_oof_37class",
              "dermacon_test", "milk_image_only", "indomain_image_only"):
        print("\n--", k)
        print(json.dumps(report[k], indent=2))
    print("\n[e48] wrote", os.path.join(args.out, "unified37.npz"))
    print("[e48] wrote", os.path.join(args.out, "unified37_report.json"))
    print("[e48] wrote", os.path.join(args.out, "unified37_schema.json"))


if __name__ == "__main__":
    main()
