# Making SkinShield image-dominant

**Problem.** In the field the only reliable input is the photograph. Patient-written
symptoms are vague, and our own leakage audit shows the text branch's apparent
strength came largely from captions that named the diagnosis. So the system must be
defensible on the image alone.

**Current honest position.** Image-only, 50 non-contagious conditions:
**0.4404 accuracy / 0.4311 macro-F1.** And that figure is measured on a split that
leaks (see below), so it is an upper bound.

**Target.** Image-only >= 0.55 accuracy at 224 px, inside the existing Jetson Nano
compute budget, with a measured FP16 parity check.

---

## 1. Before any modelling: the baseline is not honest yet

Measured on `Derm1M_v2_pretrain.csv` by reproducing the Stage 2 selection exactly
(top-50 non-infectious, `groupby.head(2000)`): 69,879 rows, 50 classes, test n = 13,963.

| Defect | Measured magnitude | Consequence |
|---|---|---|
| Video frames straddling the split | **16.7%** of rows (11,693) have a near-identical sibling on the other side | 0.4404 is inflated by an unknown amount |
| Videos carrying more than one class label | **1,006 / 2,389 (42.1%)** | label-noise floor on 50-class macro-F1 |
| Class x source dependence | Cramer's V = **0.30**; 10/50 classes are >=60% one source | source is learnable as a shortcut |
| Templated captions naming the parent category | **15.5%**; 70.9% contain the class token | residual text leakage in text/fused rows |
| `head(2000)` cap | first-2000-in-file-order, not a random sample | keeps contiguous frame runs; indefensible in a methods section |
| Split membership depends on dataframe row order | `train_test_split(d.index, ...)` | any manifest refresh silently re-draws the test set |

Code-level confirmations: `stage2_disease_id.py:39` has no `groups=`;
`stage2plus_trimodal.py:64` includes `source_type` and caption-derived
`skin_concept` in "clinical metadata"; `train_dermlip.py:175` silently substitutes
zero tensors for undecodable images.

**E0 is therefore not optional.** Sealed cluster-grouped test set (cluster key
`source|video`), perceptual-hash dedup, `test_ids.csv` + sha256, and a re-measured
baseline. Until then no sentence of the form "improved from 0.4404" is defensible.

---

## 2. The evidence bar

A gain counts only if all six hold:

1. Sealed-test hash matches, class support vector identical, baseline reproduces
   0.4404 / 0.4311 to 4 dp.
2. Paired delta >= +1.0 pp on accuracy **and** macro-F1; cluster-bootstrap 95% CI
   lower bound >= +0.4 pp; Holm-adjusted p < 0.05 across the <= 8 tests
   (smallest attainable p = 0.00625, so the claimable threshold is **~1.3 pp**).
3. Sign replicates in >= 4/5 dev folds and >= 2/3 fine-tuning seeds (means, not maxima).
4. Delta on duplicate-free test rows >= 0.6 x the full-test delta.
5. No class recall drops > 5 pp and no source drops > 5 pp.
6. The frozen text-only baseline moves < 0.3 pp on the same rows, proving the gain
   is image-attributable.

Statistics: cluster-stratified bootstrap (B = 2,000 for CIs, 10,000 for differences),
exact McNemar for accuracy, approximate-randomisation + paired cluster bootstrap for
macro-F1. SE(accuracy) at n = 13,963 is 0.42 pp, so single-split decimals below ~1 pp
are noise. Report to 2-3 dp; 4 dp is a 20x precision overstatement.

---

## 3. Why the image branch is weak

1. **The encoder was never trained.** A frozen DermLIP ViT-B-16 plus logistic regression
   is a linear probe on 512 numbers. This is the largest single lever and it has not
   been pulled once.
2. **One 512-d vector per image.** 195 of 196 patch tokens are discarded, and CLS
   pooling throws away exactly the local texture that separates eczema, psoriasis and
   dermatitis.
3. **224 px on a lesion that occupies a quarter of the frame** gives the lesion ~56 px
   of input, about 3.5 patches.
4. **Field metadata is being conflated with caption-derived metadata.** Age, sex and
   body site are collectible dropdowns; `skin_concept` and `source_type` are not.

---

## 4. Levers, ranked, with the board's verdict

