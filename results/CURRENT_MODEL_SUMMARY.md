# SkinShield image-only classifier - current model and evidence summary

Date: 16 Dec 2026. This is the one-page state of the image-only disease classifier after
E0-E28. Every number below is from a real run in `codes/`; detail in the per-experiment
results files listed at the bottom.

## UPDATE 18 Dec - audit verdict (E45/E46/E47; full detail `results/AUDIT_REPORT.md`)

- **Image-only model: stands.** E30-E32 overlap checks and E45/E47 image-sim bands confirm
  the in-domain row is near-dup inflated at the full boundary; quote dedup>0.95 0.3824 top-1
  / 0.4427 bal / 0.3872 F1. E47 plain cls12 probe on image<=0.90: 0.3769 top-1 / 0.4258
  bal / 0.3757 F1. External DermaCon-IN and MILK10k rows stand (but are **dev-external**:
  offsets, SK lambda, MILK probe choices used them; no pristine holdout yet).
- **PAD-UFES symptom fusion: PASS** E46 audit - no UNK shortcut (no-UNK symptom model
  0.6830/0.7063/0.6362; complete-case 0.6243/0.5634/0.4963), stable across 5 fold seeds,
  label permutation at chance, 0 PAD images >0.99 to any training source.
- **DermaCon meta+D fusion: PASS** E46 audit - 47 descriptors are pure morphology, excluding
  12 >0.95 test rows changes fused .7613/.6498/.6034 to .7588/.6521/.6032, descriptor-row
  permutation collapses fused to .4160/.2749/.2578. Dev-external and human-observed caveats
  remain; short MI-15 checklist fused .7360/.5973/.5584; assisted N=15 .6720/.5733/.5223.
- **In-domain caption fusion: FAILS CLEAN AUDIT / CLOSED.** E45 found residual
  diagnosis/treatment/Chinese-label words in de-leak v2 top features and near-duplicate
  inflation. E47 (`e47_deleak_v3_dedup.py`, commit `aa316bd`) ran de-leak v3 + exact caption
  dedup: full text .7207 / fused .7918 (down from .7893/.8284); 5,461/14,170 test captions
  are raw exact duplicates of train; clean subset (image<=.90 & caption<=.90, n=4,996)
  research-only image .4013 / text .6527 / fused **.7082 top1, .7039 bal, .6874 F1**, still
  optimistic (residual label/treatment words, 58% YouTube). Caption branch excluded from
  deployment claims; do not cite 80.84%/82.84% as accuracy.
- **Deployment claim:** image-only 37-class (34 active-core) model + structured triage form
  (6 symptom flags + age/sex/site + <=15 checked morphology descriptors, missing-text
  fallback). External text evidence is 5-class PAD and 19-class DermaCon subsets, not a
  unified 37-class two-modality model; Indian free-text data collection remains the gap.

## UPDATE 17 Dec - final config (E28)

Model = v3 37-class, combined x5 (DermaCon-IN official train x5) + DERM12345 7-class
official train x1 + log-prob offsets (DF -2.0, melanoma +1.0) + SK text-margin boost
(lambda 0.5). Final metrics: DermaCon-IN official test all-mapped acc 0.6415, shared-19
0.6507 acc / 0.4592 balanced / 0.4462 macro-F1; MILK 7-class head accuracy 0.6462
(task-specific 7-class probe with lambda 2: 0.6716 / 0.5382 / 0.5006); in-domain v3
37-class 0.4188 / 0.4780 / 0.4240 (label-noise capped). Full table + caveats:
`E28_FINAL_CONFIG.md`, `E23_V3_APPLIED.md`, `E25_MILK_OFFSET.md`, `E27_SK_TEXT.md`.
Leak audit (E30-E32): external beds clean (0 >0.99 duplicates); in-domain has 304 >0.99
near-duplicate test rows - quote de-duplicated in-domain 0.3824 top-1 / 0.4427 bal /
0.3872 F1 (excluding >0.95) or 0.4141 / 0.4737 / 0.4195 (>0.99 only); see
`E30_E31_LEAK_AUDIT.md`, `E32_DEDUP_INDOMAIN.md`.

