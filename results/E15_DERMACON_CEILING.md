# E15 - DermaCon-IN ceiling with a DermaCon-trained probe

Date: 15 Dec 2026. Machine: college PC. Code: `e15_dermacon_ceiling.py` at commit `8d75d74`.
Features: cached DermLIP cls12 from E14 (no image work).

## Protocol

20 shared classes, n = 3,843 mapped DermaCon-IN images, 2,199 subjects
(1,021 subjects with >1 image). Probe trained on DermaCon-IN itself, subject-grouped
5-fold CV (StratifiedGroupKFold, seed 42) + the official split (train 3,093 -> test 750).
Reference: our Derm1M-trained probe on the same rows (E14).

## Results

| Evaluation | n | acc | balanced | macro-F1 |
|---|---|---|---|---|
| **DermaCon-trained, 5-fold subject-grouped OOF** | 3,843 | 0.5852 | 0.5748 | 0.4558 |
| fold means (std not printed) | - | 0.5852 | 0.5824 | 0.4583 |
| DermaCon-trained, official split (train 3,093 -> test 750) | 750 | 0.5427 | 0.4640 | 0.3897 |
| Derm1M-trained probe on the same 3,843 rows (E14) | 3,843 | 0.3872 | 0.4719 | 0.3631 |
| Derm1M-trained probe on the official test rows (E14) | 750 | 0.3573 | 0.4193 | 0.3596 |

Folds: acc 0.5566 / 0.6107 / 0.5748 / 0.5982 / 0.5859 (balanced 0.576 / 0.636 / 0.595 / 0.575 / 0.531).

## Per-class recall (DermaCon-trained OOF)

| class | n | recall | top wrong |
|---|---|---|---|
| acne | 292 | 0.901 | scabies 6, scar 6 |
| alopecia | 128 | 0.984 | - |
| dermatitis / eczema | 709 | **0.331** | lichen planus 66, tinea corporis 46, psoriasis 34 |
| drug eruption | 23 | 0.261 | urticaria 5, tinea 4 |
| epidermolysis bullosa | 19 | 0.474 | dermatitis/eczema 3 |
| folliculitis | 31 | 0.258 | impetigo 5, warts 4, tinea 3 |
| hemangioma | 19 | 0.526 | scabies 4, nevus 2 |
| herpes zoster | 33 | 0.697 | tinea 2, urticaria 2 |
| impetigo | 24 | 0.375 | folliculitis 4, warts 3 |
| lichen planus | 91 | 0.505 | dermatitis/eczema 10, drug eruption 5 |
| nevus | 17 | 0.529 | hemangioma 2 |
| psoriasis | 227 | 0.577 | dermatitis/eczema 17, lichen planus 14 |
| scabies | 259 | 0.691 | tinea 10, warts 9, tinea corporis 9 |
| scar | 46 | 0.739 | acne 6, drug eruption 4 |
| skin diseases caused by warts | 39 | 0.615 | dermatitis/eczema 3, folliculitis 3 |
| tinea | 893 | **0.488** | **tinea corporis 168**, dermatitis/eczema 67, scabies 35 |
| tinea corporis | 323 | 0.573 | **tinea 50**, dermatitis/eczema 15 |
| urticaria | 52 | 0.654 | herpes zoster 2, folliculitis 2 |
| vasculitis | 17 | 0.529 | dermatitis/eczema 2, hemangioma 2 |
| vitiligo | 601 | 0.787 | dermatitis/eczema 27, warts 14, impetigo 11 |

## Tone (OOF predictions)

| stratum | n | acc | balanced | macro-F1 |
|---|---|---|---|---|
| FST 3 | 957 | 0.5862 | 0.5673 | 0.4608 |
| FST 4 | 1,888 | 0.5911 | 0.5670 | 0.4468 |
| FST 5 | 926 | 0.5626 | 0.4755 | 0.3463 |
| FST 6 | 72 | 0.7083 | 0.5576 | 0.2833 |
| MST 4 | 108 | 0.5648 | 0.5192 | 0.3319 |
| MST 5 | 883 | 0.5651 | 0.5902 | 0.4578 |
| MST 6 | 1,397 | 0.6006 | 0.5621 | 0.4471 |
| MST 7 | 1,203 | 0.5794 | 0.5049 | 0.4283 |
| MST 8 | 247 | 0.6032 | 0.5276 | 0.2883 |
| MST 9 | 5 | 0.8000 | 0.8333 | 0.0900 |

## Findings

1. **Clean Indian training data gives a real gain**: +0.103 balanced / +0.093 macro-F1 over
   the Derm1M-trained probe on the same 3,843 rows (OOF comparison). On the official split
   the gain over Derm1M-only is smaller (+0.045 balanced / +0.030 F1; accuracy 0.357 -> 0.543).
2. **The frozen DermLIP linear probe also saturates**: ~0.575 balanced in-domain on 20 classes
   (vs 0.662 on MILK's 7). Labels are not the only limit.
3. **Taxonomy overlap**: tinea (893) and tinea corporis (323) trade 168 + 50 errors; merging
   them should be tested for v3. dermatitis/eczema is weak even in-domain (0.331);
   drug eruption / folliculitis / impetigo are small and overlap.
4. Official split is harder than OOF (0.464 vs 0.575 balanced) - the split is not a plain
   random split (likely subject/time structured). Report both when it matters.
5. Tone: FST 5 still lowest balanced (0.476 vs 0.567), MST 7-8 mid; class mix confounds,
   FST 6 / MST 9 tiny.

## Next (E16)

- Merge tinea + tinea corporis -> 19 classes; re-run the DermaCon-trained OOF to see the gain.
- Combined training on the official split: our 32,068 Derm1M train rows + 3,093 DermaCon train
  rows, DermaCon rows weighted x1/x3/x5/x10; score on the 750 official test rows.

## Reproduce

```
python e15_dermacon_ceiling.py
```