| # | Lever | Expected image-only gain | Eng-days | Nano cost | Verdict |
|---|---|---|---|---|---|
| 1 | Multi-layer CLS (L6+L9+L12) + patch mean/std pooling | +2 to +5 pp | 1.5 | **0 GMACs** (layers already computed) | do first |
| 2 | Whitening + cosine probe + shrinkage LDA | +1.5 to +4 pp | 2 | 0.0002 GMACs | do |
| 3 | **LoRA fine-tune of the ViT at 224** | **+6 to +15 pp** | 6-14 GPU-h | **0** - same graph, new weights | **the core bet** |
| 4 | 1.4x dilated lesion crop (never mask) | +1.5 to +2.5 pp | 2.5 | +10-30 ms CPU | do - equivalent to 640 px for free |
| 5 | Text-teacher distillation (captions in training only) | +2 to +6 pp | 3-8 GPU-h | 0 | second wave |
| 6 | Quality gate + selective prediction | +2 to +4 pp at 80-85% coverage | 1.5 | +5-15 ms CPU | do - largest defensible headline |
| 7 | Image + collectible metadata (age, sex, site) | +2 to +6 pp over image-only | 1-2 | < 1 ms | do, but **not** the 0.297 figure |
| 8 | 256 px with baked position embeddings | +0.5 to +1.5 pp | 2 | +60-80 ms | borderline; only if measured |
| 9 | Second encoder (DINOv3-B/16), gated cascade | +3 to +7 pp | 3-5 | **2x compute, build OOM risk** | research only |

**Disqualified on this board**, with the arithmetic:

| Change | End-to-end | Why |
|---|---|---|
| 384 px | ~2.5 s | 3.15x compute; attention term grows superlinearly |
| Flip TTA | ~1.8 s | 2x image branch, no batching gain at batch 1 on one SM |
| Second ViT-B encoder | ~1.8 s | 2x compute **and** the engine build exceeds 4 GB |
| INT8 | no gain | Maxwell sm_5.3 has no DP4A and no tensor cores |
| 84 px / multi-crop TTA | - | translation variance, not texture |

Lesion **masking** is also disqualified on evidence, not compute: removing background
loses ~5 AUC even with a perfect mask, because surrounding skin colour is diagnostic.
Crop with 1.4x dilation is the supported form (+1.4 AUC in the same study).

---

## 5. Experiment sequence

| ID | Experiment | Data | Time | Decision gate |
|---|---|---|---|---|
| **E0** | Sealed grouped test, dedup, re-measure baseline | CPU only | 1 day | new honest baseline; if it drops > 4 pp, re-base every claim |
| **E1** | Multi-layer + patch pooling features, probe sweep | RTX 3050, cached features | 1 day | keep if >= +1.0 pp under the bar |
| **E2** | LoRA fine-tune, 4 configs (lr 1e-4/5e-4 x unfreeze 0/last-6) | 3050, 1.5-2.5 h per run | 2 days | **the bet**: >= +3 pp or the thesis changes |
| **E3** | Distil from the de-leaked text teacher | 3050 | 1 day | >= +1 pp on top of E2 |
| **E4** | 1.4x crop module + quality gate | CPU + 3050 | 2 days | accuracy at 80-85% coverage |
| **E5** | Export winning model: ONNX opset 13, ArgMax cast, FP16 parity | PC + Nano | 1 day | cosine >= 0.999 vs PyTorch on device |

E2 runs inside E0's sealed-test discipline, with three seeds, and its control row is
the **stacked frozen baseline** from E1 - not the CLS-only probe. Without that control
the fine-tuning gain is overstated by 2-4 pp.

---

## 6. What we cannot claim, and must say out loud

- **No Fitzpatrick stratification.** 0.07% of captions name a Fitzpatrick type. The
  defensible proxy is measured image lightness (ITA), which is confounded with
  illumination. Claim: "performance by acquisition source and measured lightness";
  not: "skin-tone equity evaluation".
- **Image-level, not patient-level, generalisation.** There is no patient identifier;
  88.6% of rows collide on (source, age, gender, body_location, class).
- **Label noise ceiling.** 42.1% of videos carry more than one class label, and 9 of
  the 50 classes are mutually overlapping or non-specific (keratosis x3, dermatitis x4,
  bullous x2, plus proliferations, systemic disease, cyst). Report the 18-category
  coarse macro-F1 as a secondary endpoint, and estimate the ceiling before judging
  any intervention against it.
- **The board is the constraint, not the model.** Every accuracy idea that costs more
  than ~27 GMACs at 224 px is dead on the Jetson Nano. Distillation to a small student
  is the only structural escape.

---

## 7. Provenance

Consolidated from six parallel reviews (strategy, fine-tuning, frozen-feature
extraction, computer vision, statistics, performance), each given the real numbers and
the real hardware limits, plus independent verification of every code-level claim in
this document. Numbers marked "measured" were computed from the local Derm1M metadata;
numbers marked as ranges are literature-anchored priors to be falsified by E0-E5, not
forecasts to quote.
