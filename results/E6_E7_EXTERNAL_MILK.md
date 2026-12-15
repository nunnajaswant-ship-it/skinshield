# E6 / E7 - external validation on MILK10k clinical close-ups

Date: 15 Dec 2026. Machine: college PC (32 CPU, features cached). Code: `e6_eval_external.py`,
`e7_diagnose_external.py`, `labels_v2.py` at commit `67040b3`.

## What was tested

MILK10k clinical close-ups (5,240 paired with dermoscopy; 95.7% histopathology-confirmed),
restricted to the **7 classes shared with our v2 taxonomy**: basal cell carcinoma (BCC),
dermatofibroma (DF), hemangioma, melanoma, nevus, seborrheic keratosis (SK),
squamous cell carcinoma (SCC). **n = 4,635 images**, skin tone (0-5) per image.

Protocol (image-only): frozen DermLIP ViT-B-16 `cls12_proj` (l2-normalised) + balanced logistic
probe trained on our sealed train rows only. MILK images never train anything.

## Bug note (important)

The first E6/E7 versions used `labels_v2.apply_map()`, which drops classes and resets the index,
then indexed the label array with that reset index. This scrambled labels across feature rows
(15,050 of 17,500 wrong on the local subset) and produced the invalid 0.1251 MILK result and a
chance-level in-domain reference. Fixed in `67040b3` (row-wise `map_label`, warning added to
`apply_map`). Every number below is from the fixed run.

## Results (7 classes; chance balanced = 0.1429; always-guess-BCC accuracy = 0.5441)

| Evaluation | n | acc | balanced | macro-F1 |
|---|---|---|---|---|
| Our in-domain sealed test, 7-class probe (reference) | 2,972 | 0.6386 | 0.6398 | 0.6280 |
| **MILK clinical close-ups, 7-class probe** | **4,635** | **0.6291** | **0.5193** | **0.4139** |
| MILK, deployed 38-class head (reference) | 4,635 | 0.5879 | - | - |
| Within-MILK 5-fold CV (clean labels, same features) | 4,635 | 0.6451 | 0.6616 | 0.5151 |
| MILK zero-shot text prototype (class-name prompts) | 4,635 | 0.5991 | 0.4535 | 0.3839 |
| MILK nearest centroid to our train class centroids | 4,635 | 0.5789 | - | - |

Within-MILK CV = linear-probe ceiling for these features/labels on the same domain (fold std:
acc 0.007, balanced 0.022, F1 0.010).

## Per-class recall

| class | MILK n | our probe (external) | within-MILK CV |
|---|---|---|---|
| basal cell carcinoma | 2,522 | 0.724 | 0.669 |
| nevus | 746 | 0.816 | 0.664 |
| squamous cell carcinoma | 491 | 0.556 | 0.664 |
| melanoma | 450 | **0.340** | 0.573 |
| seborrheic keratosis | 340 | **0.000** | 0.459 |
| dermatofibroma | 52 | 0.846 | 0.750 |
| hemangioma | 34 | 0.353 | 0.853 |

Failure modes from the external confusion matrix:
- **SK is never predicted** (0 of 4,635). Its 340 images go to SCC (126), nevus (89), BCC (69),
  melanoma (28), DF (26).
- **Melanoma is mostly predicted nevus** (206 of 450); 153 correct (0.34).
- The deployed 38-class head scores 0.5879 accuracy on this subset, close to the restricted probe.

## Skin tone (MILK skin_tone_class, 0 = very dark ... 5 = very light)

| tone | n | acc | macro-F1 |
|---|---|---|---|
| 0 | 3 | 0.667 | 0.333 |
| 1 | 66 | 0.545 | 0.521 |
| 2 | 445 | 0.598 | 0.467 |
| 3 | 2,809 | 0.642 | 0.396 |
| 4 | 962 | 0.611 | 0.345 |
| 5 | 350 | 0.631 | 0.377 |

Accuracy does not collapse across tone in this sample, but tone 0 has n=3 and tone 1 n=66, so
this is not a powered fairness result. Macro-F1 per tone follows class composition (BCC share
varies by tone); it should not be read as a pure tone effect.

## Feature-space shift (E7 block e)

| metric | MILK | our sealed test |
|---|---|---|
| mean cosine to true-class centroid | 0.8138 | 0.7560 |
| mean cosine to best centroid | 0.8273 | 0.7800 |
| dataset-mean cosine | 0.8962 | - |

No gross feature-space collapse: MILK clinical close-ups land at least as close to our class
centroids as our own test rows.

## Findings

