# E26 - E25 offsets carried into the 37-class v3 model

Date: 17 Dec 2026. Machine: college PC. Code: `e26_v3_offsets.py` at commit `93c850c`.
Cached features. Models (v3 labels): A = combined x5 (ours 53,800 + DermaCon official train
3,156 x5); B = A + DERM12345 7-class train rows x1 (9,612). Offsets: DF -2.0, melanoma +1.0
in log-prob space (same as E25).

| config | in-domain acc / bal / F1 | DermaCon all-mapped acc | DermaCon shared-19 acc / bal / F1 | MILK 7-class head acc |
|---|---|---|---|---|
| A, no offset (E23) | 0.4318 / 0.4960 / 0.4395 | 0.6428 | 0.6520 / 0.4521 / 0.4495 | 0.5817 |
| A + offsets | 0.4259 / 0.4846 / 0.4334 | 0.6415 | 0.6507 / 0.4574 / 0.4459 | **0.6110** |
| B, no offset | 0.4263 / 0.4903 / 0.4332 | 0.6402 | 0.6493 / 0.4461 / 0.4418 | 0.6056 |
| **B + offsets** | 0.4205 / 0.4787 / 0.4254 | 0.6415 | 0.6507 / **0.4592** / 0.4462 | **0.6438** |

## Reading

- Offsets leave DermaCon essentially unchanged on accuracy (0.6428 -> 0.6415) and lift
  shared-19 balanced (+0.5 to +0.7 pp) while macro-F1 slips ~0.3-0.4 pp; in-domain gives back
  0.6-1.4 pp F1 (noisy-label metric).
- MILK head accuracy gains most: A +2.9 pp (0.5817 -> 0.6110), B +6.2 pp over A-no-offset
  (0.6438; B +3.8 pp over B-no-offset). This is the DF sink fix + melanoma recall lift
  measured at the 37-class head level.
- B + offsets has the best external numbers (MILK .6438, DermaCon shared balanced .4592)
  at the cost of ~0.5 pp in-domain vs A + offsets.
- Caveat: offsets were picked on MILK (E25), so MILK gains are partly in-sample. DermaCon
  barely contains DF/melanoma, so the offset decision rests on MILK + the in-domain trade.

Candidate defaults:
- **A + offsets** - conservative: keeps DermaCon acc .6415 / shared bal .4574, MILK head
  .6110, in-domain .4334 F1.
- **B + offsets** - best external: DermaCon .6415 / .4592, MILK head .6438, in-domain
  .4254 F1.
- A no-offset remains the E23 published reference (in-domain 0.4395, MILK .5817).