## UPDATE 16 Dec - taxonomy v3 adopted (E23)

v3 = v2 with tinea corporis merged into tinea (37-class space; 34-class active core after
quarantining syphilis, cellulitis, neurofibromatosis). The default combined-x5 probe
retrained with v3 gives: in-domain 0.4318 / 0.4960 / 0.4395 (acc/bal/F1); DermaCon-IN
official test all-mapped acc **0.6428**, shared-19 acc 0.6520 / bal 0.4521 / F1 0.4495;
MILK 7-class head accuracy 0.5817. tinea family F1 0.611+0.367 -> merged 0.747. See
`E23_V3_APPLIED.md`. Numbers in the tables below are the v2 reference (E0-E22).

## Current recommended model (default)

- **Features**: frozen DermLIP ViT-B-16, `cls12_proj` (512-d, l2-normalised).
  Licence note: DermLIP/PanDerm are CC BY-NC-ND (research only; no derivatives) - a
  commercial productisation needs a licensed encoder or explicit permission.
- **Classifier**: multinomial logistic regression, C=3, class_weight=balanced
  (scikit-learn, deterministic).
- **Taxonomy**: v2, 38 classes (`codes/labels_v2.py`; 50 raw Derm1M classes -> 8 dropped
  incl. onychomycosis, 4 dermatitis/2 SK/2 bullous merged).
- **Training set ("combined x5")**: our sealed Derm1M train rows (53,800 across 38 classes)
  + DermaCon-IN official train rows mapped to v2 (3,156 rows, 34 classes), DermaCon
  sample weight x5.
- **Optional tumour-focused variant**: add DERM12345 official-train rows for the 7 lesion
  classes (9,612 rows, weight x1). Trades ~-0.5 pp DermaCon balanced / -0.3 pp in-domain F1
  for +1.3 pp MILK head accuracy. Not the default.

## Headline numbers

### In-domain: Derm1M sealed test (38 classes, n = 14,170)

| model | acc | balanced | macro-F1 |
|---|---|---|---|
| Derm1M-only baseline | 0.4420 | 0.5013 | 0.4514 |
| combined x5 (current) | 0.4308 | 0.4908 | 0.4382 |
| combined + DERM12345 x1 | 0.4260 | 0.4860 | 0.4325 |

**The in-domain metric is capped by label noise.** Manual audit of 2,000 images
(40 per raw class, sealed train sample): **45.9% strict agreement** (95% CI 43.7-48.1),
52.8% agreement on judgeable lesion images, 11.7% no lesion, 1.4% unsure. Only 4 of 50
classes reach 70% strict agreement; 16 sit at or below 35% (worst: syphilis 0.075,
proliferations 0.10, tinea 0.125, irritated SK 0.225, scar 0.225, dermatitis/eczema 0.388,
SCC 0.325, seborrheic keratosis 0.313). Source: YouTube worst (39.3%). See
`results/LABEL_AUDIT.md`.

### External: DermaCon-IN (Indian clinical images, 20 shared classes)

Official split; 38-class model head, then restricted 20-class probe reference.

| model / metric | acc | balanced | macro-F1 |
|---|---|---|---|
| 38-class Derm1M-only head, official test all mapped (n=767) | 0.3025 | - | - |
| 38-class combined x5 head, official test all mapped (n=767) | **0.5815** | - | - |
| 38-class combined x5 head, shared-20 (n=750) | 0.5893 | 0.4553 | 0.4527 |
| 38-class + DERM12345 w=0.25, shared-20 | 0.5947 | 0.4507 | 0.4442 |
| restricted-20 probe, Derm1M-only (E14) | 0.3573 | 0.4193 | 0.3596 |
| restricted-20 probe, combined x5 (E16) | **0.6000** | **0.5042** | **0.4766** |
| DermaCon-trained ceiling, 5-fold subject OOF (E15) | 0.5852 | 0.5748 | 0.4558 |

Tone (E14, restricted-20 Derm1M-only probe): FST3 acc 0.419 / bal 0.526; FST4 0.382 / 0.451;
FST5 0.352 / 0.311; FST6 (n=72) 0.542 / 0.404. Monk MST5-6 best balanced (0.468 / 0.507),
MST7 0.382, MST8 0.425, MST9 n=5. Class mix differs by stratum - descriptive only.
The official DermaCon split is harder than OOF (0.464 vs 0.575 balanced, E15).

