# SkinShield audit report - leakage, overfitting, underfitting (E45/E46)

Date: 17 Dec 2026. Machine: college PC. Code: `codes/e45_audit_text_fusion.py`,
`codes/e46_audit_pad_dermacon.py` at commit `e743554`; clean caption re-score script
`codes/e47_deleak_v3_dedup.py` at commit `aa316bd`. Evidence JSON:
`E:\SkinShield\text\e45_audit_text_fusion.json`,
`E:\SkinShield\padufes\e46_audit_pad_dermacon.json`. Co-author files: E30/E32 (image-side
leak audit), E36 (de-leak v2), E40/E41 (PAD/DermaCon fusion), E44 (combined top-k).

This report separates three questions: was any test label or test row leaked / duplicated
(leakage), did the model or feature selection fit noise or dev quirks (overfitting), and is
the model leaving real learnable signal unused (underfitting). The answers are different
for the image branch, the two external structured-fusion beds, and the in-domain caption
branch.

## 0. Bottom line

| component | verdict | what to quote |
|---|---|---|
| Splits, subject/patient grouping, cross-dataset ID overlap | **PASS** | in-domain sealed cluster split; DermaCon official subject split; PAD patient-grouped CV; MILK never trained; MILK n DERM12345 ISIC ids = 0 |
| In-domain image-only model | **PASS with dedup qualifier** | E29 full 41.88% top-1; quote dedup>0.95 38.24% / bal 0.4427 / F1 0.3872. E45 confirms the <=0.90 image-sim band is 37.69% top-1 (full metrics in E47) |
| In-domain caption text + caption fusion (E36/E44 headline) | **FAILS CLEAN AUDIT - DEMOTED** | do NOT quote 80.84% / 82.84% as model accuracy. Residual diagnosis/treatment/Chinese-label words + caption near-duplicates + source style inflate it. Research-only Derm1M caption experiment; E47 re-scores it cleanly |
| PAD-UFES-20 image + structured symptom fusion | **PASS with caveats** | fused w=0.4 nested 0.7889 acc / 0.7548 bal / 0.7407 F1 (5 classes, Brazil). Use no-UNK symptom model 0.6830 / 0.7063 / 0.6362; complete-case rows 0.6243 / 0.5634 / 0.4963 |
| DermaCon-IN image + meta + 47 descriptors | **PASS with caveats** | fused w=0.5 0.7613 acc / 0.6498 bal / 0.6034 F1 (19 classes, n=750); excluding 12 near-duplicate rows 0.7588 / 0.6521 / 0.6032. Descriptors are pure morphology but are dermatologist-observed |
| DermaCon deployable short checklist | **REAL BUT SMALLER** | MI top-15 descriptors fused 0.7360 / 0.5973 / 0.5584; assisted human-confirmed N=15 0.6720 / 0.5733 / 0.5223 (E42/E43) |
| DermaCon/MILK as "holdouts" | **DEV-EXTERNAL, not pristine** | weights/offsets/lambda, fusion w, descriptor selection, and some model choices used these beds. Audit shows no leakage, but the reported external numbers carry selection optimism; a fresh prospective Indian cohort is the true test |
| Underfitting | **PARTLY REAL, NOT HIDDEN** | image branch is label-noise and data limited (in-domain labels ~46% strict agreement; frozen linear probe near ceiling; MLP worse). Weak rare classes and missing Indian free-text data remain. No evidence that a bigger/deeper head would fix it |

## 1. What E45/E46 were checking

E45 attacked the in-domain caption-fusion result (E36/E44): image-similarity accuracy bands,
top word features of the de-leaked model, accuracy by caption source, and caption
near-duplicate statistics. E46 attacked the two external fusion results: PAD-UFES missingness
by class, UNK-free retraining, complete-case subset, fold-seed stability, label permutation,
and image overlap with every training source; DermaCon descriptor-name sanity, near-duplicate
exclusion, and descriptor-row permutation.

