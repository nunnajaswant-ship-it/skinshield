# Per-class failure analysis: which diseases fail and why

Date: 16 Dec 2026. Sources: DermaCon-IN probe recall (E14), DermaCon-trained OOF ceiling (E15),
MILK10k 7-class probe recall (E17), within-MILK ceiling (E7), zero-shot text (E7), audit strict
agreement per class (LABEL_AUDIT), SK text check (E10). Precision/F1 per class: run `e21_failure_table.py`.

## How to read a failure

For each class compare:
- **external recall** on clean labels (DermaCon-IN 20-class probe, or MILK 7-class probe)
- **ceiling recall** for the SAME frozen features with clean training labels:
  DermaCon-trained 5-fold subject OOF (E15) / within-MILK 5-fold CV (E7)
- **audit strict agreement** of the Derm1M label for that class (2,000-image audit)

gap = ceiling - recall.
- low audit + big gap  -> Derm1M label noise in that class
- audit fine + big gap -> feature/visual ceiling (or a mimic class)
- clean support < 30   -> small-sample noise, don't over-read

## Table A - DermaCon-IN, 20 shared classes (sorted by gap)

| class | n | recall | ceiling | gap | audit | primary cause |
|---|---|---|---|---|---|---|
| psoriasis | 227 | 0.242 | 0.577 | +0.335 | 0.475 | label noise + overlap (LP, dermatitis, tinea) |
| tinea | 893 | 0.158 | 0.488 | +0.330 | 0.125 | label noise (severe) + duplicate with tinea corporis |
| tinea corporis | 323 | 0.251 | 0.573 | +0.322 | 0.325 | label noise + duplicate (merge target) |
| scabies | 259 | 0.448 | 0.691 | +0.243 | 0.300 | label noise |
| vasculitis | 17 | 0.294 | 0.529 | +0.235 | 0.475 | small n (17) |
| warts | 39 | 0.385 | 0.615 | +0.230 | 0.350 | label noise + small n (39) |
| dermatitis / eczema | 709 | 0.135 | 0.331 | +0.196 | 0.388 | label noise + merged 4-label bucket + overlap |
| folliculitis | 31 | 0.065 | 0.258 | +0.193 | 0.700 | **low feature ceiling**, small n (31) |
| nevus | 17 | 0.353 | 0.529 | +0.176 | 0.425 | small n (17); MILK nevus works (0.812) |
| acne | 292 | 0.736 | 0.901 | +0.165 | 0.625 | near ceiling (fine) |
| urticaria | 52 | 0.519 | 0.654 | +0.135 | 0.450 | mid, small |
| alopecia | 128 | 0.898 | 0.984 | +0.086 | 0.425 | fine (audit low but recall 0.90) |
| vitiligo | 601 | 0.745 | 0.787 | +0.042 | 0.625 | fine |
| epidermolysis bullosa | 19 | 0.474 | 0.474 | 0.000 | 0.600 | at ceiling, small |
| impetigo | 24 | 0.417 | 0.375 | -0.042 | 0.475 | small (24) |
| hemangioma | 19 | 0.579 | 0.526 | -0.053 | 0.450 | small (19); MILK hemangioma fails (0.353) |
| herpes zoster | 33 | 0.818 | 0.697 | -0.121 | 0.500 | fine |
| drug eruption | 23 | 0.391 | 0.261 | -0.130 | 0.500 | small (23), low ceiling |
| scar | 46 | 0.870 | 0.739 | -0.131 | 0.225 | works, but false-positive sink in Derm1M-only probe |
| lichen planus | 91 | 0.659 | 0.505 | -0.154 | 0.350 | recall fine but **false-positive sink** (absorbs 185 dermatitis, 125 tinea, 73 tinea corp, 71 psoriasis, 63 vitiligo) |

Recalls/ceilings from the Derm1M-only restricted-20 probe and E15 OOF; the combined-x5 model
changed aggregates (E16/E17) but per-class P/R/F1 must come from `e21_failure_table.py`.

## Table B - MILK10k, 7 classes (combined x5 7-class probe recall; ceiling within-MILK CV)

