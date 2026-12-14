# Dataset and feature strategy — evidence review and decision

Prepared 14 Dec 2026 from five parallel reviews (dataset landscape, methods and results,
model strategy, feature extraction, benchmark comparability). Every number below is either
cited to a paper or measured in this repo. Nothing here is an estimate dressed as a fact.

---

## 1. The finding that reframes the project

**Our 0.436 macro-F1 at 50 fine-grained clinical-photo classes is not a failure. It is the
middle of the published range.**

| Comparable published cell | Number |
|---|---|
| DermaCon-IN, 88 classes, subject-wise split, fine-tuned Swin-B | acc 70.41, **balanced acc 45.06** |
| ADAPT SwinV2-B, lesion-grouped, clinical close-ups, 11 classes | **macro-F1 0.543** |
| ADAPT on MILK10k clinical arm, 11 classes | macro-F1 0.407 |
| Fitzpatrick17k, 114 conditions, atlas labels | top-1 **20.2%** |
| PanDerm fine-tuned on the same clinical splits | macro-F1 0.513 / 0.351 |

Note the 25-point gap between accuracy and balanced accuracy on DermaCon-IN: that is class
prior, not model quality. Our accuracy (0.44) and balanced accuracy (0.439) are almost equal
because our classes are capped — which means **accuracy is not the metric to grow, macro-F1 is.**

**Decision rule:** stop treating 0.44 as a defect. Target 0.50-0.55 macro-F1 and treat anything
above 0.65 at 50 clinical-photo classes as a leakage alarm.

---

## 2. Why published 0.90+ numbers are not our target

| Claim | What it actually is | Inflation |
|---|---|---|
| ISIC 2019 "93.48%" | 8 classes, random image split. **Official** challenge test, balanced accuracy: winner **63.6%** | internal macro-F1 +0.197 vs official; melanoma sensitivity 0.808 claimed vs **0.673** official |
| HAM10000 "96-98%" | 10,015 images, **7,470 lesions**; 1,956 lesions multi-image; 765 lesions cross the shipped split | ConvNeXt-T macro-F1 **83.08 → 72.26** under lesion grouping |
| PAD-UFES-20 "96%" | melanoma is **52 of 2,298 images** | patient-disjoint macro-F1 0.8085 → **0.7124** |
| DermaMNIST "0.754" | same lesion across partitions | → 0.847 after regrouping |
| Any "frozen encoder is fine" claim | cross-dataset collapse | 87.6% internal → **56.0%** on the official ISIC 2019 test |

Rule for this repo: **no external number enters a slide without modality, class count, split
unit, label source, n, and class balance.** Anything else goes in an appendix labelled unverified.

---

## 3. What we own, and what that costs us

Locally: **Derm1M v2 metadata only** (413,210 pretraining records + 9,806 validation = 423,016
rows) and 1,247 curated smoke images. Nothing else.

Three corrections to our own documents:

1. **423,016 is our downloaded record count, not the dataset's published size.** The ICCV 2025
   paper reports 1,029,761 image-text pairs from 403,563 unique images and 390 conditions. Our
   README must say "413,210 pretraining records + 9,806 validation records", not "the Derm1M
   dataset has 423,016 pairs".
2. **The word "388" is ours, not theirs.** The paper says 390. If we quote 388, we are quoting
   our own ontology file, and we should say so.
3. **47% of Derm1M is YouTube** (193,991 rows), then IIYI Chinese 53,747, PubMed 46,597. That is
   the origin of the source leak we removed in E0, and of the domain shift to a village clinic.

---

## 4. The dataset decision

### No single dataset satisfies all four requirements

(≥50 expert-verified classes) + (clinical photographs) + (Indian skin) + (commercial licence).
**None exists.** Any plan claiming otherwise is wrong.

### What each candidate actually buys

