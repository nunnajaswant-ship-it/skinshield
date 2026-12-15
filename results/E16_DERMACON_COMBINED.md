# E16 - tinea merge and combined DermaCon/Derm1M training (dev: DermaCon official split)

Date: 15 Dec 2026. Machine: college PC. Code: `e16_dermacon_combined.py` at commit `27410f3`.
Cached DermLIP features; no image work. DermaCon-IN is now the dev set; MILK stays locked.

## (A) Taxonomy: merge tinea + tinea corporis

DermaCon-trained 5-fold subject-grouped OOF, 19 merged classes vs 20-class baseline (E15):

| variant | classes | acc | balanced | macro-F1 |
|---|---|---|---|---|
| 20-class baseline (E15) | 20 | 0.5852 | 0.5748 | 0.4558 |
| tinea + tinea corporis merged | 19 | **0.6318** | 0.5709 | 0.4513 |

Merged tinea family recall 0.641 (n=1,216). Accuracy +4.7 pp by removing the hierarchical
tinea <-> tinea corporis swap; balanced accuracy and macro-F1 unchanged (-0.004 / -0.005).
So the merge is a taxonomy-cleanliness fix (tinea corporis is a subset of tinea), not a
metric lever.

## (B) Combined training (official split: train 3,093 / test 750 shared-class rows)

Train = our sealed Derm1M train rows for the 20 shared classes (32,068) + DermaCon train
rows (3,093) with DermaCon sample weight x1/x3/x5/x10; balanced logistic probe C=3.

| training set | acc | balanced | macro-F1 |
|---|---|---|---|
| Derm1M-only (reference) | 0.3573 | 0.4193 | 0.3596 |
| DermaCon-only (reference) | 0.5427 | 0.4640 | 0.3897 |
| combined w=1 | 0.5493 | 0.4478 | 0.4324 |
| combined w=3 | 0.5947 | 0.4891 | 0.4731 |
| **combined w=5** | **0.6000** | **0.5042** | **0.4766** |
| combined w=10 | 0.5987 | 0.4981 | 0.4674 |

Best (w=5) beats both references on all three metrics: +0.040 balanced and +0.087 macro-F1
over DermaCon-only; +0.085 balanced and +0.117 macro-F1 over Derm1M-only.

Per-class recall for w=5 on the official test (small counts): acne 0.924 (66), alopecia
0.957 (23), epidermolysis bullosa 0.833 (6), herpes zoster 0.875 (8), vitiligo 0.883 (111),
scabies 0.722 (54), scar 0.750 (4), tinea 0.587 (172), tinea corporis 0.558 (52), psoriasis
0.514 (37), hemangioma 0.556 (9), urticaria 0.556 (9), nevus 0.429 (7), warts 0.429 (7),
dermatitis/eczema 0.314 (156), folliculitis 0.200 (5), lichen planus 0.000 (14), drug
eruption 0.000 (5), impetigo 0.000 (4), vasculitis 0.000 (1). Test rows per class are
small; treat per-class test numbers as noisy.

## Findings

1. **Combining Derm1M + DermaCon with DermaCon upweighted x5 is the best setting so far**
   on the DermaCon official split: 0.600 acc / 0.504 balanced / 0.477 macro-F1 (from
   0.543 / 0.464 / 0.390 DermaCon-only and 0.357 / 0.419 / 0.360 Derm1M-only).
2. The tinea merge helps accuracy only; keep it for v3 taxonomy because it removes a
   hierarchical duplicate, do not sell it as an accuracy gain.
3. Next: E17 - take the combined recipe to the full 38-class model (our 53,800 train rows
   + all 3,156 DermaCon train rows x5) and score the DermaCon official test and the
   locked MILK test, plus the in-domain sanity.

## Reproduce

```
python e16_dermacon_combined.py
```
