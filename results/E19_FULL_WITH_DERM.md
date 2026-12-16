# E19 - full 38-class combined model + DERM12345 at low weight

Date: 16 Dec 2026. Machine: college PC. Code: `e19_full_with_derm.py` at commit `a7906dc`.
Cached features; no image work.

Reference E17 "combined x5" = Derm1M sealed train (53,800 rows) + DermaCon official train
(3,156 rows) x5, 38-class balanced logistic probe (C=3).
Variants add DERM12345 official train rows mapped to v2 (7 MILK classes: 9,612 rows:
nevus 7,952, SK 486, BCC 338, melanoma 318, SCC 241, DF 144, hemangioma 133) with sample
weight w.

| model | in-domain acc / bal / macro-F1 | DermaCon all-mapped acc | DermaCon shared-20 acc / bal / F1 | MILK 38-head acc |
|---|---|---|---|---|
| E17 combined x5 (reference) | 0.4308 / 0.4908 / 0.4382 | 0.5815 | 0.5893 / 0.4553 / 0.4527 | 0.5853 |
| + DERM12345 w=0.25 | 0.4284 / 0.4878 / 0.4354 | 0.5867 | 0.5947 / 0.4507 / 0.4442 | 0.5983 |
| + DERM12345 w=0.5 | 0.4260 / 0.4858 / 0.4334 | 0.5815 | 0.5893 / 0.4469 / 0.4423 | 0.6060 |
| + DERM12345 w=1 | 0.4260 / 0.4860 / 0.4325 | 0.5802 | 0.5880 / 0.4408 / 0.4383 | **0.6076** |
| + DERM12345 w=2 | 0.4236 / 0.4830 / 0.4292 | 0.5776 | 0.5853 / 0.4381 / 0.4335 | 0.6011 |

## Findings

1. DERM12345 is a small **tumour-class trade**: at w=1 MILK 38-class head accuracy rises
   +2.2 pp (0.5853 -> 0.6076), but DermaCon shared-20 balanced falls -1.5 pp and in-domain
   macro-F1 -0.6 pp. At w=0.25 the trade is milder (MILK +1.3 pp, DermaCon all-mapped acc
   +0.5 pp, shared-20 balanced -0.5 pp, in-domain F1 -0.3 pp).
2. No weight improves DermaCon shared-20 balanced/F1. The default 38-class model stays
   **E17 combined x5**; the DERM12345-augmented model is an optional tumour-focused variant.
3. Decision rule: use E17 combined x5 for the reported 38-class model; mention the DERM12345
   variant only if the committee prioritises the 7 lesion classes (MILK).

## Reproduce

```
python e19_full_with_derm.py
```
