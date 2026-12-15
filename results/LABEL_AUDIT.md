# Label audit - Derm1M sample (2,000 images, 40 per class)

Date: 15 Dec 2026. Annotator: single annotator (project owner), no adjudication.
Sample: 2,000 images from the sealed training split, 40 per class across all 50 raw
classes, drawn from the 17,500-image subset (seed 11) via `e4_make_audit.py`.
Verdicts: correct / wrong label / no lesion / unsure (see `docs/LABEL_AUDIT_HOWTO.md`).

## Headline

| verdict | n | share |
|---|---|---|
| correct | 918 | 45.9% |
| wrong | 821 | 41.0% |
| no_lesion | 233 | 11.7% |
| unsure | 28 | 1.4% |

- **Strict agreement** (correct / all 2,000): **45.9%** (95% CI 43.7-48.1%).
- **Agreement on judgeable lesion images** (correct / (correct + wrong)): **52.8%**.
- Verdicts came back for all 2,000 images; claimed class matches `audit_index.csv` on every row
  (the audit kit pairs each copied image with its own `condition` row in `e4_make_audit.py`).
- Protocol outcome (`docs/LABEL_AUDIT_HOWTO.md`): agreement is **far below the 85% threshold**.

## Per-class agreement (sorted, all 50 raw classes)

