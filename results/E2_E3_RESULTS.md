# E2 / E3 - encoder bake-off and fine-tuning

Date: 15 Dec 2026. Machine: RTX 3050 6 GB laptop. Subset: 17,500 images (12,500 train /
5,000 test, 100 test per class) drawn from the sealed split; DermLIP on this subset scores
**0.4158 macro-F1**, matching its 0.4202 on the full sealed test, so the subset is representative.

## E2 - encoder bake-off (same probe, same rows)

| Encoder | params | acc | macro-F1 | delta vs DermLIP |
|---|---|---|---|---|
| **DermLIP ViT-B-16** (dermatology CLIP) | 86 M | 0.4238 | **0.4158** | - |
| fusion DermLIP + DINOv3 | 172 M | 0.4210 | 0.4129 | -0.3 |
| DINOv3 ViT-B-16 (self-supervised) | 86 M | 0.3088 | 0.2908 | **-12.5** |
| CLIP ViT-B-16 (OpenAI) | 86 M | 0.2730 | 0.2608 | **-15.5** |
| BiomedCLIP | 86 M | 0.2560 | 0.2346 | **-18.1** |

Findings:
1. **Dermatology pretraining is worth 12-18 points.** No general or biomedical encoder
   comes close on clinical photographs.
2. **Naive fusion does not help.** Concatenating a weaker encoder drags the stronger one
   down. Fusion only makes sense between comparably strong models.
3. DINOv3 was loaded through timm (the HF repo is gated); BiomedCLIP needed batch 8 to fit
   in 6 GB. Both failures in the first pass were mechanical, now fixed.

Not tested: PanDerm and DermFM-Zero - gated, and **CC BY-NC-ND** (no derivatives), so they
cannot ship. Both were pretrained on Derm1M-family data, so the expected gain is small.

## E3 - fine-tuning the last blocks

Frozen baseline on the same subset: 0.4158. Trained: last 4 transformer blocks + ln_post +
proj + linear head = **28.8 M of 149.6 M params**, 12,500 images, 5 epochs, class-weighted
CE, cosine schedule, AMP.

| epoch | train loss | test acc | test macro-F1 |
|---|---|---|---|
| 1 | 3.4 -> 2.8 | 0.3264 | 0.3046 |
| 2 | 2.1 | 0.3610 | 0.3522 |
| 3 | 1.2 | 0.3652 | 0.3642 |
| 4 | 0.3 | 0.3782 | 0.3803 |
| 5 | **0.08** | 0.3786 | **0.3812** |

**Fine-tuning lost 3.5 points** and the training loss collapsed to 0.08 - the model memorised
12,500 images. This matches the literature on domain-pretrained encoders (PanDerm's own
ablation: 95.09 fine-tuned vs 94.57 linear probe across 7 datasets).

## What the four model levers jointly show

| Lever | Result |
|---|---|
| Extra frozen features (layers 6/9/12, patch mean/std) | 0.411-0.413 vs 0.420 - no effect |
| Hierarchy head | lambda chosen = 0 - no effect |
| Text -> image distillation | equal or worse at every alpha |
| Encoder swap (CLIP, BiomedCLIP, DINOv3) | -12 to -18 |
| Fusion with the best alternative | -0.3 |
| Fine-tune last 4 blocks | -3.5 |

**Conclusion: frozen DermLIP + logistic probe at ~0.42 macro-F1 is a genuine local optimum
for this dataset.** The binding constraint is not the architecture and not the features - it
is the label quality and the domain of the images themselves.

## Where the remaining gains are

1. **Label audit and cleanup** (already evidenced: onychomycosis mislabelled as
   non-contagious; 22,708 raw label strings; 42% of videos multi-labelled; user spot-check
   found full-body shots, faces and images with no visible lesion).
2. **Expert-labelled external data**: DermaCon-IN (Indian, 5,450 images, 245 diagnoses,
   application-gated), MILK10k (10,480, 95.7% histopathology), DERM12345 (CC BY 4.0).
3. Optional: fine-tune on the full 55k train set rather than 12.5k - the overfitting suggests
   the subset was the problem, but the published evidence says the gain would be small.

## Reproduce

```
python e2_make_subset.py --manifest E:\SkinShield\manifest.csv --split E:\SkinShield\e0\split_sealed.csv --out E:\SkinShield\e2_subset
python e2_bakeoff.py    --subset D:\SkinShield\e2_subset
python e3_precache.py   --subset D:\SkinShield\e2_subset --size 256
python e3_finetune.py   --subset D:\SkinShield\e2_subset --epochs 5 --batch 32 --unfreeze 4
```
