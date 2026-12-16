# E27 - SK via zero-shot text margin (MILK 7-class)

Date: 17 Dec 2026. Machine: college PC. Code: `e27_milk_sk_text.py` at commit `c2c63b8`.
Cached features + DermLIP text encoder.

Base probes: E21 base and +DERM12345 x1, both with E25 offsets DF -2 / melanoma +1.
Boost: `SK log-prob += lambda * z`, where
margin = cos(x, T[SK]) - max_{c!=SK} cos(x, T[c]) over DermLIP class-name prompt
ensembles; z = standardised margin on MILK (mean -0.0210, sd 0.0171).

## Base probe (offsets on)

| lambda | acc | balanced | macro-F1 | SK recall | SK precision | SK F1 | SK pred |
|---|---|---|---|---|---|---|---|
| 0 | 0.6591 | 0.4944 | 0.4521 | 0.000 | 0.000 | 0.000 | 1 |
| 1 | 0.6604 | 0.4972 | 0.4591 | 0.021 | 0.467 | 0.039 | 15 |
| 2 | 0.6589 | 0.5117 | 0.4891 | 0.197 | 0.318 | 0.243 | 211 |
| 3 | 0.6380 | 0.5049 | 0.4859 | 0.362 | 0.234 | 0.284 | 526 |

## + DERM12345 x1 probe (offsets on)

| lambda | acc | balanced | macro-F1 | SK recall | SK precision | SK F1 | SK pred |
|---|---|---|---|---|---|---|---|
| 0 | 0.6850 | 0.5146 | 0.4611 | 0.018 | 0.316 | 0.033 | 19 |
| 0.25 | 0.6869 | 0.5185 | 0.4691 | 0.047 | 0.500 | 0.086 | 32 |
| 0.5 | 0.6889 | 0.5240 | 0.4801 | 0.094 | 0.508 | 0.159 | 63 |
| 1 | 0.6887 | 0.5343 | 0.4968 | 0.209 | 0.378 | 0.269 | 188 |
| **2** | 0.6716 | **0.5382** | **0.5006** | 0.400 | 0.269 | 0.322 | 505 |
| 3 | 0.6397 | 0.5232 | 0.4857 | 0.532 | 0.214 | 0.306 | 844 |

## Reading

- The text margin is a real, cheap SK fix: DERM lambda=2 gives SK F1 0.322 (was 0.033/0.000)
  and the best MILK macro-F1 0.5006 (base 0.4108, +9.0 pp) and balanced 0.5382 (best).
- lambda=1 keeps the best accuracy (.6887) while getting macro-F1 .4968 / balanced .5343.
- Lambda is tuned on MILK (dev) and z uses MILK margin stats - implementation note: for a
  deployable model fix the standardisation constants from training data.
- Next (E28): add the SK boost to the 37-class v3 model (A no DERM, B +DERM) with the E25
  offsets and check in-domain, DermaCon, MILK head.
