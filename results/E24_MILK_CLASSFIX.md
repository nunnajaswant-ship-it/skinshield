# E24 - targeted MILK class fixes: class weights and DERM12345

Date: 16 Dec 2026. Machine: college PC. Code: `e24_milk_classfix.py` at commit `f320266`.
Cached features. Base = E21 recipe (our 7-class 11,369 + DermaCon 7-class 35 x5).

## Variants (MILK 7-class, n=4,635)

| variant | acc | balanced | macro-F1 | DF r / p / f1 (pred n) | MEL r / p / f1 | SCC f1 | hem f1 | SK r |
|---|---|---|---|---|---|---|---|---|
| base (E21) | 0.6263 | 0.5183 | 0.4108 | 0.86 / 0.09 / 0.163 (500) | 0.34 / 0.61 / 0.438 | 0.442 | 0.353 | 0.00 |
| DF x0.5 | 0.6272 | 0.5186 | 0.4112 | 0.86 / 0.09 / 0.163 (501) | .34/.62/.438 | .442 | .353 | 0 |
| DF x0.25 | 0.6268 | 0.5190 | 0.4113 | 0.86 / 0.09 / 0.162 (503) | .34/.62/.438 | .444 | .353 | 0 |
| DF x0.1 | 0.6263 | 0.5184 | 0.4106 | 0.86 / 0.09 / 0.162 (505) | .34/.61/.434 | .446 | .353 | 0 |
| MEL x2 | 0.6261 | 0.5159 | 0.4097 | 0.85 / 0.09 / 0.162 (492) | .34/.60/.437 | .442 | .348 | 0 |
| MEL x3 | 0.6265 | 0.5157 | 0.4096 | 0.85 / 0.09 / 0.163 (489) | .34/.60/.435 | .444 | .348 | 0 |
| + DERM12345 x1 | **0.6509** | **0.5317** | **0.4163** | 0.85 / 0.10 / 0.173 (456) | .35/.58/.433 | .416 | .327 | .02 |
| + DERM x1, DF x0.25 | 0.6507 | 0.5316 | 0.4160 | 0.85 / 0.10 / 0.172 (460) | .34/.57/.429 | .416 | .327 | .02 |
| + DERM x1, DF x0.1 | 0.6511 | 0.5311 | 0.4157 | 0.85 / 0.10 / 0.172 (459) | .34/.57/.429 | .415 | .327 | .02 |

Best by macro-F1: + DERM12345 x1 (0.6509 / 0.5317 / 0.4163).
Per-class: BCC .801/.812/.807; DF .846/.096/.173; hem .529/.237/.327; melanoma
.347/.576/.433; nevus .759/.684/.719; SK .021/.389/.039; SCC .420/.413/.416.

## Findings

1. **DF sample-weight multipliers do nothing** (500 -> 505 predictions at x0.1; F1 flat).
   The DF false positives are not a class-weight artefact. Within-MILK CV also has DF
   precision .21 (94 BCC -> DF), so it is partly intrinsic to the feature/class.
2. **Melanoma weight multipliers do nothing** to recall (0.34 flat, precision drops a bit).
3. **DERM12345 x1 lifts MILK overall**: acc +2.5 pp, balanced +1.3 pp, macro-F1 +0.55 pp -
   but DF precision stays 0.10, SCC F1 falls (.442 -> .416) and hemangioma too (.353 -> .327);
   SK remains ~0.
4. Next (E25): post-hoc logit-offset calibration for DF (and melanoma) on MILK - a
   decision-threshold fix, not a weight change - and check it against all 7 classes.