| Dataset | Size | Classes | Modality | Labels | Licence | Decision |
|---|---|---|---|---|---|---|
| **DermaCon-IN** | 5,450 / 3,002 patients | 245 (5 superclasses) | Clinical | Board-certified, kappa 0.84, **FST + Monk per image** | CC BY-NC-SA, **application-gated** | **Acquire — highest priority** |
| **MILK10k** | 10,480 / 5,240 lesions | 48 ISIC-Dx | **Paired clinical + dermoscopy** | **95.7% histopathology** | CC BY-NC | Acquire for modality-gap measurement |
| **DERM12345** | 12,345 | 40 subclasses | Dermoscopy | 2-dermatologist consensus | **CC BY 4.0** | Acquire: only commercially usable fine-grained taxonomy |
| **HIBA** | 1,616 | 10 | Paired | Expert, FST per patient | CC BY 4.0 | External test |
| **DDI** | 656 | 78 → binary | Clinical | **100% biopsy**, FST matched 208/241/207 | Research-use agreement, non-commercial | **External test for the triage task** |
| **PASSION** | 4,901 | 4 (eczema, fungal, scabies, impetigo) | Clinical, dark skin | Expert | Request-only, non-commercial | Evaluation only |
| **AI4Leprosy** | 1,229 | leprosy vs mimics | Clinical | Confirmed | Gated | Evaluation only |
| HAM / ISIC / BCN / PAD / Derm7pt | — | — | Dermoscopy (PAD clinical) | — | — | **Not external tests** |

### The infectious-dermatosis problem

DermaCon-IN is the only dataset with expert-labelled infectious dermatoses in usable numbers:
**2,227 total** — fungal 1,513, parasitic 241, bacterial 176, viral 107, **leprosy 11**.

Derm1M has more, but fragmented: leprosy alone spans **119 label strings** totalling 712 pairs;
a naive exact-match map finds **4** (178× under-count). Tinea 8,161, warts 3,189+964, molluscum
2,145, scabies 2,115, impetigo 1,701 — all caption-derived.

**Decision:** the binary triage task is defined on DermaCon-IN's **aetiology superclass**
(Infectious / Inflammatory / Pigmentary / Appendageal / Neoplastic / No diagnosis), which is
expert-labelled and kappa-audited. Derm1M supplies scale only, via ontology-branch aggregation,
never keyword matching. **Leprosy is dropped from the trained output space** and reported as an
explicit abstain/out-of-scope class, because n=11 and 712 fragmented pairs cannot support a claim
on a notifiable disease.

### Licence decisions that must be taken before any GPU spend

| Model / data | Licence | Consequence |
|---|---|---|
| DermLIP | CC BY-NC-ND 4.0 | No derivatives — **fine-tuning itself is the problem** for a shipped device |
| PanDerm | CC BY-NC-ND 4.0 | Same |
| DermFM-Zero | CC BY-NC 4.0 | Derivatives allowed, commercial not |
| DINOv3 | commercially permissive | 4-14 pts lower on clinical photos |
| DermaCon-IN | CC BY-NC-SA 4.0 | ShareAlike taints any derivative; academic phase only |
| MILK10k, Derm1M, HAM, ISIC | CC BY-NC | academic only |
| DERM12345, HIBA, PAD-UFES-20 | CC BY 4.0 | commercially usable |

**This is an approval item for the PI, not a modelling choice.** Research use is fine; shipping
a Class C device on an NC-ND derivative is not.

---

## 5. The model decision

**From scratch: no.** Six independent comparisons, all one direction.

| Study | From scratch | Pretrained | Gap |
|---|---|---|---|
| DeiT-S, ISIC2019 | 0.579 | 0.844 | −26.5 pts |
| ViT-B, 25,331 derm images | 23.0% | — | val-test gap +22.7 |
| ViT, HAM10000 | 74.4% | 89.5-90.1% | −15 pts |
| Swin-B, Derm7pt clinical | 41.5% | CLIP ViT-B >62% | −20 pts |
| DermaCon-IN ResNet-50 scratch | 47.45 acc | DenseNet-121 ImageNet 65.20 | **+15.9 pts from ImageNet alone** |
| DermaCon-IN scratch vs Swin-B | 47.45 | 70.41 | −23 pts |

