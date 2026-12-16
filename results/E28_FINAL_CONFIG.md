# E28 - full integration in the 37-class v3 model (offsets + SK text boost)

Date: 17 Dec 2026. Machine: college PC. Code: `e28_final_sk_boost.py` at commit `3372d01`.
v3 labels (37 classes), cached features + DermLIP text encoder.
E25 offsets (DF -2.0, melanoma +1.0) are applied in all rows; SK boost = lambda * z
(z = standardised text margin for SK on MILK, mean -0.0224, sd 0.0169).

| model / lambda | in-domain acc / bal / F1 | DermaCon all | shared-19 acc / bal / F1 | MILK head acc |
|---|---|---|---|---|
| A (combined x5) + offsets, lam 0 | 0.4259 / 0.4846 / 0.4334 | 0.6415 | 0.6507 / 0.4574 / 0.4459 | 0.6110 |
| A, lam 1 | 0.4215 / 0.4827 / 0.4300 | 0.6415 | 0.6507 / 0.4574 / 0.4467 | 0.6134 |
| A, lam 2 | 0.4194 / 0.4812 / 0.4284 | 0.6415 | 0.6493 / 0.4571 / 0.4481 | 0.6039 |
| B (A + DERM12345 x1) + offsets, lam 0 | 0.4205 / 0.4787 / 0.4254 | 0.6415 | 0.6507 / 0.4592 / 0.4462 | 0.6438 |
| **B, lam 0.5** | 0.4188 / 0.4780 / 0.4240 | 0.6415 | 0.6507 / 0.4592 / 0.4462 | **0.6462** |
| B, lam 1 | 0.4170 / 0.4769 / 0.4225 | 0.6415 | 0.6507 / 0.4592 / 0.4469 | 0.6419 |
| B, lam 2 | 0.4145 / 0.4749 / 0.4206 | 0.6415 | 0.6493 / 0.4589 / 0.4479 | 0.6162 |

## Reading

- In the 37-class head the SK text boost is a marginal effect given the offsets are already
  on: B lam 0.5 gives +0.24 pp MILK head (0.6438 -> 0.6462) and costs 0.14 pp in-domain F1;
  lam 2 costs accuracy (-2.8 pp) for SK recall. (The big SK gain was in the task-specific
  7-class probe: E27 DERM lam 2 -> macro-F1 0.5006, SK F1 0.322, acc 0.6716, bal 0.5382.)
- The best 37-class config on external numbers is **B + offsets + SK boost lam 0.5**:
  DermaCon all 0.6415, shared-19 0.6507 acc / 0.4592 balanced / 0.4462 macro-F1,
  MILK head 0.6462.
- In-domain (noisy-label) is 0.4188 / 0.4780 / 0.4240 - ~1.0 pp below the E23 A-no-offset
  config (0.4318 / 0.4960 / 0.4395). That is the price of the offset/boost choices on the
  label-noise-capped metric.

## Final recommended configuration (17 Dec 2026)

- Features: frozen DermLIP ViT-B-16 `cls12_proj` (512-d, l2).
- Taxonomy: **v3** (37 classes; active core 34; quarantined: syphilis, cellulitis,
  neurofibromatosis).
- Training: v3 Derm1M sealed-train (53,800) + DermaCon-IN official train (3,156) x5
  + DERM12345 7-class official-train (9,612) x1. Balanced logistic, C=3.
- Post-hoc: log-prob offsets DF -2.0 / melanoma +1.0; SK text-margin boost lambda 0.5
  (constants from training data needed for deployment; current z from MILK dev stats).
- Final metrics (this config):
  - **DermaCon-IN official test:** all-mapped acc 0.6415; shared-19 acc 0.6507, balanced 0.4592, macro-F1 0.4462
  - **MILK10k clinical (7 classes):** 37-class head accuracy 0.6462; task-specific 7-class probe (same recipe + lam 2) acc 0.6716 / bal 0.5382 / macro-F1 0.5006
  - **In-domain Derm1M v3 sealed test (37 classes):** 0.4188 / 0.4780 / 0.4240 (label-noise capped; audit 45.9% strict agreement)
- Caveats: offsets/lambda tuned on MILK (dev) - MILK gains partly in-sample; z
  standardisation uses MILK margin stats; v2 remains the reference for E0-E22 reproduction.