The already-verified controls from E30-E32/E40-E41 were not repeated: in-domain cluster split
(zero cluster straddle), DermaCon official split (zero subject overlap), MILK never in any
training set, MILK n DERM12345 ISIC ids = 0, all probes fit on train only, vectorisers fit
on train text only, and E44 matching E36/E40/E41 to 4 decimals on independent re-runs.

## 2. In-domain caption branch (E45) - the failure

### 2.1 Image-similarity bands expose residual near-duplicate inflation

E45 overall: image 0.4434, text 0.7893, fused 0.8284 (full 14,170-row test set).
Accuracy by max cosine of each test image to any train image:

| image-sim band | n | image-only | text-only | fused |
|---|---:|---:|---:|---:|
| >0.99 | 304 | 0.6480 | 0.8980 | 0.9408 |
| 0.95-0.99 | 1,885 | 0.6552 | 0.8674 | 0.9369 |
| 0.90-0.95 | 5,017 | 0.4437 | 0.7831 | 0.8248 |
| <=0.90 | 6,964 | 0.3769 | 0.7679 | 0.7967 |

The 0.95-0.99 band is still inflated (image 0.655 vs 0.377 in <=0.90), so the old
"dedup>0.95" mask is not strict enough. The <=0.90 band is the defensible clean image
subset (E47 computes full top-1/3/5, balanced, F1 there).

### 2.2 De-leak v2 left explicit label and treatment leakage

Top word features per class in the de-leak v2 model still include, among many legitimate
morphology words:

- explicit diagnosis/subtype terms: dermatofibromas, hemangiomas, carcinomas, sarcoma,
  melanoma, eczema, acne, warts, bullous, psoriasis, melanoma, basal-cell cancer, SCC,
  Kaposi sarcoma, HIV, in situ, histiocytoma;
- treatment/procedure words: isotretinoin, propranolol, acyclovir, antiviral, antibiotics,
  chemotherapy, excision, iodine, antihistamines;
- foreign-language label names: Chinese 银屑病 (psoriasis), 玫瑰糠疹 (pityriasis rosea), etc.;
- template/source junk: "lesion lesion", "this image", "lesion photos", "lesion nos".

Representative E45 rows (class -> top features): dermatofibroma -> dermatofibromas,
histiocytoma, excision; hemangioma -> hemangiomas, propranolol; melanoma -> malignant,
cancer, in situ; psoriasis -> eczema, 银屑病; Kaposi sarcoma -> sarcoma, hiv, chemotherapy;
herpes zoster -> antiviral, acyclovir; SCC -> cancer, keratosis, skin cancer. This is why
the 78.9% text-only / 82.8% fused headline cannot be treated as a clean clinical-text result:
part of the lift is reading the answer or a treatment uniquely tied to the answer.

### 2.3 Accuracy by source confirms a strong source/style component

| source | n | image | text | fused | fused - image |
|---|---:|---:|---:|---:|---:|
| IIYI_chinese | 2,415 | 0.5060 | 0.8774 | 0.8936 | +0.3876 |
| public | 2,523 | 0.6247 | 0.7471 | 0.8811 | +0.2564 |
| pubmed_english | 876 | 0.4235 | 0.6461 | 0.6986 | +0.2751 |
| pubmed_fail | 486 | 0.4650 | 0.6975 | 0.7263 | +0.2613 |
| textbook_chinese | 120 | 0.4167 | 0.5583 | 0.8167 | +0.4000 |
| textbook_english | 896 | 0.4688 | 0.6596 | 0.7545 | +0.2857 |
| textbook_fail | 461 | 0.4273 | 0.6247 | 0.7115 | +0.2842 |
| twitter_english | 163 | 0.5399 | 0.6933 | 0.7730 | +0.2331 |
| youtube | 6,120 | 0.3418 | 0.8402 | 0.8314 | +0.4896 |

