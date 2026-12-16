# E30 / E31 - duplicate and leakage audit of the final image-only numbers

Date: 17 Dec 2026. Machine: college PC. Code: `e30_leak_check.py` (commit `9b01329`),
`e31_high_sim_inspect.py` (commit `4917dee`). Cached DermLIP cls12 features.
Question: are the final image-only numbers free of train/test overlap?

## E30 - max cosine of every eval row to each training source

| eval -> train source | median | p99 | max | >0.99 | >0.95 | NN same class |
|---|---|---|---|---|---|---|
| In-domain -> Derm1M train | 0.901 | 1.000 | 1.000 | **304** | **2,189** | 0.420 |
| DermaCon test -> Derm1M train | 0.829 | 0.895 | 0.912 | 0 | 0 | 0.206 |
| DermaCon test -> DermaCon train | 0.898 | 0.954 | 0.979 | 0 | 13 | 0.593 |
| DermaCon test -> DERM train | 0.709 | 0.818 | 0.891 | 0 | 0 | 0.009 |
| MILK -> Derm1M train | 0.887 | 0.939 | 0.959 | 0 | 15 | 0.250 |
| MILK -> DermaCon train | 0.800 | 0.867 | 0.894 | 0 | 0 | 0.071 |
| MILK -> DERM train | 0.860 | 0.914 | 0.935 | 0 | 0 | 0.442 |

Also: MILK isic_ids intersect DERM12345 = 0 (all 10,480 rows); DermaCon official split has
0 subject overlap (E12/E13); in-domain sealed split is cluster-grouped by
source + video-stem (E0/E0c).
External beds: **no >0.99 duplicates**; only borderline >0.95 pairs (DermaCon 13 = 1.7%,
MILK 15 = 0.3%).

## E31 - what the in-domain high-similarity pairs are

For >0.99 pairs (n=304):
- same cluster 0 (split rule holds by its definition), same source 303, same video-stem 0,
  same v3 class 263 (86.5%), mean sim 0.9972.
- Examples: isic2017 vs isic2018 copies of the same file (`ISIC-0000204`,
  `ISIC-0014979`), IIYI same-case exposures (`1841_1` vs `1841_2`), same-name image series
  (`schamberg-disease-74` vs `-42`, `Lichen-Planus-Drug-6` vs `drug-lichenoid-eruption-6`
  - different labels!), twitter numeric codes.
So they are cross-filename near-duplicates / same-case images; the cluster key
(source + video-stem) did not catch images whose filenames differ.

Accuracy of the final model by similarity band:

| band | n | acc | bal | macro-F1 |
|---|---|---|---|---|
| >0.99 | 304 | 0.6316 | 0.6041 | 0.5380 |
| 0.95-0.99 | 1,885 | 0.6154 | 0.6205 | 0.5722 |
| <=0.95 | 11,981 | 0.3824 | 0.4427 | 0.3872 |

In-domain metrics:
- full (14,170): acc 0.4188, bal 0.4780, F1 0.4240
- excluding >0.99 (13,866): acc 0.4141, bal 0.4737, F1 0.4195
- excluding >0.95 (11,981): acc 0.3824, bal 0.4427, F1 0.3872

## Consequences

1. **External numbers (DermaCon-IN, MILK10k) survive the audit unchanged** - no >0.99
   duplicates against any training source, no ID/subject overlap. The final table for those
   stands.
2. **The in-domain number is inflated by near-duplicate test rows.** Quote the de-duplicated
   value: excluding >0.95, top-1 38.24% / balanced 44.27% / macro-F1 38.72% (or 41.41 /
   47.37 / 41.95 if only >0.99 twins are removed). Full-set 41.88 / 47.80 / 42.40 should
   carry the de-dup qualifier.
3. The in-domain labels are also noise-capped (audit 45.9% strict agreement / 52.8%
   of-lesion) - the in-domain row is doubly qualified.
4. DermaCon has 13 borderline >0.95 pairs (within its own train) and MILK 15 (to Derm1M
   train); small (<=1.7% / 0.3%), non-duplicate; note them but no re-score needed.
5. Next (E32): report de-duplicated in-domain top-1/3/5 and per-class for the final model.
