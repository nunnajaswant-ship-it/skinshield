"""E38 - PAD-UFES-20 symptom / structured-clinical baseline (5 v3 classes, patient-grouped CV).

Data: E:/SkinShield/datasets/PAD-UFES-20/padufes_meta.csv (E37: 2,298 images, 1,373 patients,
1,641 lesions). Map diagnostics -> v3:
  BCC -> basal cell carcinoma, SCC -> squamous cell carcinoma, MEL -> melanoma,
  NEV -> nevus, SEK -> seborrheic keratosis; ACK dropped (not in v3). Expected n = 1,568.

Feature sets (binarised tokens via DictVectorizer, missing -> "UNK"):
  A  symptoms only: itch, grew, hurt, changed, bleed, elevation
  B  A + age decade, gender, fitspatrick, region, diameter_1 bin, diameter_2 bin
  C  B + history/context: smoke, drink, skin_cancer_history, cancer_history,
     has_piped_water, has_sewage_system, background_father, background_mother, pesticide
Model: LogisticRegression(C=1.0, class_weight=balanced); StratifiedGroupKFold(5, seed 42)
grouped by patient_id. Reports OOF accuracy / balanced / macro-F1 / per-class recall.

    python e38_padufes_symptom.py
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
from sklearn.feature_extraction import DictVectorizer
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import StratifiedGroupKFold


MAP = {"BCC": "basal cell carcinoma", "SCC": "squamous cell carcinoma", "MEL": "melanoma",
       "NEV": "nevus", "SEK": "seborrheic keratosis"}

SYMPTOMS = ["itch", "grew", "hurt", "changed", "bleed", "elevation"]
DEMO = ["gender", "fitspatrick", "region", "age_bin", "d1_bin", "d2_bin"]
HISTORY = ["smoke", "drink", "skin_cancer_history", "cancer_history", "has_piped_water",
           "has_sewage_system", "background_father", "background_mother", "pesticide"]


def clean_val(x):
    if x is None:
        return "UNK"
    s = str(x).strip()
    if s == "" or s.lower() in ("nan", "none", "na"):
        return "UNK"
    return s


def age_bin(x):
    try:
        a = float(x)
    except Exception:
        return "UNK"
    if np.isnan(a):
        return "UNK"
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
    try:
        d = float(x)
    except Exception:
        return "UNK"
    if np.isnan(d):
        return "UNK"
    if d < 5:
        return "<5"
    if d < 10:
        return "5-9"
    if d < 15:
        return "10-14"
    if d < 20:
        return "15-19"
    return ">=20"


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--meta", default=r"E:\SkinShield\datasets\PAD-UFES-20\padufes_meta.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\padufes")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    md = pd.read_csv(args.meta, low_memory=False)
    md["v3"] = md["diagnostic"].astype(str).map(MAP)
    print("[e38] all rows %d; classes: %s" % (len(md), md["diagnostic"].value_counts().to_dict()))
    d = md[md["v3"].notna()].reset_index(drop=True)
    print("[e38] 5-class subset %d images, %d patients, %d lesions" % (
        len(d), d["patient_id"].nunique(), d["lesion_id"].nunique()))
    print("[e38] class counts:", d["v3"].value_counts().to_dict())

    # derived fields
    d["age_bin"] = d["age"].map(age_bin)
    d["d1_bin"] = d["diameter_1"].map(diam_bin)
    d["d2_bin"] = d["diameter_2"].map(diam_bin)

    def tokens(cols):
        out = []
        for i in range(len(d)):
            t = {}
            for c in cols:
                v = clean_val(d[c].iloc[i])
                t["%s=%s" % (c, v)] = 1.0
            out.append(t)
        return out

    sets = {"A_symptoms": SYMPTOMS,
            "B_symptoms+demo": SYMPTOMS + DEMO,
            "C_symptoms+demo+history": SYMPTOMS + DEMO + HISTORY}

    classes = sorted(d["v3"].unique())
    c2i = {c: i for i, c in enumerate(classes)}
    y = np.array([c2i[c] for c in d["v3"]])
    groups = d["patient_id"].astype(str).values
    # complete-case flag (no UNK for the DEMO fields)
    complete = np.ones(len(d), dtype=bool)
    for c in ("gender", "fitspatrick", "diameter_1", "diameter_2"):
        complete &= (d[c].map(clean_val).values != "UNK")
    print("[e38] complete-case rows for demo fields: %d / %d" % (int(complete.sum()), len(d)))
    print("[e38] majority-class baseline acc: %.4f" % (d["v3"].value_counts(normalize=True).max()))

    skf = StratifiedGroupKFold(n_splits=5, shuffle=True, random_state=42)
    folds = list(skf.split(np.zeros(len(d)), y, groups))
    out = {}
    for name, cols in sets.items():
        vec = DictVectorizer(sparse=True)
        X = vec.fit_transform(tokens(cols))
        oof = np.zeros(len(d), dtype=int)
        for a, b in folds:
            clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000)
            clf.fit(X[a], y[a])
            oof[b] = clf.predict(X[b])
        m = {"n": int(len(y)), "dim": int(X.shape[1]),
             "acc": round(float(accuracy_score(y, oof)), 4),
             "bal": round(float(balanced_accuracy_score(y, oof)), 4),
             "f1": round(float(f1_score(y, oof, average="macro", zero_division=0)), 4)}
        per = {}
        for c, i in c2i.items():
            msk = y == i
            per[c] = {"n": int(msk.sum()), "recall": round(float((oof[msk] == i).mean()), 4)}
        m["per_class_recall"] = per
        m["acc_complete_case"] = round(float(accuracy_score(y[complete], oof[complete])), 4)
        out[name] = m
        print("\n[e38] %-24s dim=%d  OOF acc %.4f  bal %.4f  F1 %.4f  (complete-case acc %.4f)" % (
            name, m["dim"], m["acc"], m["bal"], m["f1"], m["acc_complete_case"]))
        print("   per-class recall:", {c: per[c]["recall"] for c in classes})

    # top features of B for interpretation
    vec = DictVectorizer(sparse=True)
    X = vec.fit_transform(tokens(SYMPTOMS + DEMO))
    clf = LogisticRegression(C=1.0, class_weight="balanced", max_iter=3000).fit(X, y)
    names = vec.get_feature_names_out()
    print("\n[e38] top positive features per class (B):")
    for i, c in enumerate(classes):
        top = np.argsort(-clf.coef_[i])[:8]
        print("  %-24s %s" % (c, ", ".join("%s(%.2f)" % (names[j], clf.coef_[i, j]) for j in top)))

    json.dump(out, open(os.path.join(args.out, "e38_padufes_symptom.json"), "w"), indent=2)
    print("\n[e38] wrote e38_padufes_symptom.json")


if __name__ == "__main__":
    main()
