# E21 - per-class precision / recall / F1 of the current model (corrected)

Date: 16 Dec 2026. Machine: college PC. Code: `e21_failure_table.py` at commit `a2c0155`
(v1 had a label-index bug in the restricted probes; fixed - restricted probes now reproduce
E16/E17 exactly). Cached features.

## DermaCon-IN official test, shared 20 classes (n = 750)

- 38-class combined-x5 head: all-mapped accuracy 0.5815; shared-20 acc 0.5893 / bal 0.4553 / macro-F1 0.4527
- shared-20 restricted combined-x5 probe: acc 0.6000 / bal 0.5042 / macro-F1 0.4766

| class | n | rec20 | prec20 | f1_20 | rec38 | prec38 | f1_38 |
|---|---|---|---|---|---|---|---|
| drug eruption | 5 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| impetigo | 4 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| lichen planus | 14 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| vasculitis | 1 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 | 0.000 |
| folliculitis | 5 | 0.200 | 0.143 | 0.167 | 0.200 | 0.143 | 0.167 |
| scar | 4 | 0.750 | 0.231 | 0.353 | 0.500 | 0.133 | 0.211 |
| tinea corporis | 52 | 0.558 | 0.276 | 0.369 | 0.558 | 0.274 | 0.367 |
| skin diseases caused by warts | 7 | 0.429 | 0.333 | 0.375 | 0.429 | 0.429 | 0.429 |
| dermatitis / eczema | 156 | 0.314 | 0.742 | 0.441 | 0.314 | 0.721 | 0.438 |
| nevus | 7 | 0.429 | 0.600 | 0.500 | 0.429 | 0.750 | 0.545 |
| psoriasis | 37 | 0.514 | 0.613 | 0.559 | 0.487 | 0.643 | 0.554 |
| urticaria | 9 | 0.556 | 0.625 | 0.588 | 0.444 | 0.800 | 0.571 |
| tinea | 172 | 0.587 | 0.627 | 0.607 | 0.599 | 0.624 | 0.611 |
| scabies | 54 | 0.722 | 0.565 | 0.634 | 0.722 | 0.565 | 0.634 |
| hemangioma | 9 | 0.556 | 0.833 | 0.667 | 0.444 | 0.800 | 0.571 |
| herpes zoster | 8 | 0.875 | 0.778 | 0.824 | 0.750 | 0.750 | 0.750 |
| epidermolysis bullosa | 6 | 0.833 | 0.833 | 0.833 | 0.500 | 0.750 | 0.600 |
| vitiligo | 111 | 0.883 | 0.845 | 0.863 | 0.865 | 0.850 | 0.857 |
| acne | 66 | 0.924 | 0.824 | 0.871 | 0.909 | 0.833 | 0.870 |
| alopecia | 23 | 0.957 | 0.815 | 0.880 | 0.957 | 0.815 | 0.880 |

Top wrong predictions of the 38-class head: dermatitis/eczema -> tinea corporis 25, tinea 23,
scabies 13; tinea -> tinea corporis 34, dermatitis 10, scabies 7; tinea corporis -> tinea 18;
psoriasis -> tinea corporis 7, lichen planus 5.

## MILK10k locked test, 7 classes (n = 4,635), combined-x5 7-class probe

acc 0.6263 / balanced 0.5183 / macro-F1 0.4108.

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| seborrheic keratosis | 340 | 0.000 | 0.000 | 0.000 |
| dermatofibroma | 52 | 0.865 | **0.090** | 0.163 |
| hemangioma | 34 | 0.353 | 0.353 | 0.353 |
| melanoma | 450 | 0.342 | 0.609 | 0.438 |
| squamous cell carcinoma | 491 | 0.532 | 0.378 | 0.442 |
| nevus | 746 | 0.812 | 0.620 | 0.703 |
| basal cell carcinoma | 2,522 | 0.724 | 0.837 | 0.776 |

## What precision adds

- **MILK dermatofibroma is the false-positive sink**: recall 0.865 but precision 0.090 ->
  about 500 DF predictions, ~455 wrong. Its F1 is 0.163 despite high recall.
- **tinea corporis precision 0.276** (tinea 0.627) - the tinea pair swap together; adding
  the v3 merge is the direct fix.
- **SCC precision 0.378** and **melanoma recall 0.342** (precision 0.609) on MILK.
- **dermatitis/eczema** precision is fine (0.742) but recall 0.314 - it is conservative and
  misses ~2/3; the DermaCon-trained ceiling is 0.331, so this is a feature/class-breadth cap.
- Small n caveat: LP 14, drug eruption 5, impetigo 4, vasculitis 1, scar 4, EB 6, warts 7,
  nevus 7, zoster 8, urticaria 9, hemangioma 9, folliculitis 5 - per-class F1 here is noisy;
  use E14 full-set recall / E15 OOF ceilings as the robust reference.