| class | n | correct | wrong | no-lesion | unsure | strict agree | agree of lesion | no-lesion rate |
|---|---|---|---|---|---|---|---|---|
| syphilis | 40 | 3 | 34 | 3 | 0 | 0.075 | 0.081 | 0.075 |
| proliferations | 40 | 4 | 32 | 4 | 0 | 0.100 | 0.111 | 0.100 |
| tinea | 40 | 5 | 31 | 4 | 0 | 0.125 | 0.139 | 0.100 |
| irritated seborrheic keratosis (from "sk/isk") | 40 | 9 | 20 | 11 | 0 | 0.225 | 0.310 | 0.275 |
| scar | 40 | 9 | 29 | 2 | 0 | 0.225 | 0.237 | 0.050 |
| allergic contact dermatitis | 40 | 11 | 12 | 15 | 2 | 0.275 | 0.478 | 0.375 |
| keratosis | 40 | 12 | 20 | 8 | 0 | 0.300 | 0.375 | 0.200 |
| cellulitis | 40 | 12 | 23 | 5 | 0 | 0.300 | 0.343 | 0.125 |
| vascular | 40 | 12 | 22 | 5 | 1 | 0.300 | 0.353 | 0.125 |
| scabies | 40 | 12 | 23 | 5 | 0 | 0.300 | 0.343 | 0.125 |
| systemic disease | 40 | 13 | 19 | 7 | 1 | 0.325 | 0.406 | 0.175 |
| squamous cell carcinoma | 40 | 13 | 27 | 0 | 0 | 0.325 | 0.325 | 0.000 |
| contact dermatitis | 40 | 13 | 16 | 10 | 1 | 0.325 | 0.448 | 0.250 |
| tinea corporis | 40 | 13 | 27 | 0 | 0 | 0.325 | 0.325 | 0.000 |
| skin diseases caused by warts | 40 | 14 | 21 | 5 | 0 | 0.350 | 0.400 | 0.125 |
| lichen planus | 40 | 14 | 18 | 7 | 1 | 0.350 | 0.438 | 0.175 |
| cyst | 40 | 16 | 13 | 8 | 3 | 0.400 | 0.552 | 0.200 |
| seborrheic keratoses | 40 | 16 | 24 | 0 | 0 | 0.400 | 0.400 | 0.000 |
| lupus erythematosus | 40 | 17 | 20 | 3 | 0 | 0.425 | 0.460 | 0.075 |
| alopecia | 40 | 17 | 12 | 11 | 0 | 0.425 | 0.586 | 0.275 |
| nevus | 40 | 17 | 19 | 2 | 2 | 0.425 | 0.472 | 0.050 |
| dermatitis | 40 | 17 | 14 | 7 | 2 | 0.425 | 0.548 | 0.175 |
| urticaria | 40 | 18 | 22 | 0 | 0 | 0.450 | 0.450 | 0.000 |
| neurofibromatosis | 40 | 18 | 15 | 7 | 0 | 0.450 | 0.545 | 0.175 |
| hemangioma | 40 | 18 | 15 | 7 | 0 | 0.450 | 0.545 | 0.175 |
| impetigo | 40 | 19 | 21 | 0 | 0 | 0.475 | 0.475 | 0.000 |
| vasculitis | 40 | 19 | 20 | 1 | 0 | 0.475 | 0.487 | 0.025 |
| psoriasis | 40 | 19 | 15 | 6 | 0 | 0.475 | 0.559 | 0.150 |
| molluscum contagiosum | 40 | 20 | 17 | 2 | 1 | 0.500 | 0.540 | 0.050 |
| herpes zoster | 40 | 20 | 12 | 7 | 1 | 0.500 | 0.625 | 0.175 |
| dermatofibroma | 40 | 20 | 12 | 5 | 3 | 0.500 | 0.625 | 0.125 |
| drug eruption | 40 | 20 | 15 | 5 | 0 | 0.500 | 0.571 | 0.125 |
| basal cell carcinoma | 40 | 21 | 12 | 7 | 0 | 0.525 | 0.636 | 0.175 |
| eczema | 40 | 21 | 12 | 4 | 3 | 0.525 | 0.636 | 0.100 |
| lentigo | 40 | 22 | 10 | 7 | 1 | 0.550 | 0.688 | 0.175 |
| ichthyosis | 40 | 22 | 15 | 3 | 0 | 0.550 | 0.595 | 0.075 |
| herpes simplex virus | 40 | 23 | 13 | 3 | 1 | 0.575 | 0.639 | 0.075 |
| epidermolysis bullosa | 40 | 24 | 8 | 3 | 5 | 0.600 | 0.750 | 0.075 |
| onychomycosis | 40 | 24 | 12 | 4 | 0 | 0.600 | 0.667 | 0.100 |
| acne | 40 | 25 | 9 | 6 | 0 | 0.625 | 0.735 | 0.150 |
| vitiligo | 40 | 25 | 10 | 5 | 0 | 0.625 | 0.714 | 0.125 |
| pityriasis rosea | 40 | 25 | 11 | 4 | 0 | 0.625 | 0.694 | 0.100 |
| rosacea | 40 | 26 | 13 | 1 | 0 | 0.650 | 0.667 | 0.025 |
| erythema multiforme | 40 | 26 | 10 | 4 | 0 | 0.650 | 0.722 | 0.100 |
| bullous pemphigoid | 40 | 27 | 11 | 2 | 0 | 0.675 | 0.711 | 0.050 |
| nail disease | 40 | 27 | 3 | 10 | 0 | 0.675 | 0.900 | 0.250 |
| folliculitis | 40 | 28 | 10 | 2 | 0 | 0.700 | 0.737 | 0.050 |
| ulcer | 40 | 28 | 11 | 1 | 0 | 0.700 | 0.718 | 0.025 |
| kaposi sarcoma | 40 | 30 | 10 | 0 | 0 | 0.750 | 0.750 | 0.000 |
| melanoma | 40 | 34 | 1 | 5 | 0 | 0.850 | 0.971 | 0.125 |

Threshold counts (strict agreement):

| cutoff | classes at or above |
|---|---|
| >= 0.70 | 4 of 50 |
| >= 0.65 | 8 of 50 |
| >= 0.60 | 13 of 50 |
| >= 0.55 | 16 of 50 |
| >= 0.50 | 22 of 50 |
| >= 0.45 | 28 of 50 |
| >= 0.40 | 34 of 50 |

