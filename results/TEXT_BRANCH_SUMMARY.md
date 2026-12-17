# SkinShield text branch - consolidated evidence (E33-E46)

Date: 17 Dec 2026. Companion to `docs/TEXT_MODEL_PLAN.md` and `results/AUDIT_REPORT.md`.
Every number from runs in `codes/`.

> **Audit verdict (E45/E46, 17 Dec 2026):** the in-domain Derm1M caption-fusion headline
> (E36/E44: 80.84% dedup / 82.84% full) is **DEMOTED and not a deployable accuracy claim**.
> E45 found residual diagnosis/treatment/Chinese-label words in de-leak v2 top features,
> 6,888/14,170 test captions near-duplicate to train by approximate caption cosine (fused
> .904 there vs .756 rest), and image-sim .95-.99 rows still inflated (image .655 vs .377
> in <=.90). E46 **passed** the two external structured-fusion results: PAD-UFES symptom
> fusion and DermaCon-IN meta+descriptor fusion survive missingness, seed, permutation,
> overlap and near-duplicate checks (details below). E47
> (`codes/e47_deleak_v3_dedup.py`, commit `aa316bd`) is the pending clean caption re-score.

## 1. In-domain caption branch (Derm1M de-leaked captions, sealed v3 37-class test)

Research-only caption benchmark. **Do not quote the pooled image+text in-domain row as a
model accuracy** until E47 returns; even then it is Derm1M web/teaching-caption research,
not deployment symptom text.

| setup | text-only dedup95 top1 / F1 | + image dedup95 top1 / F1 |
|---|---|---|
| image-only (cls12 probe) | - | 40.49% / 0.4138 |
| E33 DermLIP text tower (E1 de-leak, cached) | 59.30% / 0.5958 | 64.85% / 0.6553 |
| E34 all-MiniLM-L6 | 62.06% / 0.6202 | 70.11% / 0.6969 |
| E34 BGE-small-en-v1.5 | 63.54% / 0.6365 | 70.12% / 0.6989 |
| E34 S-PubMedBert-MS-MARCO | 60.48% / 0.6016 | 66.92% / 0.6636 |
| E34 multilingual-E5-small | 61.71% / 0.6173 | 68.42% / 0.6781 |
| E34 char_wb 3-5 TF-IDF | 73.63% / 0.7370 | 78.47% / 0.7781 |
| E35 word+char TF-IDF union | 76.87% / 0.7691 | 80.99% / 0.8037 |
| E36 union TF-IDF, de-leak v2 - **DEMOTED after E45** | 77.43% / 0.7687 | 80.84% / 0.8012 |
| E36 DermLIP text tower, de-leak v2 | 55.27% / 0.5514 | 63.16% / 0.6327 |

- Dense encoders beat the DermLIP text tower; the sparse TF-IDF union beat every dense
  encoder on the same texts. That encoder ranking survives as a benchmark result, but the
  clean-audit interpretation does not: de-leak v2 left explicit label and treatment words
  (dermatofibromas, hemangiomas, carcinomas, sarcoma, eczema, warts, isotretinoin,
  propranolol, acyclovir, Chinese label names, ...), and source is predictable from caption
  text at 91.3% (E35).
- E45 image-sim bands (full test n=14,170): image-only accuracy >.99 .648 / .95-.99 .655 /
  .90-.95 .444 / <=.90 .377; fused .941 / .937 / .825 / .797. Dedup>0.95 is not strict
  enough; the <=.90 image band is the defensible clean image subset.
- E45 caption near-duplicate red flag (approximate SVD-128 cosine on v2 captions): median
  .937, 6,888 test rows >.95, 1-NN label agreement .563; fused .9043 on >.95 rows vs .7565
  on rest. E47 replaces this with exact sparse cosine, raw/v3 exact duplicates and clean
  mask metrics.
- Best text encoder for this caption benchmark: union word 1-2 + char 3-5 TF-IDF with a
  linear model (tiny on-device). It is not a validated deployment symptom encoder.

## 2. External clean symptom-text evidence: PAD-UFES-20 (5 v3 classes, Brazil)

DermaCon-like 5 classes (BCC 845, nevus 244, SK 235, SCC 192, melanoma 52), patient-grouped
5-fold CV (n=1,568, 969 patients; majority acc .539).

- E38 symptom/structured model: symptoms-only balanced .511; + age/sex/FST/site/diameter
  **balanced .7034 / F1 .6362 / acc .6824**; history fields add nothing.
- E39 image transfer: ours-only 5-class probe balanced .5302; combined (ours + DermaCon x5 +
  DERM x1) .5911; PAD-trained image ceiling balanced .7560 / F1 .7058.
- **E39/E40 fusion (combined image + symptom model)**: acc .7812 / balanced .7595 / F1 .7244;
  nested-weight evaluation (w=0.4) **acc .7889 / balanced .7548 / F1 .7407**.
  Bootstrap (500 patient resamples): fused - image dF1 +0.1505 [0.110, 0.189];
  fused - symptom dF1 +0.0877 [0.068, 0.109]; fused - PAD image ceiling dAcc +0.0375
  [0.013, 0.063], dF1 +0.0191 [-0.014, 0.055].
- Ablations (E40): age and site are the biggest blocks; form = 6 symptom flags + age + sex +
  site + (diameter/FST small extras).
