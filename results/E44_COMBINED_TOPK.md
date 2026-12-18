# E44 - combined (image + text) models: top-1/3/5 and full metrics

Date: 17 Dec 2026. Machine: college PC. Code: `e44_combined_topk.py` at commit `4d78a0c`.
Each test bed uses the best text branch found in E33-E43 (a bed-specific combined model, not
one single 37-class multimodal model).

> **Post-audit correction (E45/E46, 17 Dec 2026):** E45 found the in-domain caption branch is
> NOT clean: de-leak v2 still leaves diagnosis/treatment/Chinese-label words in top features,
> 6,888/14,170 test captions are approximate caption near-duplicates of train (fused acc
> .904 there vs .756 rest), and the 0.95-0.99 image-sim band is still inflated. Treat both
> in-domain image+text rows below as **DEMOTED research-only caption numbers, not deployable
> accuracy**. E47 de-leak v3 + exact caption dedup gives clean-subset research fused **70.82%
> top1 / 86.81% top3 / 91.69% top5 / bal .7039 / F1 .6874** (n=4,996), still optimistic
> (residual label/treatment words, 58% YouTube, 5,461 raw exact caption duplicates); caption
> branch closed. E46 **passed** the PAD-UFES and DermaCon-IN fusion rows (see
> `results/E47_DELEAK_V3.md`, `results/AUDIT_REPORT.md` for caveats and re-quotes).

## Headline (combined models)

| Test bed | n | top-1 | top-3 | top-5 | balanced | macro-F1 |
|---|---|---|---|---|---|---|
| In-domain v3 sealed, image+text union (de-leak v2) - full - **DEMOTED, see E45** | 14,170 | 82.84% | 93.51% | 96.34% | 0.8359 | 0.8224 |
| In-domain - dedup >0.95 - **DEMOTED, see E45 (use E47 clean re-score)** | 11,981 | 80.84% | 92.55% | 95.83% | 0.8145 | 0.8012 |
| **DermaCon-IN official shared-19 - image + meta+D descriptors, w=0.5 (E46 pass)** | 750 | **76.13%** | **92.53%** | **97.07%** | **0.6498** | **0.6034** |
| **PAD-UFES-20 5 classes - image + symptom-B, w=0.4 (nested; E46 pass)** | 1,568 | **78.89%** | **97.83%** | 100%* | **0.7548** | **0.7407** |

*5 classes -> top-5 is trivially 100%.

## Components / references

| bed | model | top-1 | top-3 | top-5 | balanced | macro-F1 |
|---|---|---|---|---|---|---|
| In-domain full | image-only, final 37-class model (E29) | 41.88% | 62.78% | 72.31% | 0.4780 | 0.4240 |
| In-domain dedup>0.95 | image-only, final 37-class model (E32) | 38.24% | 59.14% | 69.33% | 0.4427 | 0.3872 |
| DermaCon shared-19 | image-only, restricted-19 | 65.73% | 87.33% | 93.47% | 0.4695 | 0.4535 |
| DermaCon shared-19 | meta+D descriptors only | 69.07% | 92.40% | 96.80% | 0.6283 | 0.5554 |
| PAD-UFES | image-only (combined probe) | 67.79% | 95.09% | 100% | 0.5911 | 0.5740 |
| PAD-UFES | symptom-only (B, OOF) | 68.24% | 97.00% | 100% | 0.7034 | 0.6362 |

## Reading

- In-domain caption branch (DEMOTED after E45): the apparent lift 38.24% -> 80.84%
  (dedup>0.95) is inflated by residual diagnosis/treatment words, caption near-duplicates
  and source style; do not cite it as accuracy. E47 ran de-leak v3 + exact caption dedup and
  gives a clean-subset research-only fused 70.82% top1 / .7039 bal / .6874 F1 (n=4,996),
  still optimistic (residual words + 58% YouTube). Caption branch closed; deployment claims
  rest on the image model plus structured triage text, not Derm1M captions.
- DermaCon-IN: image + descriptors fusion: 65.73% -> 76.13% top-1, 87.33% -> 92.53% top-3,
  93.47% -> 97.07% top-5, balanced .4695 -> .6498, F1 .4535 -> .6034. Descriptors are
  dermatologist-observed (see E42/E43 for checklist sizes / assisted checklist; E46 audit
  passed: descriptors pure morphology, near-dup exclusion negligible, permutation collapse).
- PAD-UFES-20: image + symptoms: 67.79% -> 78.89% top-1, 95.09% -> 97.83% top-3,
  balanced .5911 -> .7548, F1 .5740 -> .7407. 5-class Brazilian cohort, w=0.4 nested;
  E46 audit passed (no UNK shortcut, stable seeds, permutation chance, no image overlap;
  complete-case symptom sensitivity .6243/.5634/.4963).
- Fusion weights (0.4, 0.5) were chosen on dev folds / sweeps; the three combined numbers are
  from three bed-specific fusion models, not one unified 37-class two-modality model; the
  two external rows are dev-external (DermaCon official test used for w/descriptor sweeps),
  so they carry selection optimism until a prospective cohort. Full audit:
  `results/AUDIT_REPORT.md`.