16 of 50 classes sit at or below 35% strict agreement.

## Clean taxonomy v2 families (dropped classes excluded; n=1680)

Strict agreement among v2-kept rows: **46.5%** (of-lesion 53.2%).

| v2 class | n | correct | wrong | no-lesion | unsure | strict agree | agree of lesion | no-lesion rate |
|---|---|---|---|---|---|---|---|---|
| syphilis | 40 | 3 | 34 | 3 | 0 | 0.075 | 0.081 | 0.075 |
| tinea | 40 | 5 | 31 | 4 | 0 | 0.125 | 0.139 | 0.100 |
| scar | 40 | 9 | 29 | 2 | 0 | 0.225 | 0.237 | 0.050 |
| cellulitis | 40 | 12 | 23 | 5 | 0 | 0.300 | 0.343 | 0.125 |
| scabies | 40 | 12 | 23 | 5 | 0 | 0.300 | 0.343 | 0.125 |
| seborrheic keratosis | 80 | 25 | 44 | 11 | 0 | 0.312 | 0.362 | 0.138 |
| squamous cell carcinoma | 40 | 13 | 27 | 0 | 0 | 0.325 | 0.325 | 0.000 |
| tinea corporis | 40 | 13 | 27 | 0 | 0 | 0.325 | 0.325 | 0.000 |
| skin diseases caused by warts | 40 | 14 | 21 | 5 | 0 | 0.350 | 0.400 | 0.125 |
| lichen planus | 40 | 14 | 18 | 7 | 1 | 0.350 | 0.438 | 0.175 |
| dermatitis / eczema | 160 | 62 | 54 | 36 | 8 | 0.388 | 0.534 | 0.225 |
| lupus erythematosus | 40 | 17 | 20 | 3 | 0 | 0.425 | 0.460 | 0.075 |
| alopecia | 40 | 17 | 12 | 11 | 0 | 0.425 | 0.586 | 0.275 |
| nevus | 40 | 17 | 19 | 2 | 2 | 0.425 | 0.472 | 0.050 |
| neurofibromatosis | 40 | 18 | 15 | 7 | 0 | 0.450 | 0.545 | 0.175 |
| hemangioma | 40 | 18 | 15 | 7 | 0 | 0.450 | 0.545 | 0.175 |
| urticaria | 40 | 18 | 22 | 0 | 0 | 0.450 | 0.450 | 0.000 |
| impetigo | 40 | 19 | 21 | 0 | 0 | 0.475 | 0.475 | 0.000 |
| psoriasis | 40 | 19 | 15 | 6 | 0 | 0.475 | 0.559 | 0.150 |
| vasculitis | 40 | 19 | 20 | 1 | 0 | 0.475 | 0.487 | 0.025 |
| dermatofibroma | 40 | 20 | 12 | 5 | 3 | 0.500 | 0.625 | 0.125 |
| drug eruption | 40 | 20 | 15 | 5 | 0 | 0.500 | 0.571 | 0.125 |
| molluscum contagiosum | 40 | 20 | 17 | 2 | 1 | 0.500 | 0.540 | 0.050 |
| herpes zoster | 40 | 20 | 12 | 7 | 1 | 0.500 | 0.625 | 0.175 |
| basal cell carcinoma | 40 | 21 | 12 | 7 | 0 | 0.525 | 0.636 | 0.175 |
| ichthyosis | 40 | 22 | 15 | 3 | 0 | 0.550 | 0.595 | 0.075 |
| lentigo | 40 | 22 | 10 | 7 | 1 | 0.550 | 0.688 | 0.175 |
| herpes simplex virus | 40 | 23 | 13 | 3 | 1 | 0.575 | 0.639 | 0.075 |
| epidermolysis bullosa | 40 | 24 | 8 | 3 | 5 | 0.600 | 0.750 | 0.075 |
| pityriasis rosea | 40 | 25 | 11 | 4 | 0 | 0.625 | 0.694 | 0.100 |
| vitiligo | 40 | 25 | 10 | 5 | 0 | 0.625 | 0.714 | 0.125 |
| acne | 40 | 25 | 9 | 6 | 0 | 0.625 | 0.735 | 0.150 |
| rosacea | 40 | 26 | 13 | 1 | 0 | 0.650 | 0.667 | 0.025 |
| erythema multiforme | 40 | 26 | 10 | 4 | 0 | 0.650 | 0.722 | 0.100 |
| bullous disease | 40 | 27 | 11 | 2 | 0 | 0.675 | 0.711 | 0.050 |
| folliculitis | 40 | 28 | 10 | 2 | 0 | 0.700 | 0.737 | 0.050 |
| kaposi sarcoma | 40 | 30 | 10 | 0 | 0 | 0.750 | 0.750 | 0.000 |
| melanoma | 40 | 34 | 1 | 5 | 0 | 0.850 | 0.971 | 0.125 |

