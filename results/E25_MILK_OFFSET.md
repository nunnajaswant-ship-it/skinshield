# E25 - post-hoc logit offsets on the MILK 7-class probe (DF and melanoma)

Date: 17 Dec 2026. Machine: college PC. Code: `e25_milk_offset.py` at commit `e047037`.
Cached features. Offsets applied in log-probability space: add offset to the class score.
Offsets chosen on MILK (dev).

## Model A - E21 base (our 7-class 11,369 + DermaCon 7-class 35 x5)

| config | acc | balanced | macro-F1 | DF r / p / f1 (pred) | MEL r / p / f1 |
|---|---|---|---|---|---|
| no offset | 0.6263 | 0.5183 | 0.4108 | .86/.09/.163 (500) | .34/.61/.438 |
| DF -1 | 0.6652 | 0.5179 | 0.4325 | .67/.17/.278 (200) | .35/.60/.441 |
| DF -2 | 0.6777 | 0.4944 | 0.4475 | .46/.35/.400 (68) | .35/.60/.443 |
| DF -3 | 0.6783 | 0.4778 | 0.4477 | .31/.59/.405 (27) | .35/.59/.439 |
| MEL +1 | 0.6147 | 0.5209 | 0.4140 | .83/.09/.166 (467) | .63/.41/.493 |
| **DF -2, MEL +1 (best by macro-F1)** | **0.6591** | **0.4944** | **0.4521** | .44/.40/.418 (58) | .66/.38/.479 |

Best per-class (A, DF-2/MEL+1): BCC .812; DF .418; hem .342; melanoma .479; nevus .659;
SK 0; SCC .454.

## Model B - base + DERM12345 x1

| config | acc | balanced | macro-F1 | DF r / p / f1 (pred) | MEL r / p / f1 |
|---|---|---|---|---|---|
| no offset | 0.6509 | 0.5317 | 0.4163 | .85/.10/.173 (456) | .35/.58/.433 |
| DF -1 | 0.6854 | 0.5186 | 0.4324 | .65/.17/.274 (196) | .36/.57/.439 |
| DF -2 | **0.6973** | 0.5087 | 0.4539 | .52/.37/.432 (73) | .36/.57/.440 |
| DF -3 | 0.6984 | 0.4829 | 0.4497 | .33/.59/.420 (29) | .36/.57/.441 |
| MEL +1 | 0.6425 | **0.5394** | 0.4252 | .83/.10/.177 (434) | .60/.43/.499 |
| **DF -2, MEL +1 (best by macro-F1)** | **0.6850** | **0.5146** | **0.4611** | .50/.41/.452 (63) | .61/.41/.489 |

Best per-class (B, DF-2/MEL+1): BCC .862/.822/.841; DF .500/.413/.452; hem .559/.224/.319;
melanoma .611/.408/.489; nevus .621/.718/.666; SK .018/.316/.033; SCC .432/.421/.427.

## Findings

1. **DF offset -2 fixes the sink**: 500 -> 58-73 DF predictions; DF F1 .163 -> .418 (A) /
   .452 (B); accuracy +5.1 pp (A) / +4.6 pp (B); macro-F1 +3.7 pp (A) / +3.8 pp (B).
   Balanced accuracy drops slightly (DF recall falls from .86 to .44-.52).
2. **Melanoma +1**: recall .34 -> .60-.66, precision .61 -> .41, F1 .438 -> .479-.489.
   Combined with DF -2 on B: acc .6850, balanced .5146, macro-F1 .4611 - the best MILK
   macro-F1 so far (base .4108 -> +5.0 pp), accuracy +5.9 pp.
3. Trade-offs: B + DF -2 alone has the highest accuracy .6973; B + MEL +1 alone has the
   highest balanced .5394. The DF-2/MEL+1 combination is the best macro-F1 compromise.
4. SK is still 0.00-0.03 (label semantics); hemangioma F1 falls with offsets (.353 -> .319).
5. Offsets are tuned on MILK (dev); next (E26) carry DF -2 / melanoma +1 into the 37-class
   v3 model and re-check DermaCon + in-domain + MILK head.
