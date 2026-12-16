"""SkinShield taxonomy v3 (proposal - pending owner sign-off).

Built from the 2,000-image label audit + DermaCon-IN / MILK10k evaluations.
v2 (38 classes) -> v3 (37-class label space; 34 "active core" after quarantine):

  MERGE      tinea corporis -> tinea
             (E16: +4.7 pp accuracy on DermaCon OOF, balanced/F1 unchanged; tinea
             corporis is a subset of tinea - a hierarchical duplicate)
  QUARANTINE syphilis (.075 audit), cellulitis (.300), neurofibromatosis (.450)
             Derm1M labels unusable and no clean source (DermaCon-IN images: 3 / 1 / 0).
             Mapping is kept; exclude from headline metrics until relabelled/sourced.
  REBUILD    clean source exists (DermaCon-IN / DERM12345), Derm1M labels noisy or
             clean ceiling far above current recall:
             tinea (after merge), dermatitis / eczema, psoriasis, lichen planus,
             scabies, seborrheic keratosis, squamous cell carcinoma, hemangioma,
             skin diseases caused by warts, urticaria, lupus erythematosus, melanoma
  WATCH      small clean support or low ceiling: scar, impetigo, vasculitis,
             drug eruption, folliculitis

Everything else stays KEEP. v2 (`labels_v2.py`) remains the default for reproducing
E0-E20 results; v3 only changes label names, not images or features.

    from labels_v3 import map_label, status_of, classes_from
"""
import labels_v2 as LV2

V3_MERGE = {"tinea corporis": "tinea"}

V3_QUARANTINE = {"syphilis", "cellulitis", "neurofibromatosis"}

V3_REBUILD = {
    "tinea", "dermatitis / eczema", "psoriasis", "lichen planus", "scabies",
    "seborrheic keratosis", "squamous cell carcinoma", "hemangioma",
    "skin diseases caused by warts", "urticaria", "lupus erythematosus", "melanoma",
}

V3_WATCH = {"scar", "impetigo", "vasculitis", "drug eruption", "folliculitis"}


def map_label(condition):
    """Derm1M raw condition -> v3 class label (or None if dropped by v2)."""
    v2 = LV2.map_label(condition)
    if v2 is None:
        return None
    return V3_MERGE.get(v2, v2)


def status_of(label):
    c = V3_MERGE.get(label, label)
    if c in V3_QUARANTINE:
        return "QUARANTINE"
    if c in V3_REBUILD:
        return "REBUILD"
    if c in V3_WATCH:
        return "WATCH"
    return "KEEP"


def classes_from(labels):
    out = {map_label(c) for c in labels}
    out.discard(None)
    return sorted(out)
