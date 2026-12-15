"""Mapping DERM12345 label codes -> SkinShield v2 classes.

DERM12345 is dermoscopy-only (12,345 images, 40 labels). Map only labels whose
clinical entity equals a v2 class; leave the rest unmapped.

  bcc                             -> basal cell carcinoma
  scc, bd (Bowen = SCC in situ)   -> squamous cell carcinoma
  mel, lm, lmm, anm, alm          -> melanoma
  sk                              -> seborrheic keratosis
  df                              -> dermatofibroma
  ha                              -> hemangioma
  nevus subtypes (16 labels)      -> nevus
  sl, ls, isl (lentigo variants)  -> lentigo
  ks                              -> kaposi sarcoma
"""
LABEL_TO_V2 = {
    "bcc": "basal cell carcinoma",
    "scc": "squamous cell carcinoma", "bd": "squamous cell carcinoma",
    "mel": "melanoma", "lm": "melanoma", "lmm": "melanoma", "anm": "melanoma", "alm": "melanoma",
    "sk": "seborrheic keratosis",
    "df": "dermatofibroma",
    "ha": "hemangioma",
    "jd": "nevus", "jb": "nevus", "cb": "nevus", "db": "nevus", "cd": "nevus",
    "ajb": "nevus", "ccb": "nevus", "ajd": "nevus", "bdb": "nevus", "cjb": "nevus",
    "mcb": "nevus", "acb": "nevus", "ccd": "nevus", "srjd": "nevus", "rd": "nevus",
    "acd": "nevus",
    "sl": "lentigo", "ls": "lentigo", "isl": "lentigo",
    "ks": "kaposi sarcoma",
}

MILK7 = ["basal cell carcinoma", "dermatofibroma", "hemangioma", "melanoma",
         "nevus", "seborrheic keratosis", "squamous cell carcinoma"]


def map_label(code):
    if code is None:
        return None
    return LABEL_TO_V2.get(str(code).strip().lower())