| class | n | recall | ceiling | gap | audit | zero-shot | primary cause |
|---|---|---|---|---|---|---|---|
| hemangioma | 34 | 0.353 | 0.853 | +0.500 | 0.450 | 0.147 | label noise + n=34 |
| seborrheic keratosis | 340 | 0.000 | 0.459 | +0.459 | 0.312 | 0.376 | **Derm1M SK label semantics** (E10: only 13% of SK rows text-SK, ISK 3%) |
| melanoma | 450 | 0.342 | 0.573 | +0.231 | 0.850 | 0.358 | **feature ceiling** (labels fine; 206/450 called nevus) |
| squamous cell carcinoma | 491 | 0.532 | 0.664 | +0.132 | 0.325 | 0.145 | moderate label noise |
| basal cell carcinoma | 2,522 | 0.724 | 0.669 | -0.055 | 0.525 | 0.779 | good |
| nevus | 746 | 0.812 | 0.664 | -0.148 | 0.425 | 0.543 | good |
| dermatofibroma | 52 | 0.865 | 0.750 | -0.115 | 0.500 | 0.827 | good, small n |

## Root-cause categories

### 1. Derm1M label noise (dominant; training labels wrong)
Audit agreement low and clean ceiling much higher than achieved: tinea, tinea corporis,
dermatitis/eczema, psoriasis, scabies, warts, SK, hemangioma. Untestable externally but
audit-very-low: syphilis (0.075), cellulitis (0.300), lupus erythematosus (0.425),
neurofibromatosis (0.450). SK is the extreme: 87% of its 3,008 training rows are not
text-consistent with SK (E10).

### 2. Taxonomy duplicates / catch-alls
- tinea <-> tinea corporis: 168 + 50 cross errors; merging gives +4.7 pp accuracy
  (balanced/F1 unchanged; E16).
- lichen planus and scar act as false-positive sinks for other classes (E14).
- dermatitis/eczema is a 4-label merged bucket that visually overlaps psoriasis / LP.

### 3. Feature/visual ceiling (labels fine, ceiling low)
- melanoma on MILK: best audit agreement (0.850) yet recall 0.342 vs ceiling 0.573,
  206/450 called nevus; needs better features/clean clinical melanoma data.
- folliculitis: audit 0.700 but ceiling only 0.258 (n=31).
- drug eruption / impetigo / EB: tiny support, ceilings ~0.26-0.47.

### 4. Small support (long tail; noisy per-class estimates)
DermaCon n<30: drug eruption 23, EB 19, hemangioma 19, nevus 17, vasculitis 17, impetigo 24;
MILK hemangioma 34, dermatofibroma 52.

## How to fix specific diseases without breaking the rest

The classifier is a linear probe; targeted class fixes are data-side and do not change the
architecture or the other classes' definitions. Acceptance rule for every change: re-score the
full DermaCon official test (shared-20 table) and MILK (7-class table); accept only if the
target class improves and the other classes do not regress (aggregate + per-class recall).

1. **Merge tinea corporis into tinea** (taxonomy; E16 measured; handles 1,216 DermaCon images).
2. **Clean data for the rebuild classes** (DermaCon-IN: dermatitis/eczema 709, tinea 1,216,
   psoriasis 227, scabies 259, LP 91, warts 39, urticaria 52; DERM12345: SK 607, SCC 303,
   hemangioma 166, melanoma 400) - reweight those classes' clean rows, or drop suspect Derm1M
   rows for those classes (E22 shortlist).
3. **Suspect-row cleanup** for the noisy classes using `e22_suspect_shortlist.py`
   (OOF probe + zero-shot text disagreement) -> re-audit only the shortlisted rows.
4. **SK / melanoma**: SK needs clean clinical SK images (DermaCon has 7; DERM12345 607
   dermoscopy); melanoma is a feature-ceiling problem - more clean clinical melanoma data or
   encoder fine-tuning (GPU).
5. **Quarantine** syphilis / cellulitis / neurofibromatosis from the headline metric until
   relabelled or sourced (no clean data exists now).
