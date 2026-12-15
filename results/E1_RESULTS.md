# E1 - image-only feature experiments on the sealed split

Date: 15 Dec 2026. Machine: college PC (i9, CPU only). Encoder: DermLIP ViT-B-16, frozen.
Split: sealed E0 (train 63,323 / test 16,529; all 50 classes in both; zero cluster overlap).
Metric: macro-F1 unless stated. Detection floor on this test set: ~1.3 points.

## Features extracted in one pass (E1)

For every image: cls12_proj (512, the baseline feature), cls6 / cls9 (768 each),
patch mean / std at layer 12 (768 each), and de-leaked text (512, reference only).

## Variant comparison (image only)

| Variant | acc | balanced | macro-F1 |
|---|---|---|---|
| **A** cls12 (baseline) | 0.4243 | 0.4493 | **0.4202** |
| B layers 6+9+12 | 0.4176 | 0.4432 | 0.4131 |
| C B + patch mean/std | 0.4167 | 0.4422 | 0.4110 |
| D C + de-leaked text (reference) | 0.6144 | 0.6379 | 0.6132 |
| E hierarchy head (lambda chosen on val = 0.00) | 0.4243 | 0.4493 | 0.4202 |

**Reading.** B and C are inside the noise floor: multi-layer and patch statistics add
nothing over the projected CLS. The hierarchy head selected lambda = 0 on validation, i.e.
the parent-family model never helped. Free feature levers are exhausted for this encoder.

## Top-k, image only, sealed test (50 classes)

| k | accuracy | macro | random |
|---|---|---|---|
| 1 | 0.4243 | 0.4507 | 0.0200 |
| 3 | 0.6325 | 0.6528 | 0.0600 |
| **5** | **0.7232** | **0.7365** | 0.1000 |
| 10 | 0.8452 | - | 0.2000 |

Worst five classes by top-5 recall: psoriasis (top-1 0.072 / top-5 0.398),
irritated seborrheic keratosis (0.047 / 0.423), vascular (0.286 / 0.545),
cyst (0.232 / 0.561), basal cell carcinoma (0.301 / 0.597).
Per-class file: `e1/per_class_topk.csv` on the machine.

## Distillation: text teacher -> image student (failed)

De-leaked text-only teacher on the 3-way split: acc 0.5428, macro-F1 0.5398.
Image student: LR baseline 0.4194 macro-F1; PyTorch students with KL to teacher were
equal or worse at every alpha (0.0 / 0.5 / 1.0). A 0.54 teacher cannot lift a 0.42 student.

## Label surgery (e1_labelmap.py)

Dropped: proliferations, systemic disease, cyst, vascular, ulcer, nail disease,
keratosis, onychomycosis (a fungal infection - wrong side of the triage gate).
Merged: allergic contact dermatitis + contact dermatitis + dermatitis + eczema -> one;
seborrheic keratoses + irritated SK -> one; bullous pemphigoid + bullous disease -> one.

| | classes | acc | balanced | macro-F1 |
|---|---|---|---|---|
| original labels, same rows | 42 | 0.4464 | 0.4713 | 0.4434 |
| cleaned / merged | 38 | 0.4416 | **0.5001** | **0.4502** |

Balanced accuracy +2.9 pp (above the noise floor); macro-F1 +0.68 pp (below it).
Adopt the cleaned taxonomy on validity grounds and as the reported evaluation.

## Split now in force (e0c)

`split_3way.csv`: train 55,158 / val 8,165 / test 16,529; all 50 classes present in all
three; zero cluster overlap; test identical to E0 (sha256 fa9430df...).

## What this establishes

1. The frozen DermLIP representation is the ceiling for this probe: 0.420 macro-F1,
   0.72 top-5, on a leak-free, duplicate-free sealed split.
2. The next material gain (+5-12 pp) requires a different encoder (PanDerm, DermFM-Zero,
   DINOv3) - the bake-off - or external expert-labelled data (DermaCon-IN, MILK10k).
3. The cleaned 38-class taxonomy is the defensible label set; the raw 50-class list
   contains one outright mislabel, four duplicate classes and eight non-disease buckets.

## Runs, for reproducibility

`e1_extract.py` -> `e1_train.py` (A-E) -> `e1_topk.py` -> `e1_distill.py` -> `e1_labelmap.py`
All read `E:\SkinShield\e1\*.npy` and `E:\SkinShield\e0\split_*.csv`.
