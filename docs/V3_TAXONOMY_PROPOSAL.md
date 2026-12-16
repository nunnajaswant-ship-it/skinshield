# Taxonomy v3 proposal (from the label audit + external evidence)

Prepared 16 Dec 2026. Status: **proposal - pending owner sign-off**.
Code: `codes/labels_v3.py` (`map_label`, `status_of`). v2 (`labels_v2.py`) remains the
default for reproducing E0-E20 results.

## What changes vs v2 (38 classes)

1. **MERGE - tinea corporis -> tinea** (label space 38 -> 37).
   Evidence: tinea (893) and tinea corporis (323) trade 168 + 50 errors on DermaCon-IN;
   merging them gave +4.7 pp accuracy on the DermaCon OOF (0.585 -> 0.632), balanced and
   macro-F1 unchanged (E16). Tinea corporis is a subtype of tinea - a hierarchical duplicate.
2. **QUARANTINE - exclude from headline metrics until relabelled/sourced:**
   syphilis (audit strict agreement 0.075; 3 clean images in DermaCon-IN),
   cellulitis (0.300; 1 image), neurofibromatosis (0.450; 0 images).
   Mapping kept; not dropped from the label space. Quarantine means: do not let these
   classes distort the reported 37-class metric.
3. **REBUILD - clean training data exists (DermaCon-IN / DERM12345), Derm1M labels noisy**
   (or clean ceiling far above current recall):
   tinea (after merge), dermatitis / eczema, psoriasis, lichen planus, scabies,
   seborrheic keratosis, squamous cell carcinoma, hemangioma, warts, urticaria,
   lupus erythematosus, melanoma.
4. **WATCH - small clean support or low ceiling, keep but monitor:**
   scar, impetigo, vasculitis, drug eruption, folliculitis.
5. **KEEP - 17 classes:** alopecia, nevus, dermatofibroma, molluscum contagiosum,
   herpes zoster, basal cell carcinoma, ichthyosis, lentigo, herpes simplex virus,
   epidermolysis bullosa, pityriasis rosea, vitiligo, acne, rosacea, erythema multiforme,
   bullous disease, kaposi sarcoma.

After the merge + quarantine: **37-class label space, 34-class active core** (37 - 3
quarantined). Clean-data sources for REBUILD classes:

| class | audit strict | external recall vs ceiling | DermaCon-IN clean n | DERM12345 clean n |
|---|---|---|---|---|
| tinea (incl. corporis) | 0.125 / 0.325 | 0.158 vs 0.488; 0.251 vs 0.573 | 1,216 | 0 |
| dermatitis / eczema | 0.388 | 0.135 vs 0.331 | 709 | 0 |
| psoriasis | 0.475 | 0.242 vs 0.577 | 227 | 0 |
| lichen planus | 0.350 | 0.659 vs 0.505 (false-positive sink) | 91 | 0 |
| scabies | 0.300 | 0.448 vs 0.691 | 259 | 0 |
| seborrheic keratosis | 0.312 | MILK 0.000 vs 0.459 | 7 | 607 |
| squamous cell carcinoma | 0.325 | MILK 0.532 vs 0.664 | 5 | 303 |
| hemangioma | 0.450 | MILK 0.353 vs 0.853 | 19 | 166 |
| warts | 0.350 | 0.385 vs 0.615 | 39 | 0 |
| urticaria | 0.450 | 0.519 vs 0.654 | 52 | 0 |
| lupus erythematosus | 0.425 | not externally testable | 13 | 0 |
| melanoma | 0.850 | MILK 0.342 vs 0.573 | 2 | 400 |

## Why audit alone does not decide

- **alopecia** audit 0.425 but external recall 0.898 (ceiling 0.984) -> KEEP.
- **scar** audit 0.225 but DermaCon recall 0.870 (ceiling 0.739) -> WATCH (it still acts
  as a false-positive sink in the Derm1M-only probe; monitor precision).
- **melanoma** has the best audit agreement (0.850) yet fails externally (0.342 vs 0.573)
  -> feature-ceiling problem, not label noise -> REBUILD with clean data.

## Expected effect (before rerunning)

- The merge alone: +4.7 pp accuracy on DermaCon 19-class OOF; balanced/F1 flat (E16).
- The full v3 needs a rerun to report numbers; the v2 numbers stay the reference until then.
- Quarantined classes are still predicted by the 37-class model but should be reported
  separately (small support / unusable labels).
