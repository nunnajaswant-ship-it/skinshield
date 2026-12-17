# E40 - PAD-UFES-20 fusion validation: bootstrap, nested weight, ablations

Date: 17 Dec 2026. Machine: college PC. Code: `e40_padufes_validation.py` at commit `d55b720`.
Same data/folds/models as E38/E39 (5 v3 classes, 1,568 images, 969 patients; patient-grouped
5-fold CV).

> **Post-audit note (E46): PASS.** Missingness is class-skewed (nevus 69.3% blank, SK 80.0%,
> others 0%) but the no-UNK symptom model is unchanged (.6830/.7063/.6362 vs .6824/.7034/
> .6362); complete-case rows only .6243/.5634/.4963. Fused w=.4 is stable across fold seeds
> (acc .7851-.7921, bal .7506-.7609, F1 .7379-.7447), label permutation is at chance
> (balanced .188), and 0 PAD images are >0.99 to any training source (max .952, one >.95).
> Remaining caveats: 5 classes / Brazil / dev-tuned external / complete-case class mix. See
> `results/AUDIT_REPORT.md`.

## Base OOF metrics

| model | acc | balanced | macro-F1 |
|---|---|---|---|
| fused combined + symptoms, w=0.5 | 0.7812 | 0.7595 | 0.7244 |
| image combined (ours + DermaCon x5 + DERM x1) | 0.6779 | 0.5911 | 0.5740 |
| image ours-only | 0.6301 | 0.5302 | 0.4578 |
| symptom-only (B) | 0.6824 | 0.7034 | 0.6362 |
| PAD-trained image ceiling (CV) | 0.7443 | 0.7560 | 0.7058 |

## Patient-cluster bootstrap (500 resamples, 95% CI) for fused_comb_w05 minus

| comparator | dAcc [95% CI] | dF1 [95% CI] |
|---|---|---|
| image_comb | +0.1035 [+0.0763, +0.1293] | +0.1505 [+0.1103, +0.1894] |
| symptom-only | +0.0983 [+0.0755, +0.1197] | +0.0877 [+0.0677, +0.1085] |
| image_cv (PAD-trained ceiling) | +0.0375 [+0.0131, +0.0632] | +0.0191 [-0.0143, +0.0548] |
| image_ours | +0.1518 [+0.1224, +0.1791] | +0.2668 [+0.2338, +0.3006] |

## Nested fusion weight

Weight chosen on the other 4 folds, applied to the held-out fold:
**w = 0.4 in all 5 folds**; nested OOF: **acc 0.7889, balanced 0.7548, macro-F1 0.7407**.
(Fully honest: no fold used to pick its own w.)

## Symptom field ablations (OOF LR C=1, same folds)

| feature set | acc | balanced | macro-F1 |
|---|---|---|---|
| symptoms only | 0.5038 | 0.5110 | 0.4366 |
| sym + age/sex | 0.6224 | 0.6590 | 0.5842 |
| sym + site | 0.5772 | 0.5686 | 0.4994 |
| sym + age/sex/site | 0.6652 | 0.6767 | 0.6125 |
| B full | 0.6824 | 0.7034 | 0.6362 |
| B - fitspatrick | 0.6728 | 0.7026 | 0.6309 |
| B - diameters | 0.6830 | 0.6826 | 0.6255 |
| B - age | 0.6282 | 0.6366 | 0.5683 |
| B - sex | 0.6811 | 0.6996 | 0.6319 |
| B - region | 0.6276 | 0.6682 | 0.5978 |

## Reading

1. Fusion beats both modalities on clean external data with CIs excluding zero, and the
   nested-weight evaluation (w=0.4 everywhere) is even slightly better (acc 0.7889 / F1
   0.7407) -> the result is not a weight-picking artefact.
2. Fusion also beats the PAD-trained image ceiling on accuracy (+3.75 pp, CI excludes 0) and
   ties it on macro-F1 (+1.9 pp, CI includes 0) - the structured symptoms are doing real
   work beyond a clean image model on the same 5 classes.
3. Triage form: age and site are the biggest blocks (dropping age: bal .703 -> .637; dropping
   site: -> .668); symptoms alone .511; add sex, then diameters/Fitzpatrick small extras;
   history fields = zero.
4. Limits: 5 classes only; Brazilian light-skinned cohort; n=52 melanomas; 35% missing
   demographic block; and PAD symptom fields are yes/no, not free text.