- **E46 audit (PASS, with caveats):** missing demographic block is class-skewed (nevus 69.3%
  blank, SK 80.0%, BCC/MEL/SCC 0.0%). Retraining symptom-B WITHOUT any UNK tokens gives
  acc .6830 / balanced .7063 / F1 .6362 (delta bal +.0029, F1 0.0000) -> no UNK-token
  shortcut. Complete-case rows only (n=1,211): .6243 / .5634 / .4963 (class-mix sensitivity).
  5 fold seeds: fused acc .7851-.7921, balanced .7506-.7609, F1 .7379-.7447 -> stable.
  Label permutation OOF: acc .1562 / balanced .1880 / F1 .1432 (balanced chance .20) -> at
  chance. PAD->training-source image overlap: 0 >0.99; max .952 vs our train (1 >0.95),
  .903 DermaCon, .941 DERM12345 -> clean.
- Limits: 5 classes only, Brazilian mostly light-skinned cohort, n=52 melanomas; region/age
  are prevalence-like features; full fusion number is dev-tuned external (w=.4 nested) and
  still needs a prospective cohort.

## 3. Indian-cohort structured-clinical evidence: DermaCon-IN (19 shared classes)

- E41: demographics/site alone weak (balanced .1869) and add almost nothing to the image
  (.4695 -> .4833); **descriptors (47 dermatologist concepts) are the clinical signal**:
  alone balanced .6283 / F1 .5554; fused with image balanced .6498 / F1 .6034 / acc .7613
  (image-only .4695 / .4535 / .6573).
- E42 checklist-size: MI-selected top-15 descriptors + meta fused -> acc .7360 / balanced
  .5973 / F1 .5584; top-25 -> .7547 / .6310 / .5885; all 47 -> .7613 / .6498 / .6034.
  Top items: Plaque, White (hypopigmentation), Patch, Papule, Pigmented, Scale, Hair Patch,
  Erythema, Vesicle, Comedo, Lichenification, Scar...
- **E46 audit (PASS, with caveats):** all 47 descriptors printed; they are pure morphology
  (no diagnosis/treatment names). Test->train image max cos median .898, p99 .953, max .979;
  0 >.99, 12 >.95. Excluding >.95 rows (n=738): fused .7588 / .6521 / .6032 vs all .7613 /
  .6498 / .6034 -> negligible. Shuffling meta+D rows collapses fused w=.5 to acc .4160 /
  balanced .2749 / F1 .2578 (real .7613) -> pairing sanity passes.
- Limits: descriptors are doctor-observed annotations of the same images (deployment needs
  a human checklist; E42/E43 cover short/assisted versions); single 750-row test set;
  official test used for w and descriptor-selection sweeps -> dev-external, selection
  optimism remains.

## 4. E43 - image-predicted concept head (DermaCon, 44 descriptors)

- Image -> descriptor probes: mean AUROC 0.900 / median 0.924 -> viable explanation layer
  and checklist pre-fill (top: Induration, Hair Patch, Burrow, Comedo, Telangiectasia...).
- Predicted concepts add **no** disease accuracy to image-only (.6573/.4695/.4535 unchanged;
  fusion best w=0) - they are functions of the same frozen features.
- Ground-truth concepts fused: .7227/.6784/.5857 (w=.5). Assisted checklist (confirm top-N MI
  descriptors, rest predicted): N=15 .6720/.5733/.5223; N=25 .6480/.6213/.5191 vs image
  .6573/.4695/.4535.
- Verdict: predicted concepts = explanation/checklist pre-fill; accuracy gains still need
  human-confirmed concepts.

## What we can claim / what we cannot

Can claim (real runs, audit-qualified):
- On clean external data, structured clinical text adds to the image branch: PAD-UFES
  symptoms + demographics raise balanced .591 -> .755 / F1 .574 -> .741 (nested, stable
  across 5 fold seeds, permutation-chance, no image overlap); DermaCon descriptors raise
  balanced .470 -> .650 / F1 .454 -> .603 (near-dup exclusion negligible; permutation
  collapses). Both remain dev-external.
- A 15-25 item structured triage form is enough to capture most of the clinical-text gain
  (E42); assisted human-confirmed checklist gives a smaller real gain (E43).
- For the Derm1M caption benchmark only, a union word+char TF-IDF linear model was the best
  encoder; after E45 do not interpret its pooled in-domain fusion number as deployment
  accuracy. E47 gives the clean research re-score.

Cannot claim (yet):
- Pooled in-domain image+text 80.84% / 82.84% as a model accuracy; Derm1M caption fusion is
  inflated by residual label/treatment words, caption near-duplicates and source style.
- Indian free-text symptom fusion (no Indian symptom dataset collected);
- local-language / speech input; only English de-leaked captions and field tokens tested;
- the PAD cohort is Brazilian, mostly light-skinned, 5 classes (52 melanomas) - a clean
  external check, not Indian-skin evidence; DermaCon descriptors are doctor-observed, not
  patient text; DermaCon/MILK are dev-external, not pristine holdouts.

## Next
1. Run E47 (`codes/e47_deleak_v3_dedup.py`, commit `aa316bd`) on the college PC and fold
   the clean caption re-score + top-feature sanity into `results/AUDIT_REPORT.md` and
   `E47_DELEAK_V3.md`.
2. Deployable triage form spec: 6 symptom flags + age, sex, site + 15-descriptor checklist
   (plus optional diameter/FST), English/local-language; missing-text fallback image-only.
3. Collect 500-1,000 Indian symptom notes (with partner clinics) to fit the symptom branch
   for all classes; until then the text branch is validated only on 5 PAD / 19 DermaCon-
   descriptor classes.
4. Optional: image-predicted concept head as explanation/checklist pre-fill; text->image
   distillation still not promising.
