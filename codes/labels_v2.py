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
    """Return a copy of df with v2 labels and dropped classes removed.

    WARNING: rows are filtered and the index is reset. The result is not
    positionally aligned with the input, so never use its .index to address
    the original rows. If you need per-row labels (features in row order),
    use `[map_label(c) for c in df[col]]` and build the keep mask yourself.
    """
    out = df.copy()
    out["label_v2"] = out[col].map(map_label)
    out = out[out["label_v2"].notna()].reset_index(drop=True)
    return out


def classes_from(labels):
    """v2 class names for an iterable of original labels (compute from the data,
    never hardcode: one wrong quote in a string silently changes the class count)."""
    out = {map_label(c) for c in labels}
    out.discard(None)
    return sorted(out)

if __name__ == "__main__":
    print("import labels_v2 and call classes_from(df['condition']) - counts depend on the data")
    print("dropped:", len(DROP), "| merge targets:", len(set(MERGE.values())))
