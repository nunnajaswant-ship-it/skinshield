# E38 / E39 - PAD-UFES-20: symptom-text model and image+symptom fusion (5 v3 classes)

Date: 17 Dec 2026. Machine: college PC. Code: `e38_padufes_symptom.py` (commit `5d6c4e3`),
`e39_padufes_image_fusion.py` (commit `cc6f4bf`). Data: PAD-UFES-20 (E37): 2,298 images,
1,373 patients; 5-class v3 subset = 1,568 images, 969 patients, 1,161 lesions, classes
BCC 845 / nevus 244 / SK 235 / SCC 192 / melanoma 52 (ACK dropped). Patient-grouped
StratifiedGroupKFold(5, seed 42) throughout.

## E38 - symptom / structured-clinical baseline (OOF, n = 1,568)

Majority-class baseline: acc 0.5389. Complete-case (no UNK in demo fields): 1,211 / 1,568.

| feature set | dim | acc | balanced | macro-F1 |
|---|---|---|---|---|
| A symptoms only (itch, grew, hurt, changed, bleed, elevation) | 18 | 0.5038 | 0.5110 | 0.4366 |
| **B A + age decade, gender, Fitzpatrick, region, diameter bins** | 59 | **0.6824** | **0.7034** | **0.6362** |
| C B + history/context (smoke, drink, cancer history, water/sewage, ...) | 102 | 0.6798 | 0.6942 | 0.6345 |

Per-class recall (B): BCC 0.669, melanoma 0.827, nevus 0.787, SK 0.766, **SCC 0.469**.
Complete-case accuracy for B: 0.6243.
Top B features: BCC `nose, FST1, hurt, elevation, itch, bleed`; melanoma `diameter >=20,
changed, arm, itch=False, age 45-59`; nevus `age<45, back, scalp`; SK `age 75+, small,
face`; SCC `foot, hurt, hand, bleed, FST5, large`.
History fields add nothing -> drop. Symptoms alone weak; site/age/sex/size carry most of B.

## E39 - image transfer and fusion

| model | acc | balanced | macro-F1 | per-class recall |
|---|---|---|---|---|
| symptom-only (B) | 0.6824 | 0.7034 | 0.6362 | see E38 |
| PAD-trained image ceiling (5-fold CV) | 0.7443 | 0.7560 | 0.7058 | - |
| our 5-class image probe, external (ours-only) | 0.6301 | 0.5302 | 0.4578 | BCC .831, MEL .692, nevus .611, **SK .038**, SCC .479 |
| combined probe (ours + DermaCon x5 + DERM x1) | 0.6779 | 0.5911 | 0.5740 | BCC .809, MEL .577, nevus .447, SK .570, SCC .552 |
| fusion, ours-probe + symptoms, w=0.5 | 0.7666 | 0.7388 | 0.7079 | - |
| **fusion, combined probe + symptoms, w=0.5** | **0.7812** | **0.7595** | **0.7244** | BCC .830, MEL .865, nevus .787, SK .800, SCC .516 |

Fusion sweep (combined): w=0 -> .6779/.5911/.5740; .25 -> .7487/.6898/.6799;
.50 -> **.7812/.7595/.7244**; .75 -> .7226/.7268/.6675; 1 -> .6824/.7034/.6362.
(ours-probe sweep: w=0 .6301/.5302/.4578; .5 -> .7666/.7388/.7079.)

## Reading

1. **First clean external symptom signal**: patient-reported fields + demographics give
   balanced 0.703 / F1 0.636 on 5 classes (majority acc 0.539; chance bal 0.2), with no
   captions, no metadata leakage.
2. Our image-only model transfers to Brazilian smartphone clinical images at balanced 0.530
   (ours-only) - and 0.591 when adding clean DERM12345/DermaCon rows (SK fixed .038 -> .570,
   but nevus/melanoma recall drop). PAD-trained image ceiling: balanced 0.756 / F1 0.706.
3. **Fusion helps strongly on this clean external set**: combined image + symptoms at w=.5
   gives acc 0.781 / balanced 0.7595 / macro-F1 0.7244 - above both modalities and slightly
   above the PAD-trained image ceiling. Melanoma recall .577 -> .865; SK .570 -> .800.
4. Caveats: 5 classes only (the classes with clean structured fields); melanoma n=52;
   35% missing demo block; w=0.5 is the sweep's best (dev, not nested yet); Brazilian
   light-skinned cohort - not Indian-skin evidence. E40 next: patient-cluster bootstrap CIs,
   nested fusion weight, field ablations.