Text is 0.646-0.877 across sources and fusion gain is positive everywhere, so the image+text
combination is not one source only. But the spread is huge, E35 already showed source is
predictable from caption text at 91.3% accuracy (majority 43.2%), and the caption branch is
research-only web/teaching text, not deployment symptom text. Quote per-source rows, never
one pooled in-domain number as clinical performance.

### 2.4 Caption near-duplicates (E45 approximate, E47 exact)

E45 compared each test caption to train captions by word TF-IDF -> SVD-128 approximate
cosine (computed on de-leak v2 captions): median 0.937, p99 1.000, max 1.000; 6,888/14,170
test rows (48.6%) above 0.95; 1-NN label agreement 0.563. Fused accuracy was 0.9043 on the
>0.95 rows vs 0.7565 on the rest; for >0.90 rows 0.8880 vs 0.7544 on the rest. The median
is inflated by short/templated de-leaked captions and the SVD approximation, so E45's counts
are a red flag, not a final dedup measurement; E47 recomputes exact sparse cosine, raw exact
duplicates, v3-cleaned duplicates, and metrics on caption-clean subsets.

**Verdict:** the in-domain caption result fails clean audit as a headline. It is still useful
as an encoder bake-off (sparse lexical union beat every dense encoder on the same texts) and
as a warning about label/source leakage, not as evidence of deployable multimodal accuracy.

## 3. PAD-UFES-20 audit (E46) - passes, with missingness caveats

5 classes, 1,568 images / 969 patients, patient-grouped 5-fold OOF (seed 42), majority
accuracy 0.539.

### 3.1 Missingness is class-skewed, but explicit UNK tokens were not the shortcut

The 4-field blank demographic block (gender, Fitzpatrick, diameter_1, diameter_2) is 69.3%
blank for nevus, 80.0% for seborrheic keratosis, and 0.0% for BCC / melanoma / SCC (all four
fields share the same blank rows). The original symptom-B model used UNK tokens, so this
looked like a possible missingness shortcut. E46 retrained without any UNK tokens:

| symptom model | acc | balanced | macro-F1 |
|---|---:|---:|---:|
| B full, with UNK tokens (baseline) | 0.6824 | 0.7034 | 0.6362 |
| B full, NO UNK tokens | 0.6830 | 0.7063 | 0.6362 |
| B full, complete-case rows only (n=1,211) | 0.6243 | 0.5634 | 0.4963 |

Removing UNK tokens changes balanced by +0.0029 and F1 by 0.0000, so the model was not
reading missingness tokens. The lower complete-case score is mostly class composition
(the complete-case subset drops most nevus/SK rows) and says the full number depends on
the cohort's class mix and incomplete forms. Report the no-UNK model as the symptom model;
report complete-case as a sensitivity check. The full fusion value should keep both caveats.

### 3.2 Fold-seed stability and label permutation

| seed | symptom acc / bal / F1 | fused w=0.4 acc / bal / F1 |
|---|---|---|
| 42 (E40 nested reference) | 0.6824 / 0.7034 / 0.6362 | 0.7889 / 0.7548 / 0.7407 |
| 0 | 0.6811 / 0.6986 / 0.6365 | 0.7921 / 0.7563 / 0.7447 |
| 1 | 0.6875 / 0.7093 / 0.6448 | 0.7895 / 0.7555 / 0.7438 |
| 2 | 0.6703 / 0.6902 / 0.6293 | 0.7851 / 0.7609 / 0.7435 |
| 7 | 0.6747 / 0.6903 / 0.6264 | 0.7864 / 0.7506 / 0.7379 |

Fused accuracy range 0.7851-0.7921, balanced 0.7506-0.7609, F1 0.7379-0.7447 across 5 fold
seeds: stable, not one lucky split. Label-permutation sanity (OOF, permuted labels) gives
acc 0.1562, balanced 0.1880, F1 0.1432; balanced chance for 5 classes is 0.20, so it is at
chance (accuracy is below 0.20 because off-diagonal errors are spread over 4 classes), no
label leak through the fold pipeline.