### External: MILK10k clinical close-ups (7 shared classes, n = 4,635, histopathology)

| model | acc | balanced | macro-F1 |
|---|---|---|---|
| 38-class Derm1M-only head accuracy | 0.5879 | - | - |
| 38-class combined x5 head accuracy | 0.5853 | - | - |
| 38-class combined + DERM12345 x1 head accuracy | 0.6076 | - | - |
| restricted 7-class probe, Derm1M-only | 0.6291 | 0.5193 | 0.4139 |
| restricted 7-class probe, + DERM12345 x1 | 0.6537 | 0.5264 | 0.4157 |
| within-MILK 5-fold CV (linear-probe ceiling) | 0.6451 | 0.6616 | 0.5151 |
| zero-shot text prototypes | 0.5991 | 0.4535 | 0.3839 |

Per-class MILK recall (Derm1M-only probe): BCC 0.724, DF 0.865, hemangioma 0.353,
melanoma 0.340, nevus 0.816, seborrheic keratosis 0.000, SCC 0.556.

## Known weaknesses / limitations

- **Seborrheic keratosis recall 0**: Derm1M's SK class is text-inconsistent (E10: only
  13% of its 3,008 rows are called SK by the zero-shot text model; irritated-SK captions
  read as inflammatory disease), audit agreement 0.313. Splitting/dropping irritated SK
  (E9) or adding DERM12345 (E18) does not fix it. Needs clean clinical SK data.
- **Melanoma recall 0.34** on MILK (206/450 called nevus); within-MILK ceiling 0.57.
- **Tinea vs tinea corporis** are duplicate-level v2 classes: merging them is +4.7 pp
  accuracy on DermaCon OOF but no balanced/F1 change (E16) - do it as taxonomy cleanup.
- **In-domain Derm1M metrics cap at ~0.45 macro-F1** because only ~46-53% of labels match
  the image (audit).
- **Tone**: FST5 balanced accuracy lower in both E14/E15; small strata (FST6 n=72,
  MILK tone 0 n=3) mean no fairness claim is possible yet.
- DermaCon-IN licence CC BY-NC-SA 4.0; MILK10k CC BY-NC; DERM12345 CC BY 4.0;
  DermLIP CC BY-NC-ND. Non-commercial constraints matter for productisation.

## What the evidence says about further gains

Six earlier model levers on Derm1M (extra layers, patch stats, hierarchy, text
distillation, encoder swap, fusion, fine-tune) all <= baseline (E1-E3). After clean data:
- clean Indian training data raises DermaCon accuracy massively (0.30 -> 0.58 combined),
- a task-specific 20-class probe reaches 0.504 balanced (vs 0.455 for the 38-class head),
- the frozen-feature linear ceiling is ~0.575 balanced on DermaCon 20 classes and ~0.66 on
  MILK 7 classes,
- a 2-layer MLP probe (E20) is worse than logistic on DermaCon OOF (-2.7 pp balanced),
  the DermaCon official split and MILK (-0.5 pp macro-F1), so the linear probe is the
  best classifier head; further real gains need more clean clinical data for the weak
  classes (SK, melanoma) or encoder fine-tuning on clean data with GPU.

## Evidence files

- `LABEL_AUDIT.md` - 2,000-image label audit (45.9% strict agreement)
- `E1_RESULTS.md`, `E2_E3_RESULTS.md` - sealed split, probes, bake-off, fine-tune
- `E6_E7_EXTERNAL_MILK.md` - MILK external validation + SK diagnosis (E8-E10)
- `E14_DERMACON_IN.md`, `E15_DERMACON_CEILING.md`, `E16_DERMACON_COMBINED.md` - DermaCon-IN
- `E17_FULL_COMBINED.md`, `E18_DERM12345.md`, `E19_FULL_WITH_DERM.md` - current combined model
- `E20_MLP_PROBE.md` - non-linear probe test (negative; logistic stays)
- `results/CURRENT_MODEL_SUMMARY.md` - this file
