"""Mapping DermaCon-IN Disease_label strings -> SkinShield v2 classes.

Conservative, per-label, exact clinical entities only:
  - journal variants of the same disease are mapped (e.g. all tinea corporis is
    tinea corporis; other tinea sites are generic 'tinea'),
  - different diseases that merely belong to the same family are left unmapped
    (e.g. lichen nitidus, pityriasis alba, seborrheic dermatitis -> dermatitis? no:
     seborrheic dermatitis is in the dermatitis/eczema family, lichen nitidus is not).

Matching is case/whitespace-insensitive.
"""
RAW_TO_V2 = {}


def _add(v2, *labels):
    for l in labels:
        RAW_TO_V2[" ".join(str(l).strip().lower().split())] = v2


_add("acne", "Acne", "Acne Conglobata", "Truncal Acne")
_add("alopecia", "Alopecia Areata", "Androgenic Alopecia", "Traction alopecia", "Ophiasis")
_add("basal cell carcinoma", "Basal Cell Carcinoma")
_add("bullous disease", "Bullous Pemphigoid")
_add("cellulitis", "Cellulitis")
_add("dermatitis / eczema",
     "Eczema", "Atopic Dermatitis", "Contact Dermatitis", "Allergic Contact Dermatitis",
     "Seborrheic Dermatitis", "Infected Eczema", "Disseminated Eczema", "Ear Eczema",
     "Dry Discoid Eczema", "Crusted eczematous dermatitis", "Chronic eczema with secondary infection",
     "Pruritic dermatitis", "Diaper Dermatitis", "Paederus dermatitis", "Pellagra dermatitis",
     "Actinic Dermatitis", "Chronic actinic dermatitis", "Photodermatitis", "Phytophotodermatitis",
     "Textile Dermatitis", "Sweat Dermatitis", "Kumkum Dermatitis",
     "Contact Dermatitis with secondary infection", "Nutritional Dermatitis",
     "Lichen Simplex Chronicus", "Lichen simplex", "Perioral dermatitis")
_add("dermatofibroma", "Dermatofibroma")
_add("drug eruption", "Fixed Drug Eruption", "Drug eruption", "Drug Rash", "Bullous Fixed Drug Eruption")
_add("epidermolysis bullosa", "Epidermolysis Bullosa", "Epidermolysis Bullosa Simplex")
_add("erythema multiforme", "Erythema multiforme")
_add("folliculitis", "Folliculitis", "Folliculitis Decalvans", "Pseudofolliculitis barbae")
_add("hemangioma", "Hemangioma", "Cherry Angioma")
_add("herpes simplex virus", "Herpes genitalis", "Herpes Labialis")
_add("herpes zoster", "Herpes Zoster")
_add("impetigo", "Impetigo")
_add("lichen planus", "Lichen Planus", "Lichen Planus pigmentosus", "Hypertrophic Lichen Planus",
     "Linear Lichen Planus", "Gutted Lichen Planus")
_add("lupus erythematosus", "Discoid Lupus Erythematosus",
     "SLE - Systemic lupus erythematosus-related syndrome")
_add("melanoma", "Melanoma")
_add("molluscum contagiosum", "Molluscum Contagiosum")
_add("nevus", "Nevocytic nevus")
_add("pityriasis rosea", "Pityriasis rosea")
_add("psoriasis", "Psoriasis", "Chronic plaque psoriasis", "Guttate Psoriasis", "Psoriasis Vulgaris",
     "Palmar psoriasis", "Pustular psoriasis", "Inverse psoriasis")
_add("rosacea", "Rosacea")
_add("scabies", "Scabies", "Scabies Infected", "Nodular Scabies", "Pustular Scabies")
_add("scar", "Scar Condition", "Hypertrophic Scar / Keloid", "Keloid")
_add("seborrheic keratosis", "Seborrheic Keratosis")
_add("skin diseases caused by warts", "Wart", "Verruca Vulgaris")
_add("squamous cell carcinoma", "Squamous Cell Carcinoma")
_add("syphilis", "Syphilis")
_add("tinea", "Tinea", "Tinea Cruris", "Tinea Faciei", "Steroid Modified Tinea", "Tinea Capitis",
     "Tinea Manuum", "Tinea pedis", "Infected Tinea",
     "Tinea Infected with secondary bacterial Infection", "Eczemated Tinea", "Kerion")
_add("tinea corporis", "Tinea Corporis")
_add("urticaria", "Urticaria")
_add("vasculitis", "Vasculitis", "Urticarial vasculitis", "Nodular vasculitis")
_add("vitiligo", "Vitiligo")


def normalize(s):
    return " ".join(str(s).strip().lower().split())


def map_label(s):
    """Return v2 class name, or None if the DermaCon-IN label is not mapped."""
    if s is None:
        return None
    return RAW_TO_V2.get(normalize(s))
