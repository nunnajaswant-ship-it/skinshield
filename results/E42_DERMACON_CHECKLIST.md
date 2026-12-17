# E42 - DermaCon checklist-size ablation (how many descriptors does the form need?)

Date: 17 Dec 2026. Machine: college PC. Code: `e42_dermacon_checklist.py` at commit `bf49a8d`.
DermaCon-IN shared-19 official split (train 3,093 / test 750). Fixed metadata tokens
(age, sex, body-site tokens, FST, Monk) + top-k of the 47 descriptors selected on train by
frequency or mutual information (MI). LR C=1 balanced; image = final 37-class E28-B model
restricted-19 (refit); fusion at fixed w=0.5 (not re-tuned per k - at small k the optimal w
is smaller, see E41).

## Descriptor choices

- frequency top-12: Plaque, Pigmented, Erythema, Scale, Patch, Papule,
  White (Hypopigmentation), Erosion, Vesicle, Crust, Hair Patch, Pustule
- MI top-12: Plaque, White (Hypopigmentation), Patch, Papule, Pigmented, Scale,
  Hair Patch, Erythema, Vesicle, Comedo, Lichenification, Scar
- image-only reference (restricted-19): acc 0.6573, balanced 0.4695, F1 0.4535

## Results (test)

| k | freq meta F1 | freq fused acc / bal / F1 | MI meta F1 | MI fused acc / bal / F1 |
|---|---|---|---|---|
| 0 | 0.1691 | 0.6293 / 0.4504 / 0.3940 | 0.1691 | 0.6293 / 0.4504 / 0.3940 |
| 5 | 0.3018 | 0.6827 / 0.4760 / 0.4255 | 0.2824 | 0.6867 / 0.4541 / 0.4075 |
| 10 | 0.3498 | 0.7013 / 0.5045 / 0.4596 | 0.3572 | 0.7067 / 0.5220 / 0.4764 |
| 15 | 0.4152 | 0.7200 / 0.5524 / 0.5096 | **0.4867** | **0.7360 / 0.5973 / 0.5584** |
| 25 | 0.5057 | 0.7400 / 0.6044 / 0.5579 | 0.5266 | 0.7547 / 0.6310 / 0.5885 |
| 47 | 0.5554 | 0.7613 / 0.6498 / 0.6034 | 0.5554 | 0.7613 / 0.6498 / 0.6034 |

Meta-only at k: freq 0.5507/0.6013/0.6293/0.6587/0.6907 acc for k=5..47;
MI 0.5467/0.5907/0.6320/0.6693/0.6907 acc (balanced for MI k=15 0.5497, k=25 0.5959, k=47 0.6283).

## Reading

- **More descriptors monotonically help**, and MI selection is more efficient than frequency:
  MI k=15 fused balanced .5973 / F1 .5584 (vs frequency k=25 .6044/.5579) - about 15
  descriptors recover most of the gain; MI k=25 .6310/.5885 is close to all 47 (.6498/.6034).
- The form-friendly top items are morphology terms a health worker can tick: Plaque, Patch,
  Papule, Pigmented, Scale, White (hypopigmentation), Erythema, Vesicle, Hair Patch, Comedo,
  Lichenification, Scar, ...
- Caveat: w fixed at 0.5 here (small-k rows understate the achievable fusion, E41 showed
  optimal w=0.2 at k=0); descriptors are dermatologist annotations of the same images;
  official test used for selection-dependent sweep (dev).
- Practical take-away: a deployable structured triage form = 6 symptom flags + age + sex +
  body site (+ diameter/FST optional) + ~15-item visual descriptor checklist.