## By source type

| source | n | strict agree | no-lesion |
|---|---|---|---|
| youtube | 720 | 0.393 | 0.171 |
| public | 395 | 0.506 | 0.061 |
| IIYI | 356 | 0.497 | 0.098 |
| pubmed | 242 | 0.467 | 0.128 |
| edu | 165 | 0.491 | 0.054 |
| note | 79 | 0.443 | 0.114 |
| twitter | 37 | 0.730 | 0.027 |
| reddit | 6 | 0.333 | 0.167 |

## Sanity checks

- No within-class order drift: first 20 vs last 20 of each class = 46.6% vs 45.2% correct
  (the low raw agreement in the final quartile is class composition, not fatigue).
- Per-class sample is 40, so per-class strict agreement has roughly +/-8-16 pp 95% CI near 50%;
  treat the class ranking as indicative, the overall number as precise (n=2,000).
- 'wrong' means the image did not show the claimed condition; the actual condition was not recorded.

## Interpretation

1. **Derm1M's 50-class labels are the binding constraint.** Only 4 of 50 classes reach 70%
   strict agreement (folliculitis, ulcer, Kaposi sarcoma, melanoma); 13 reach 60%; 22 reach 50%.
2. Several of the worst classes are non-diagnoses already dropped by v2 (proliferations,
   keratosis, vascular, systemic disease, cyst). But noisy classes also remain in v2:
   syphilis 0.075, tinea 0.125, scar 0.225, cellulitis/scabies 0.300, seborrheic keratosis 0.313,
   SCC 0.325, tinea corporis 0.325, warts 0.350, lichen planus 0.350, dermatitis/eczema 0.388.
   The SK audit result independently matches E10 (SK class semantically noisy).
3. **This explains the frozen model ceiling.** If ~53% of visible-lesion images match their Derm1M
   label, then 0.44-0.45 macro-F1 measured against those labels is close to the noise ceiling.
   The external MILK10k result (0.52 balanced / 0.41 macro-F1 on 7 classes vs histopathology)
   is the better measure of real model quality.
4. Caveats: one annotator, no dermatologist adjudication, small per-class n; the audit measures
   agreement, not the exact true label.

## Consequences

- Do not spend more GPU/probe work chasing the Derm1M in-domain metric.
- Build a v3 class list from the audit: keep classes with meaningful agreement, merge/drop the rest;
  re-run the balanced probe on v3 and report the label-noise ceiling alongside the metric.
- The clean-data route is now the main line: DermaCon-IN (Indian clinical images, Fitzpatrick +
  Monk tone, Disease_label) for training/eval; DERM12345 (40 subclasses, CC BY 4.0) as a
  licence-clean fine-grained check; MILK10k stays a locked external test.

## Reproduce

```
python e11_audit_report.py --verdicts <audit_verdicts.csv> --index <audit_index.csv> --out <results dir>
```
