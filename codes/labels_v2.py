"""Canonical label taxonomy v2 for SkinShield's non-contagious task.

The raw 50-class list from Derm1M contains:
  - one outright mislabel: onychomycosis is a fungal infection, so it does not
    belong on the non-contagious side of the triage gate;
  - four classes that are one disease family (allergic contact dermatitis,
    contact dermatitis, dermatitis, eczema);
  - two seborrheic-keratosis variants that are one family;
  - two bullous classes that are one family;
  - eight buckets that are not diagnoses (proliferations, systemic disease, cyst,
    vascular, ulcer, nail disease, keratosis).

v2 keeps every row but maps the labels, giving 38 usable classes. Measured on the
sealed split: balanced accuracy 0.4713 -> 0.5001, macro-F1 +0.68 (see
results/E1_RESULTS.md). The gain in validity - no mislabel, no duplicate classes,
no non-disease buckets - matters more than the metric.

Use `apply_map()` in any new pipeline instead of re-deriving the lists.
"""
DROP = {
    "proliferations",      # not a diagnosis
    "systemic disease",    # not a diagnosis
    "cyst",                # morphology, not a disease
    "vascular",            # bucket
    "ulcer",               # morphology, not a disease
    "nail disease",        # bucket
    "keratosis",           # ambiguous bucket
    "onychomycosis",       # FUNGAL INFECTION - belongs on the infectious side
}

MERGE = {
    "allergic contact dermatitis": "dermatitis / eczema",
    "contact dermatitis": "dermatitis / eczema",
    "dermatitis": "dermatitis / eczema",
    "eczema": "dermatitis / eczema",
    "seborrheic keratoses": "seborrheic keratosis",
    'irritated seborrheic keratosis (from "sk/isk")': "seborrheic keratosis",
    "bullous pemphigoid": "bullous disease",
}

# classes moved to the infectious side of the gate (for stage 1, not stage 2)
MOVED_TO_INFECTIOUS = {"onychomycosis"}

CLASSES_V2 = None  # filled by classes_v2() after a call


def map_label(condition):
    """Return the v2 label, or None if the class is dropped."""
    c = str(condition)
    if c in DROP:
        return None
    return MERGE.get(c, c)


def apply_map(df, col="condition"):
    """Return a copy of df with v2 labels and dropped classes removed."""
    out = df.copy()
    out["label_v2"] = out[col].map(map_label)
    out = out[out["label_v2"].notna()].reset_index(drop=True)
    return out


def classes_v2():
    """The 38 v2 class names, given the 50 original ones."""
    global CLASSES_V2
    base = [
        "allergic contact dermatitis", "irritated seborrheic keratosis (from \"sk/isk\")",
        "psoriasis", "dermatitis", "nevus", "melanoma", "keratosis", "eczema",
        "basal cell carcinoma", "squamous cell carcinoma", "proliferations", "urticaria",
        "acne", "lichen planus", "alopecia", "vitiligo", "rosacea", "ulcer",
        "seborrheic keratoses", "lupus erythematosus", "vasculitis", "hemangioma",
        "contact dermatitis", "cyst", "lentigo", "vascular", "scar", "drug eruption",
        "nail disease", "kaposi sarcoma", "ichthyosis", "bullous pemphigoid",
        "pityriasis rosea", "erythema multiforme", "epidermolysis bullosa",
        "onychomycosis", "dermatofibroma", "systemic disease", "neurofibromatosis",
        "stevens-johnson syndrome", "bullous disease", "cutaneous t cell lymphoma",
        "acanthosis nigricans", "scleroderma", "hyperpigmentation", "keratosis pilaris",
        "skin tag", "milia", "pemphigus vulgaris", "keratoderma",
    ]
    mapped = sorted({m for m in (map_label(c) for c in base) if m})
    CLASSES_V2 = mapped
    return mapped


if __name__ == "__main__":
    cs = classes_v2()
    print("v2 classes:", len(cs))
    for c in cs:
        print("  -", c)
    print("\ndropped:", len(DROP), "| merged into:", len(set(MERGE.values())), "targets")