### 3.3 Image overlap with training sources

| PAD images vs | median cos | p99 | max | >0.99 | >0.95 | NN same class |
|---|---:|---:|---:|---:|---:|---:|
| our train | 0.866 | 0.923 | 0.952 | 0 | 1 | 0.436 |
| DermaCon train | 0.811 | 0.878 | 0.903 | 0 | 0 | 0.091 |
| DERM12345 train | 0.845 | 0.915 | 0.941 | 0 | 0 | 0.376 |

No duplicate images (>0.99 = 0; one borderline >0.95 vs our train). PAD images were not in
any training source, so the image probe is external.

**Verdict:** PAD structured symptom fusion passes leakage/overfitting checks: no UNK
shortcut, stable across fold seeds, permutation at chance, no image overlap. Remaining
limitations are design limits, not hidden flaws: 5 classes only, Brazilian mostly light-
skinned cohort, n=52 melanomas, region/age are prevalence-like features, and the symptom
blocks are yes/no flags plus demographics rather than free text. Fusion w=0.4 was selected
on dev folds (nested evaluation in E40), so the 0.7889/0.7548/0.7407 number is a dev-tuned
external result.

## 4. DermaCon-IN audit (E46) - passes, with human-input and dev caveats

19 shared v3 classes, official test n=750 (train 3,093), image branch = final 37-class model
restricted to 19 classes; meta+D = age, sex, body-site tokens, Fitzpatrick, Monk skin tone,
and the 47 metadata descriptors.

### 4.1 Descriptors are pure morphology, not diagnosis names

E46 printed all 47 descriptor names: Abscess, Acuminate, Atrophy, Brown
(Hyperpigmentation), Bulla, Burrow, Comedo, Crust, Cyst, Dilated Vein, Discolored Nail,
Edema, Erosion, Erythema, Excoriation, Exophytic/Fungating, Exudate, Fissure, Flat-topped,
Gray, Hair Patch, Hyperkeratotic plaques, Induration, Lichenification, Macule, Nodule,
Papule, Patch, Pedunculated, Pigmented, Pitted Nail, Plaque, Poikiloderma,
Purpura/Petechiae, Pustule, Salmon, Scale, Scar, Striae, Telangiectasia, Ulcer, Vesicle,
Warty, Wheal, White (Hypopigmentation), Xerosis, Yellow. No diagnosis names or treatment
words; they are dermatologist annotations of the same images. That makes them valid
independent clinical features, but not something a rural health worker gets for free:
E42/E43 show the short-checklist and human-confirmed versions separately.

### 4.2 Near-duplicate exclusion is negligible

Test->train image max cosine: median 0.898, p99 0.953, max 0.979; >0.99 = 0, >0.95 = 12.

| DermaCon shared-19 model | n | acc | balanced | macro-F1 |
|---|---:|---:|---:|---:|
| fused w=0.5, all | 750 | 0.7613 | 0.6498 | 0.6034 |
| fused w=0.5, excluding >0.95 rows | 738 | 0.7588 | 0.6521 | 0.6032 |
| image-only, all | 750 | 0.6573 | 0.4695 | 0.4535 |
| image-only, excluding >0.95 rows | 738 | 0.6531 | 0.4688 | 0.4528 |

Removing the 12 borderline rows changes accuracy by -0.25 pp and balanced by +0.23 pp;
not a near-duplicate artefact.

### 4.3 Row-permutation sanity collapses the fusion

Shuffling the meta+D rows at test while keeping image scores fixed gives fused w=0.5 acc
0.4160 / balanced 0.2749 / F1 0.2578 vs the real 0.7613 acc. The remaining 0.416 is the
image component; the clinical-text component is doing the lift only when correctly paired.
This is the expected sanity collapse, no hidden alignment leak.

