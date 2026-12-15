# E14 - external validation on DermaCon-IN (Indian clinical images, image-only)

Date: 15 Dec 2026. Machine: college PC. Code: `dermacon_labels.py`, `e13_dermacon_map.py`,
`e14_dermacon_eval.py` at commit `c8bf22f`.

## Data

DermaCon-IN: 5,450 clinical images, 3,002 subjects, official split 4,399 train / 1,051 test
with zero subject overlap (verified). Skin tone: FST 3 (983), 4 (1,921), 5 (946), 6 (73)
among mapped rows; Monk MST 4-9.

Mapping (`dermacon_labels.py`, 102 Disease_label values -> 34 v2 classes, 72.0% of rows):
3,923 mapped images. Shared classes with >= 15 images: **20 classes, n = 3,843**:
acne 292, alopecia 128, dermatitis/eczema 709, drug eruption 23, epidermolysis bullosa 19,
folliculitis 31, hemangioma 19, herpes zoster 33, impetigo 24, lichen planus 91, nevus 17,
psoriasis 227, scabies 259, scar 46, warts 39, tinea 893, tinea corporis 323,
urticaria 52, vasculitis 17, vitiligo 601.

Protocol: frozen DermLIP cls12 features; balanced logistic probe trained on our sealed
Derm1M train rows only (never on DermaCon-IN); blind scoring.

## Results

| Evaluation | n | acc | balanced | macro-F1 |
|---|---|---|---|---|
| Deployed 38-class head, accuracy on all mapped rows | 3,923 | 0.3380 | - | - |
| In-domain reference (our sealed test, same 20 classes) | 8,400 | 0.4882 | 0.5573 | 0.5070 |
| **DermaCon-IN external (20 shared classes)** | **3,843** | **0.3872** | **0.4719** | **0.3631** |
| DermaCon-IN official test split only | 750 | 0.3573 | 0.4193 | 0.3596 |

Chance balanced = 1/20 = 0.0500. Majority-class accuracy (tinea 893/3,923) = 0.228.
The 38-class head (0.338) beats majority, and balanced accuracy is 9.4x chance.

## Per-class recall (external)

| class | n | recall | top wrong predictions |
|---|---|---|---|
| acne | 292 | 0.736 | scar 39, folliculitis 34 |
| alopecia | 128 | 0.898 | tinea 7, folliculitis 3 |
| dermatitis / eczema | 709 | **0.135** | lichen planus 185, acne 60, scar 53 |
| drug eruption | 23 | 0.391 | scar 4, lichen planus 4, impetigo 3 |
| epidermolysis bullosa | 19 | 0.474 | psoriasis 2, impetigo 2, vitiligo 2 |
| folliculitis | 31 | **0.065** | impetigo 10, lichen planus 5, scar 4 |
| hemangioma | 19 | 0.579 | folliculitis 2, lichen planus 2 |
| herpes zoster | 33 | 0.818 | scar 2, lichen planus 2 |
| impetigo | 24 | 0.417 | acne 4, scar 4 |
| lichen planus | 91 | 0.659 | drug eruption 8, vasculitis 6 |
| nevus | 17 | 0.353 | acne 3, lichen planus 3 |
| psoriasis | 227 | **0.242** | lichen planus 71, drug eruption 23, tinea 19 |
| scabies | 259 | 0.448 | folliculitis 27, lichen planus 26, impetigo 24 |
| scar | 46 | 0.870 | lichen planus 3, acne 2 |
| skin diseases caused by warts | 39 | 0.385 | lichen planus 5, acne 3, nevus 3 |
| tinea | 893 | **0.158** | tinea corporis 159, lichen planus 125, scar 81 |
| tinea corporis | 323 | **0.251** | lichen planus 73, dermatitis/eczema 45, tinea 33 |
| urticaria | 52 | 0.519 | drug eruption 9, dermatitis/eczema 3 |
| vasculitis | 17 | 0.294 | lichen planus 5, drug eruption 3 |
| vitiligo | 601 | 0.745 | lichen planus 63, scar 35 |

The two catch-all attractors are **lichen planus** (soaks up dermatitis/eczema 185, tinea 125,
tinea corporis 73, psoriasis 71, vitiligo 63...) and **scar** (tinea 81, dermatitis 53, acne 39,
vitiligo 35). Both have very low audit agreement in Derm1M (0.350 and 0.225).

## Skin tone

| stratum | n | acc | balanced | macro-F1 |
|---|---|---|---|---|
| FST 3 | 957 | 0.4190 | 0.5259 | 0.4142 |
| FST 4 | 1,888 | 0.3824 | 0.4514 | 0.3391 |
| FST 5 | 926 | 0.3521 | 0.3109 | 0.2123 |
| FST 6 | 72 | 0.5417 | 0.4042 | 0.2211 |
| MST 4 | 108 | 0.4537 | 0.4672 | 0.2923 |
| MST 5 | 883 | 0.3613 | 0.4683 | 0.3682 |
| MST 6 | 1,397 | 0.4016 | 0.5068 | 0.3844 |
| MST 7 | 1,203 | 0.3766 | 0.3819 | 0.2852 |
| MST 8 | 247 | 0.4211 | 0.4249 | 0.1911 |
| MST 9 | 5 | 0.4000 | 0.5000 | 0.0500 |

Caveat: class composition differs across tone strata, so this is descriptive, not a controlled
fairness test. FST 6 (n=72) and MST 9 (n=5) are tiny.

## Findings

1. On Indian clinical images the Derm1M-trained probe performs far above chance
   (balanced 0.472 vs 0.050; macro-F1 0.363) and the deployed 38-class head gets 0.338 acc
   vs 0.228 majority. Balanced accuracy drops 0.557 -> 0.472 from the in-domain reference.
2. The weak classes are exactly the noisy Derm1M classes (audit: tinea 0.125,
   tinea corporis 0.325, dermatitis/eczema 0.388, psoriasis 0.475, lichen planus 0.350,
   scar 0.225): the probe collapses large classes into lichen planus / scar.
3. Large classes (tinea 893, dermatitis 709, tinea corporis 323, psoriasis 227) fail;
   alopecia, scar, herpes zoster, vitiligo, acne, lichen planus do well.
4. Next: E15 - DermaCon-trained ceiling (subject-grouped CV + official split) with cached
   features, to separate "Derm1M label noise" from "encoder limit" on this domain.

## Reproduce

```
python e13_dermacon_map.py --root E:\SkinShield\datasets\DermaCon-IN
python e14_dermacon_eval.py --root E:\SkinShield\datasets\DermaCon-IN
```
