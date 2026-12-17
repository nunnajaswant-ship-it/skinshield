# SkinShield text branch - consolidated evidence (E33-E42)

Date: 17 Dec 2026. Companion to `docs/TEXT_MODEL_PLAN.md`. Every number from runs in `codes/`.

## 1. In-domain caption branch (Derm1M de-leaked captions, sealed v3 37-class test)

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
| **E36 union TF-IDF, de-leak v2** (synonyms/abbrevs stripped) | **77.43% / 0.7687** | **80.84% / 0.8012** |
| E36 DermLIP text tower, de-leak v2 | 55.27% / 0.5514 | 63.16% / 0.6327 |

- Dense encoders beat the DermLIP text tower; **union sparse TF-IDF beats every dense encoder**
  and survives strict de-leaking -> the de-leaked caption text itself carries strong clinical
  signal (descriptors like herald patch, burrows, honey crust, targetoid, wheals...).
- Audit (E35): source predictable from text at 91.3% acc (majority 43.2%); per-source accuracy
  youtube .851 / IIYI .871 / textbook .748 / pubmed .703 / public .240 - captions are
  source/style-sensitive; quote the in-domain text numbers with that caveat (and noisy labels).
- Best text encoder: **union word 1-2 + char 3-5 TF-IDF with a linear model** (tiny on-device).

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

## 3. Indian-cohort structured-clinical evidence: DermaCon-IN (19 shared classes)

- E41: demographics/site alone weak (balanced .1869) and add almost nothing to the image
  (.4695 -> .4833); **descriptors (47 dermatologist concepts) are the clinical signal**:
  alone balanced .6283 / F1 .5554; fused with image balanced .6498 / F1 .6034 / acc .7613
  (image-only .4695 / .4535 / .6573).
- E42 checklist-size: MI-selected top-15 descriptors + meta fused -> balanced .5973 / F1 .5584;
  top-25 -> .6310 / .5885; all 47 -> .6498 / .6034. Top items: Plaque, White
  (hypopigmentation), Patch, Papule, Pigmented, Scale, Hair Patch, Erythema, Vesicle, Comedo,
  Lichenification, Scar...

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

Can claim (real runs):
- On clean external data, structured clinical text adds to the image branch: PAD-UFES symptoms
  + demographics raise balanced .591 -> .760 / F1 .574 -> .724 (nested, bootstrap-validated);
  DermaCon descriptors raise balanced .470 -> .650 / F1 .454 -> .603.
- For caption-style free text (Derm1M), a union word+char TF-IDF linear model (de-leaked) is
  the best encoder; no dense neural encoder came close.
- A 15-25 item structured triage form is enough to capture most of the clinical-text gain.

Cannot claim (yet):
- Indian free-text symptom fusion (no Indian symptom dataset collected);
- local-language / speech input; only English de-leaked captions and field tokens tested;
- the PAD cohort is Brazilian, light-skinned, 5 classes (52 melanomas) - a clean external
  check, not Indian-skin evidence; DermaCon descriptors are doctor-observed, not patient text.

## Next
1. Deployable triage form spec: 6 symptom flags + age, sex, site + 15-descriptor checklist
   (plus optional diameter/FST), English/local-language.
2. Collect 500-1,000 Indian symptom notes (with partner clinics) to fit the symptom branch
   for all classes; until then the text branch is validated only on 5 PAD / 19 DermaCon-descriptor classes.
3. Optional: image-predicted concept head (image -> descriptors) to test a concept-bottleneck
   alternative; text->image distillation still not promising.