**Verdict:** DermaCon structured fusion passes leakage checks: descriptors are morphology,
near-duplicate exclusion is negligible, permutation collapses fusion, official subject split
is clean. Remaining caveats: descriptors are dermatologist-observed (deployment needs a
human checklist; E42 top-15 MI fused 0.7360 / 0.5973 / 0.5584; E43 assisted N=15
0.6720 / 0.5733 / 0.5223), single 750-row test set, official test used for fusion-weight
and descriptor-selection sweeps (dev-external), and 19 shared classes only.

## 5. Overfitting and underfitting

### 5.1 Overfitting / selection optimism

- **Caption branch:** yes, clear overfitting to label/source shortcuts and near-duplicate
  captions (Sections 2.2-2.4). It must not be used as a deployment accuracy claim.
- **PAD fusion:** no overfitting signal in seeds, permutation, or overlap; but the fusion
  weight and some feature choices were picked on dev folds/sweeps, and the cohort is small
  and 5-class. Treat 0.7889/0.7548/0.7407 as an optimistic external estimate that needs a
  prospective cohort.
- **DermaCon fusion:** no overfitting signal in near-duplicate exclusion or permutation;
  descriptor selection (47, MI top-15/25) and w=0.5 were chosen on the same official test
  in E41/E42, so those rows are dev-external, not pristine. The top-15/25 rows are the
  honest "smaller checklist" view.
- **Global:** DermaCon/MILK were used for many model choices (offsets, SK lambda, fusion
  weights, encoder selection). Multiple comparisons mean sub-1-pp differences are noise.
  A fresh prospective Indian collection is the only way to get an untainted final number.

### 5.2 Underfitting / real headroom

- In-domain image-only is ~0.38 top-1 on dedup>0.95 (0.377 on <=0.90; E47 full metrics
  pending). The in-domain labels are noise-capped (2,000-image audit: 45.9% strict
  agreement, 52.8% of-lesion), so part of the error is label error, not model error.
- DermaCon image-only shared-19 balanced 0.4695; descriptors lift it to 0.6498, so the
  image branch is underusing clinical context, not overfitting it. The frozen-feature
  linear probe was near the within-dataset ceiling in E15 (0.5852 OOF acc / 0.5748 bal)
  and an MLP probe was worse (E20), so extra head capacity is not the missing lever.
- MILK 7-class head accuracy 0.6462 (37-class head), 0.6716 / 0.5382 / 0.5006 with the
  task-specific probe; E44/E29 weak classes remain (SK recall, melanoma, some DermaCon
  classes). This is data/class-coverage headroom and a label-quality problem.
- The text branch is validated as structured clinical input on 5 PAD classes and 19
  DermaCon descriptor classes only. Indian free-text symptom notes do not exist in the
  training data yet; that is the real missing dataset, not a hidden model bug.

## 6. What to quote now (re-quote table)

| claim | status | quote instead |
|---|---|---|
| In-domain image-only full 41.88% top-1 | qualified | 38.24% top-1 / 44.27% bal / 38.72% F1 excluding >0.95 image twins (E32); E45 <=0.90 band top-1 37.69%, E47 will give full metrics |
| In-domain image+text 80.84% dedup / 82.84% full | **DO NOT USE AS ACCURACY** | research-only caption experiment; E45 shows caption near-dup/source/label-word inflation. Use E47 clean re-score only after it is run, and still label it Derm1M caption research, not deployment |
| In-domain caption encoder ranking | qualified | valid only for the E33-E36 caption benchmark with the audit caveats; sparse union beat dense encoders on those texts, but source/style leakage limits the interpretation |
| DermaCon-IN image+meta+47 descriptors 0.7613 / 0.6498 / 0.6034 | PASS | same, with dev-external + human-observed-descriptor caveat; near-dup excl .7588 / .6521 / .6032; top-15 MI checklist .7360 / .5973 / .5584; assisted N=15 .6720 / .5733 / .5223 |
| PAD-UFES image+symptom 0.7889 / 0.7548 / 0.7407 | PASS | same, with 5-class/Brazil/complete-case caveats; symptom no-UNK .6830 / .7063 / .6362; complete-case .6243 / .5634 / .4963 |
| DermaCon/MILK "external holdout" | qualified | dev-external validation; no pristine holdout yet |
| Concept head AUROC 0.900; predicted concepts add no accuracy | PASS | explanation/checklist pre-fill only; accuracy gains require human-confirmed descriptors (E43) |