Threshold for from-scratch to be defensible: **1-3M curated domain images + 1-2k A100-hours.**
PanDerm needed 2.1M images from 11 institutions to produce one encoder.

**Fine-tuning the existing encoder: small gain, real risk.** PanDerm's own ablation: 95.09
fine-tuned vs 94.57 linear probe across 7 datasets (≈0). General literature: +5 to +10 pts, and
+9.8 at 10% labels. But full fine-tuning drops near-OOD AUROC from **96 to 83-85**, which for a
triage device is the wrong trade.

**Encoder ranking on clinical-photo probes (SD-128, 128 conditions):**
DermFM-Zero-Open 0.480 > MAKE 0.399 > PanDerm-B/L 0.348 ≈ DermLIP ViT-B 0.355 > DINOv3 0.335 >
CLIP/BiomedCLIP 0.254-0.315.

**Decision:** keep DermLIP frozen for now, and spend 5 GPU-hours on an encoder bake-off over
cached features (DermLIP, PanDerm-B, DINOv3) before spending 40 on any fine-tune. The bake-off
decides the architecture question with our own data.

---

## 6. The feature decision

Ranked by measured gain per unit of cost. **The free levers come first and are worth more than
every handcrafted descriptor combined.**

| Rank | Lever | Gain | Cost | Evidence |
|---|---|---|---|---|
| 1 | **Hierarchy-aware targets** (18 coarse → 50 fine) | sub-class F1 **20.2 → 54.2**; +1.1 acc / +0.8 H-F1 on 235k images | **zero** (label grouping) | DermaCon-IN workshop; HPDT 2025 |
| 2 | **Multi-layer CLS (L6+L9+L12) + patch mean/std** | **+5.54 pp** balanced acc | **zero** — layers already computed | ACT-ViT probe |
| 3 | **Metadata** (age, sex, body site, ITA) | **+2-6 pp** | zero at app level | PAD: image 77.6, tabular 82.8, fused 85.2 |
| 4 | **Whitened / LDA-cosine probe** | +1.5-4 pp | <1 ms | board prior, aggregation literature |
| 5 | **Concept scores** (cosine to 130 Derm1M concepts) | +1-3 pp stage 1 + explainability | <1 ms | DermLIP concept AUROC 77.3 |
| 6 | Colour block (LAB moments, a*, Δa*, HSV hist, ITA) | +1-3 pp | **5.2 ms measured** | strongest handcrafted survivor |
| 7 | Texture block (GLCM, 32-dim LBP, DoG energy, entropy) | +0.5-1.5 pp | **9.0 ms measured** | scaling/lichenified classes |
| 8 | Shape block (mask compactness, radial profile) | +1-2 pp | **2.8 ms measured** | annular tinea-like classes |
| — | Gabor bank | +1-2 pp dermoscopy only | **51 ms measured** | skip |
| — | HOG (34,596-d) | +1 pp weak encoders | 27 ms | skip |
| — | Lesion masking | **negative**: whole 0.792 vs lesion 0.746 AUC | — | skip; 1.4x dilated crop instead |
| — | TTA / multi-crop | +0.3 pp | +1.4 s on Nano | skip permanently |

**Handcrafted features are last, not first**, and on frozen-CLIP 50-way clinical expect
**+0-2 pp**, not the +5-7 pp reported in dermoscopy/binary fusion papers. Pre-commit to killing
the block if it does not clear +1.5 pp.

**The real feature deficit is lesion resolution, not descriptor families.** At 224 px a lesion
occupying a quarter of the frame is ~56 px ≈ 3.5 patches. A 1.4× dilated crop gives ~7 patches —
more than GLCM+LBP+Gabor combined — but costs a second forward pass, which is why **distillation,
not featurisation, is the structural answer.**