1. **The frozen probe transfers to biopsy-confirmed clinical close-ups**: 0.63 accuracy /
   0.52 balanced / 0.41 macro-F1 on 7 classes, vs 0.64 / 0.64 / 0.63 in-domain and a
   within-MILK linear ceiling of 0.66 balanced. The earlier "below chance" result was the bug.
2. The gap to the in-domain reference is concentrated in **SK (0 recall)** and **melanoma
   (0.34, mostly called nevus)** - the dangerous confusion - not in BCC/nevus/DF/SCC.
3. Accuracy is dominated by BCC (54% of the subset); balanced accuracy and macro-F1 are the
   numbers to quote.
4. Zero-shot text prototypes (0.45 balanced) are below the supervised probe but far above
   chance (0.14), so DermLIP's text alignment carries signal on MILK without any of our labels.

## Next

- DermaCon-IN recon (`e5_inspect_dataset.py`) - the Indian-skin external test; still pending.
- Audit CSV from the user - estimates our Derm1M label noise ceiling.
- DIAGNOSIS still open: why SK collapses to 0 predictions externally while within-MILK CV
  reaches 0.46. Check our SK training rows (source/caption/dermoscopy share) before treating
  it as a model limit.

## Reproduce

```
python e6_eval_external.py --milk E:\SkinShield\datasets\MILK10k
python e7_diagnose_external.py
```

## E8 / E9 / E10 follow-up: why does SK fail?

All numbers on the same cached features; MILK remains an untouched external test.

### E8 - composition, centroid match, probe sweep

- Our SK train class (n=3,008) = 1,453 `seborrheic keratoses` + 1,555
  `irritated seborrheic keratosis (from "sk/isk")`. Dermoscopy-word share 0.026, so this
  is not a dermoscopy-vs-clinical mismatch.
- Centroid cross-similarity: MILK SK mean is nearest our SCC (0.89) and BCC (0.89)
  centroid; our own SK centroid only 0.81 (lowest column for every MILK class).
  MILK melanoma mean is nearest our nevus centroid (0.91) vs our melanoma 0.88.
- Probe sweep (C 0.3-10 x balanced/unweighted): SK recall is **0.000 at every setting**
  (SK predicted 0 times). Not a regularisation or class-weight artefact. Best MILK
  balanced = C=10 balanced 0.5208 / macro-F1 0.4170 (vs 0.5193 / 0.4139 at C=3).
  Unweighted raises MILK accuracy to 0.677 by favouring BCC but balanced stays ~0.49.

### E9 - is the irritated-SK merge the cause?

| variant | n train | in-domain bal | MILK acc | MILK bal | MILK F1 | SK recall |
|---|---|---|---|---|---|---|
| A baseline SK=all 3,008 | 11,369 | 0.6398 | 0.6291 | 0.5193 | 0.4139 | 0.000 |
| B clean SK only (irritated dropped) | 9,814 | 0.6303 | 0.6268 | 0.5170 | 0.4083 | 0.000 |
| C 8-class, irritated SK separate | 11,369 | 0.5721 | 0.6268 | 0.5147 | 0.4117 | 0.000 |
| D B with C=10 | 9,814 | 0.6313 | 0.6250 | 0.5198 | 0.4089 | 0.000 |

No variant recovers SK. The class boundary is not the problem.

### E10 - is our SK class even the clinical SK concept?

- Our sealed test, 7 classes (n=2,972): probe acc 0.6386 / balanced 0.6398 / F1 0.6280;
  zero-shot text acc 0.4028 / balanced 0.4741 / F1 0.4240.
  SK recall: **probe 0.768 in-domain vs zero-shot 0.107**.
- Our 3,008 SK training rows classified by the zero-shot text model:
  only 394 (13.1%) are called SK; 652 DF, 675 melanoma, 579 BCC, 339 SCC, 198 nevus,
  171 hemangioma. By subtype: clean SK rows 24.0% called SK; irritated SK rows 3.0% called SK.
- Sample irritated-SK captions read "red, inflamed patches ... inflammatory skin disease ...
  overactive immune response" - not SK descriptions. The Derm1M SK label looks semantically noisy.
- MILK SK (n=340) zero-shot: 128 (37.6%) called SK - the text concept matches MILK SK
  better than it matches our own SK training rows.

**Conclusion:** the SK failure is a label-quality problem in our SK class, not a probe or
taxonomy-split problem. Fixing SK needs clean SK training images (DermaCon-IN, DERM12345),
not more probe tuning on Derm1M. MILK stays a locked external test; DermaCon-IN will be
used as the dev set for any fix and MILK re-scored only after that.

### Reproduce

```
python e8_diagnose_failures.py
python e9_sk_probe_test.py
python e10_sk_text_check.py
```
