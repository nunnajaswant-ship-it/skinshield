# E23 - taxonomy v3 applied: tinea corporis merged into tinea

Date: 16 Dec 2026. Machine: college PC. Code: `e23_v3_apply.py` (+ `labels_v3.py`) at
commit `3815954`. Cached features.
v3 label space: 37 classes (v2 38 - 1 merge), 34-class active core (3 quarantined:
syphilis, cellulitis, neurofibromatosis).

## v2 -> v3 comparison (default combined x5 probe retrained with v3 labels)

| metric | v2 (E17/E21) | v3 (E23) | delta |
|---|---|---|---|
| in-domain sealed test (all classes), acc | 0.4308 | **0.4318** | +0.10 pp |
| in-domain, balanced | 0.4908 | **0.4960** | +0.52 pp |
| in-domain, macro-F1 | 0.4382 | **0.4395** | +0.13 pp |
| in-domain, active-core-34 acc / bal / F1 | - | 0.4255 / 0.4874 / 0.4127 | - |
| DermaCon official test, all-mapped acc | 0.5815 | **0.6428** | **+6.13 pp** |
| DermaCon official test, shared classes acc | 0.5893 (20) | **0.6520** (19) | +6.27 pp |
| DermaCon shared, balanced | 0.4553 | 0.4521 | -0.32 pp |
| DermaCon shared, macro-F1 | 0.4527 | 0.4495 | -0.32 pp |
| MILK 7-class head accuracy | 0.5853 | 0.5817 | -0.36 pp |

## Per-class on DermaCon v3 shared-19 (official test, n=750)

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| drug eruption | 5 | 0.000 | 0.000 | 0.000 |
| impetigo | 4 | 0.000 | 0.000 | 0.000 |
| lichen planus | 14 | 0.000 | 0.000 | 0.000 |
| vasculitis | 1 | 0.000 | 0.000 | 0.000 |
| folliculitis | 5 | 0.200 | 0.143 | 0.167 |
| scar | 4 | 0.500 | 0.125 | 0.200 |
| epidermolysis bullosa | 6 | 0.167 | 0.500 | 0.250 |
| skin diseases caused by warts | 7 | 0.429 | 0.429 | 0.429 |
| dermatitis / eczema | 156 | 0.353 | 0.663 | 0.460 |
| nevus | 7 | 0.429 | 0.750 | 0.545 |
| psoriasis | 37 | 0.514 | 0.633 | 0.567 |
| hemangioma | 9 | 0.444 | 0.800 | 0.571 |
| scabies | 54 | 0.741 | 0.533 | 0.620 |
| urticaria | 9 | 0.556 | 0.833 | 0.667 |
| **tinea (merged, 893+323)** | **224** | **0.763** | **0.731** | **0.747** |
| herpes zoster | 8 | 0.750 | 0.750 | 0.750 |
| vitiligo | 111 | 0.865 | 0.828 | 0.846 |
| acne | 66 | 0.924 | 0.803 | 0.859 |
| alopecia | 23 | 0.957 | 0.786 | 0.863 |

## Reading

- The tinea family goes from F1 0.611 (tinea) + 0.367 (tinea corporis) to **0.747**
  merged; DermaCon overall accuracy jumps +6.1 pp (0.5815 -> 0.6428) - the cross-confusion
  (34 + 18 errors in the 38-class head) disappears.
- Balanced accuracy and macro-F1 are flat (-0.3 pp) - merging reduces the class count and
  trades a little per-class balance, exactly as E16 predicted; the accuracy gain is the
  practical benefit for a 37-class product metric.
- In-domain improved slightly (+0.5 pp balanced, +0.13 F1), MILK head -0.36 pp (noise).
- Other remaining failures are unchanged: lichen planus 0/14, drug eruption 0/5,
  impetigo 0/4, vasculitis 0/1, folliculitis .17, scar .20, EB .25 (tiny n), and the
  precision problems on MILK (DF precision 0.090, SCC .378, melanoma recall .342).

**Decision: adopt v3 (37 classes) as the working taxonomy; keep v2 for reproducing
E0-E22. Report active-core-34 metrics separately from the 3 quarantined classes.**
