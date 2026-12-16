# E20 - non-linear MLP probe vs logistic probe on frozen DermLIP cls12

Date: 16 Dec 2026. Machine: college PC. Code: `e20_mlp_probe.py` at commit `108da3a`.
Cached features only; no image work.

## Protocol

Torch MLP: 512 -> 256 -> K, GELU, dropout 0.3, AdamW (lr 1e-3, weight decay 1e-2),
cosine schedule over 40 epochs, batch 128, class-weighted cross-entropy, seed 0.
Compared against the logistic probe (C=3, balanced) on the same features and rows.

| benchmark | logistic | MLP |
|---|---|---|
| DermaCon-IN 20-class subject-grouped 5-fold OOF (n=3,843) | **0.5852 / 0.5748 / 0.4558** | 0.5431 / 0.5474 / 0.4250 |
| DermaCon-IN official split (train 3,093 -> test 750) | **0.5427 / 0.4640 / 0.3897** | 0.5107 / 0.4358 / 0.3715 |
| MILK 7-class (train our 11,369 rows, test 4,635) | **0.6291** / 0.5193 / **0.4139** | 0.6220 / **0.5234** / 0.4085 |

MLP MILK per-class recall: BCC 0.706, dermatofibroma 0.846, hemangioma 0.382, melanoma
0.336, nevus 0.823, seborrheic keratosis 0.000, SCC 0.570.
MLP fold scores (DermaCon OOF): acc 0.5306 / 0.5716 / 0.5371 / 0.5384 / 0.5378;
balanced 0.568 / 0.592 / 0.589 / 0.550 / 0.479.

## Finding

The MLP does not beat the logistic probe: it is worse on DermaCon OOF (-4.2 pp acc, -2.7 pp
balanced, -3.1 pp macro-F1), worse on the DermaCon official split, and on MILK it trades
accuracy and macro-F1 for a +0.4 pp balanced. The logistic probe stays the best classifier
head. Together with E1-E3 (extra layers, patch stats, hierarchy, text distillation, encoder
swap, fusion, fine-tune) every tested model-side lever is at or below the linear probe on
frozen DermLIP features. The model is at its frozen-feature ceiling; further real gains
need data (clean clinical SK/melanoma, cleaner labels) or encoder fine-tuning on clean data
with a GPU.

## Reproduce

```
python e20_mlp_probe.py
```