## 7. E47 - the remaining clean-up run (caption branch only)

Script: `codes/e47_deleak_v3_dedup.py` (commit `aa316bd`). Run on the college PC after
`labels_v3.py` and `e36_deleak_v2.py` (already present from E45/E36):

```
cd /d C:\Users\admin
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@aa316bd/codes/e47_deleak_v3_dedup.py
python -W ignore e47_deleak_v3_dedup.py
```

E47 does four things and writes `E:\SkinShield\text\e47_deleak_v3_dedup.json` plus
`E:\SkinShield\text\e47_word_top_features_v3.csv`:

1. **De-leak v3:** ASCII-only (drops Chinese label names), removes digits; strips ALL v3
   class names and all E36 class-specific synonyms globally (not only the row's own class),
   plus residual diagnosis/subtype/treatment words; removes stopwords and template boilerplate
   while keeping morphology/symptom words. Prints raw -> v3 samples.
2. **Exact caption similarity:** word-TF-IDF exact sparse cosine test->train (no SVD),
   1-NN label agreement, counts >0.95/>0.90/>0.85, accuracy by caption-similarity band, plus
   normalised raw-caption exact duplicate count.
3. **Full clean-mask metrics (n, top-1/3/5, balanced, macro-F1)** for image-only, text-v3
   and fused-v3 on: full; image-cos <=0.95; image-cos <=0.90; caption-cos <=0.95;
   caption-cos <=0.90; clean = both <=0.90; clean minus raw exact duplicate rows.
4. **Top v3 word features per class, per-source accuracy on full and clean masks**, to
   confirm residual diagnosis words are gone and see whether a real morphology signal
   survives.

Decision rule after E47 returns:

- If v3 top features are morphological/symptom words and clean fused (image <=0.90 and
  caption <=0.90) still beats image-only, report that clean subset, but only as a
  Derm1M-caption research result. The deployment claim remains the image model plus the
  structured triage form, with PAD/DermaCon fusion as the external text evidence.
- If the clean caption gain collapses, keep only the encoder/nature-of-leak findings and
  drop the combined in-domain number from all summaries, slides, and reports.
- In either case, do not change PAD or DermaCon numbers: E46 passed them.

## 8. Evidence map

- `results/E30_E31_LEAK_AUDIT.md`, `results/E32_DEDUP_INDOMAIN.md` - image-side overlap and
  in-domain dedup.
- `results/E36_DELEAK_V2.md` - de-leak v2 history; E45 supersedes its clean interpretation.
- `results/E40_PADUFES_VALIDATION.md`, `results/E41_DERMACON_META_FUSION.md`,
  `results/E42_DERMACON_CHECKLIST.md`, `results/E43_CONCEPT_HEAD.md` - external fusion,
  checklist size, human-confirmed concept results.
- `results/E44_COMBINED_TOPK.md` - combined top-k tables; in-domain caption row marked
  demoted by this audit.
- `results/TEXT_BRANCH_SUMMARY.md`, `results/CURRENT_MODEL_SUMMARY.md` - summaries updated
  with the E45/E46 verdicts.
- `codes/e45_audit_text_fusion.py`, `codes/e46_audit_pad_dermacon.py` (commit `e743554`);
  `codes/e47_deleak_v3_dedup.py` (commit `aa316bd`).