---

## 7. The evaluation rules we adopt

1. Metrics: **macro-F1 primary**, balanced accuracy secondary, accuracy last and only next to the
   majority-class baseline.
2. External tests: **DDI** for the binary triage task (biopsy-confirmed, FST-matched), **HIBA**
   for generalisation, **PASSION** for dark skin. Not HAM, not ISIC.
3. Cross-dataset deltas to expect: 0.08-0.15 absolute macro-F1 within modality; 0.20-0.35
   dermoscopy→clinical. A larger drop means a preprocessing or vocabulary bug, not a broken model.
4. Skin tone: **no Fitzpatrick labels exist in Derm1M** (0.07% of captions). We may claim
   "ITA-based proxy, held-out sources". We may not claim fairness or FST V-VI performance.
   The prior is stark: DDI DeepDerm sensitivity **0.69 on FST I-II vs 0.23 on FST V-VI**.
5. Every ablation: one change per row, ≥3 seeds, same split, paired McNemar or cluster bootstrap,
   Δ with 95% CI. Anything under the 1.3 pp detection floor is reported as "no effect".

---

## 8. The plan, in order

| Step | What | Where | Time | Gate |
|---|---|---|---|---|
| **S0a** | Label-noise floor: 50 images/class adjudicated by a human | any | 1 day | if agreement <85%, fix labels, not models |
| **S0b** | Pretraining-overlap audit: embedding NN of sealed test vs Derm1M pretrain | lab PC | half day | any near-duplicate >0.95 removed |
| **S0c** | Apply for DermaCon-IN access | form | 5 min, weeks of waiting | start now |
| **S1** | Encoder bake-off on cached features: DermLIP vs PanDerm-B vs DINOv3 | laptop 3050 | 5 GPU-h | picks the encoder with our data, not the paper's |
| **S2** | Hierarchy head + metadata + multi-layer/patch features | lab PC CPU | 1 day | +2 pp over the 0.436 baseline |
| **S3** | Colour/texture/shape block, MI-filtered, 60-80 dims | lab PC CPU | 1 day | kill if <+1.5 pp |
| **S4** | LoRA last 6 blocks, with abstain head | laptop 3050 | 8-10 GPU-h | must beat S2 and hold OOD |
| **S5** | Distil to ViT-S/16, benchmark TRT INT8 | laptop + Nano | 3-4 GPU-h | ≥93% teacher retention |

**Expected final: 0.50-0.58 macro-F1, 50 classes, sealed split.** Binary triage: 0.72-0.82
macro-F1, AUROC 0.88-0.93 — with the caveat that no published benchmark exists for that estimand,
so we define it and pre-register it.

---

## 9. What we will not do, and why

- **Train from scratch.** 25-35% ceiling at our data volume; six studies, one direction.
- **Chase the 0.90 literature.** Those are dermoscopy, 2-7 classes, image-level splits.
- **Use HAM/ISIC as external tests.** Dermoscopy, mutually overlapping, saturated.
- **Quote 423,016 as the dataset size.** It is our record count.
- **Claim leprosy.** n=11 expert, 712 fragmented caption pairs, 119 label strings.
- **Claim skin-tone fairness.** No labels, and the known sensitivity gap is 3x.
- **Ship an NC-ND derivative as a product.** Decide the licence before the GPU hours.

---

## 10. The one experiment to run first

**S0a, the label-noise floor.** Fifty images per class, adjudicated by a human against the
Derm1M caption label. If expert agreement is ~70%, 0.44 is near the ceiling and every modelling
effort is wasted until labels improve. If it is ~95%, 0.44 is a modelling failure and S1/S2 will
move it.

It costs one person one day, no GPU, and it decides whether the next 40 GPU-hours are worth
spending.
