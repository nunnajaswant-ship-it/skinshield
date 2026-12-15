# E17 - full 38-class combined model: Derm1M + DermaCon-IN (x5)

Date: 15 Dec 2026. Machine: college PC. Code: `e17_full_combined.py` at commit `abb8863`.
Cached DermLIP cls12 features. DermaCon-IN = dev; MILK = locked external test.

## Protocol

Frozen DermLIP ViT-B-16 cls12 (l2-normalised) + balanced logistic probe (C=3).
- baseline: our sealed Derm1M train only (53,800 rows, 38 v2 classes)
- combined: + all DermaCon-IN official train rows mapped to v2 (3,156 rows), sample weight x5
  (3,156 rows across 34 of the 38 classes)

## Results

### 1. In-domain sealed test (38 classes, n = 14,170)

| model | acc | balanced | macro-F1 |
|---|---|---|---|
| Derm1M-only 38-class | 0.4420 | 0.5013 | 0.4514 |
| combined x5 38-class | 0.4308 | 0.4908 | 0.4382 |

### 2. DermaCon-IN official test (all mapped n = 767; shared-20 n = 750)

| model | all-mapped acc | shared-20 acc | shared-20 balanced | shared-20 macro-F1 |
|---|---|---|---|---|
| Derm1M-only 38-class head | 0.3025 | 0.2973 | 0.3074 | 0.3131 |
| **combined x5 38-class head** | **0.5815** | **0.5893** | **0.4553** | **0.4527** |
| reference: E14 Derm1M-only restricted-20 probe | - | 0.3573 | 0.4193 | 0.3596 |
| reference: E16 combined x5 restricted-20 probe | - | 0.6000 | 0.5042 | 0.4766 |

### 3. MILK locked test (7 classes, n = 4,635)

| model | 38-class head acc | 7-class restricted acc / balanced / macro-F1 |
|---|---|---|
| Derm1M-only | 0.5879 | 0.6291 / 0.5193 / 0.4139 |
| combined x5 | 0.5853 | 0.6263 / 0.5183 / 0.4108 |

7-class combined per-class recall: BCC 0.724, dermatofibroma 0.865, hemangioma 0.353,
melanoma 0.342, nevus 0.812, seborrheic keratosis 0.000, SCC 0.532 (same profile as baseline;
DermaCon contributes only 35 rows to these 7 classes).

## Findings

1. **The combined x5 38-class model is the current best model on Indian clinical data**:
   DermaCon official test all-mapped accuracy 0.3025 -> 0.5815 (+27.9 pp), shared-20 balanced
   0.3074 -> 0.4553, macro-F1 0.3131 -> 0.4527.
2. A task-specific 20-class probe is still stronger on shared-20 (balanced 0.504 vs 0.455) -
   the cost of keeping all 38 classes. Report both honestly.
3. MILK locked test is unchanged within noise (head 0.5879 -> 0.5853; restricted F1 0.4139 ->
   0.4108; SK recall still 0): adding DermaCon does not hurt tumour classes.
4. In-domain sealed test dips slightly (-1.1 pp acc, -1.3 pp macro-F1): DermaCon rows move the
   decision boundaries toward the cleaner Indian label distribution; Derm1M labels are known
   noisy (audit strict agreement 45.9%).
5. Next: E18 - DERM12345 (12,345 dermoscopy images, CC BY 4.0, 40 labels) as a clean source
   for the tumour classes (BCC 423, SCC 303 incl. Bowen, melanoma 400, SK 607, DF 180,
   hemangioma 166, nevus ~9,950).

## Reproduce

```
python e17_full_combined.py
```
