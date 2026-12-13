# Results

All figures below come from actual runs on the project workstation (CPU-only, Intel i9-13900). Test splits are stratified 80/20 with a fixed seed (42), so the numbers are reproducible.

---

## Stage 1 — Contagion gate (infectious vs non-infectious)

**Data:** 137,788 cases — 27,964 infectious, 109,824 non-infectious. Train 110,230 / test 27,558.

| Model | Accuracy | Balanced accuracy | F1 |
|---|---|---|---|
| image_only | 0.7613 | 0.7590 | 0.5622 |
| text_only | 0.9292 | 0.9312 | 0.8428 |
| **fused** | **0.9320** | **0.9317** | **0.8475** |

**Confusion matrix (fused)**

```
                    non-infectious   infectious
non-infectious           20,474          1,491
infectious                  384          5,209
```

| Metric | Value |
|---|---|
| Infection sensitivity | **93.1%** (5,209 / 5,593) |
| Specificity | 93.2% |
| Missed infections | 384 |

**Per-pathogen recall (fused)**

| Pathogen | Test n | Recall |
|---|---|---|
| bacterial | 2,135 | 0.939 |
| fungal | 1,423 | 0.915 |
| viral | 1,413 | 0.946 |
| parasitic | 605 | 0.917 |

---

## Stage 2 — Disease identification (50 conditions)

**Data:** 69,879 cases across 50 non-contagious conditions, capped at 2,000 per class.

| Configuration | Accuracy | Balanced accuracy | Macro-F1 |
|---|---|---|---|
| image_only | 0.4404 | 0.4658 | 0.4311 |
| text_deleaked | 0.6879 | 0.7046 | 0.6814 |
| fused (img + txt) | 0.7095 | 0.7115 | 0.7045 |
| meta_only | 0.2966 | 0.3031 | 0.2800 |
| tri-modal (img + txt + metadata) | 0.7483 | 0.7500 | 0.7461 |
| tri-modal + MLP | 0.8092 | 0.8043 | 0.8083 |
| **tri-modal + HistGBM** | **0.8090** | 0.7943 | **0.8102** |

**Hierarchical / ensemble**

| Model | Macro-F1 |
|---|---|
| hierarchical multi-task (category + condition) | 0.8337 |
| ensemble (LR + MLP + HistGBM) | **0.8338** |
| kNN (k=15, cosine) | 0.7415 |

---

## Caption-leakage investigation

**53.0% of clinical captions contained the diagnosis** (e.g. *"this image shows melanoma"*). Measured per condition:

| Condition | Captions naming the diagnosis |
|---|---|
| melanoma | 92% |
| tinea | 92% |
| basal cell carcinoma | 91% |
| urticaria | 91% |
| eczema | 90% |
| allergic contact dermatitis | 86% |
| acne | 83% |
| squamous cell carcinoma | 75% |
| nevus | 72% |
| psoriasis | 56% |

**Leakage-controlled re-evaluation**

| Configuration | Accuracy | Balanced accuracy | Macro-F1 |
|---|---|---|---|
| image_only | 0.4404 | 0.4658 | 0.4311 |
| text_raw (leaky) | 0.8734 | 0.8785 | 0.8736 |
| text_deleaked | 0.6879 | 0.7046 | 0.6814 |
| fused_raw (leaky) | 0.8503 | 0.8551 | 0.8553 |
| **fused_deleaked (honest)** | **0.7095** | **0.7115** | **0.7045** |

The leak was worth roughly **0.19 macro-F1**. With the leak removed, **fusion beats both single modalities** — the core scientific claim of the project.

---

## Zero-shot breadth

**150 conditions, 6,000 images, no training.**

| Metric | Value |
|---|---|
| Top-1 accuracy | **0.2198** |
| Top-5 accuracy | **0.4447** |
| Random chance (1/150) | 0.0067 |

**Best conditions (top-1):** pityriasis rosea 0.78, cheilitis 0.68, condyloma 0.65, limbal dermoid 0.62, alopecia 0.60.

**Hardest:** dermatitis, contact dermatitis, keratosis, deep fungal infection — broad categories that are inherently ambiguous as text prompts.

---

## Evaluation protocol

- **Split:** stratified 80/20 with `random_state=42`.
- **Metrics:** balanced accuracy and macro-F1 (class-balanced), plus raw accuracy.
- **Leakage control:** each caption's own diagnosis name removed before text encoding.
- **Reproducibility:** all scripts in `codes/` regenerate these numbers from the curated dataset.

---

## Threats to validity (verified in code, all open)

These are not hypothetical. Each was confirmed by reading the pipeline, and each
weakens the numbers above until it is fixed.

**1. The split is not grouped by source.**
`stage2_disease_id.py:39` calls `train_test_split(d.index, test_size=0.2,
stratify=d["y"], random_state=42)` with no `groups=` argument, and
`curate_derm1m.py:123` splits by sampling rows within each class. Derm1M is
largely web-sourced (YouTube, Reddit, textbooks, atlas scans). Frames from the
same video, or a photo series from one clinic, can land in both train and test.
Source identity (watermark, framing, JPEG quality, publisher's skin-tone
distribution) is far easier to learn than morphology. Magnitude unmeasured.
Fix: `GroupShuffleSplit` on the `source` column, re-run, report the new baseline.

**2. "Filenames are unique" is not the same as "images are unique".**
`curate_derm1m.py:20` concludes no dedup is needed because filenames are unique.
Derm1M contains multiple captions per unique image, and re-uploaded copies keep
different filenames. Perceptual-hash dedup (Hamming <= 5) is required before the
grouped split, or near-duplicates still straddle train and test.

**3. The tri-modal metadata is not field-collectible.**
`stage2plus_trimodal.py:64` builds metadata from `age`, `gender`,
`body_location`, `skin_concept` (60 dims) and `source_type`. The last two are the
problem: `source_type` is provenance, and `skin_concept` is Derm1M's
caption-derived visual-concept field. So `meta_only = 0.2966` is **not** evidence
that a patient questionnaire carries 30% of the signal, and the 0.8092 / 0.8338
tri-modal figures need a qualifier. The honest field-collectible subset is age,
sex and body site. Fix: ablate metadata field by field and re-report.

**4. Undecodable images silently become zero tensors.**
`train_dermlip.py:175` catches every image-load failure and substitutes
`torch.zeros(3, 224, 224)`, printing only a warning. Web archives contain
truncated JPEGs, CMYK, 16-bit PNGs and EXIF-rotated photos. Any fraction of the
test set encoded as zeros is pure noise in the reported accuracy. Fix: hard-fail,
and print the decode-failure rate per split.

**5. Per-class detail was never persisted.**
Only the top-5 and bottom-5 F1 scores were transcribed into the report. The
50-row table exists only in one terminal scrollback. Fix: dump
`classification_report` to `results/stage2_per_class.csv` as part of the run.

**6. Test-set resolution is 14,000 rows, so single-split comparison is weak.**
Standard error of accuracy at n=14k is about 0.4 points. Any intervention
claiming less than ~1 point must be measured with paired tests (McNemar on
identical rows) and a bootstrap CI on macro-F1, not by comparing two decimals.

**What this means for the headline numbers:** every figure above should be read
as an **upper bound** until items 1-3 are re-run. The image-only 0.4404 is the
figure most exposed, because a fine-tuned model will exploit a source shortcut
much harder than a logistic probe can.

