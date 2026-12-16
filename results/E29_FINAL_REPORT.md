# E29 - final image-only model report: top-1/3/5 and per-class scores

Date: 17 Dec 2026. Machine: college PC. Code: `e29_final_report.py` at commit `857d806`.

> **Post-audit correction (E30-E32):** E30/E31 found 304 in-domain test rows with cosine
> >0.99 to a training row (2,189 >0.95) - cross-filename near-duplicates the cluster rule
> missed (external beds clean: 0 such duplicates). In-domain should be quoted de-duplicated:
> excluding >0.95 -> top-1 38.24% / top-3 59.14% / top-5 69.33% / bal 0.4427 / F1 0.3872
> (excluding >0.99 only: 41.41 / 62.38 / 72.05 / 0.4737 / 0.4195). See `E32_DEDUP_INDOMAIN.md`.
> External DermaCon-IN + MILK10k rows stand as below.
Model: v3 37 classes, frozen DermLIP ViT-B-16 `cls12`, balanced logistic C=3, trained on
Derm1M sealed train (53,800) + DermaCon-IN official train (3,156) x5 + DERM12345 7-class
train (9,612) x1; log-prob offsets DF -2.0 / melanoma +1.0; SK text-margin boost lambda 0.5.
Task-specific 7-class probe: same recipe with lambda 2.0 (E27 config).

## Top-k summary (image-only)

| Test bed | n | top-1 | top-3 | top-5 | balanced | macro-F1 |
|---|---|---|---|---|---|---|
| In-domain Derm1M v3 sealed, 37 classes | 14,170 | 41.88% | 62.78% | 72.31% | 0.4780 | 0.4240 |
| In-domain, active core-34 | 13,513 | 41.18% | 62.15% | 71.89% | 0.4678 | 0.3970 |
| DermaCon-IN official, all mapped (37-class rank) | 767 | 64.15% | 85.14% | 90.87% | - | - |
| DermaCon-IN official, shared-19 (37-class rank) | 750 | 65.07% | 85.73% | 91.60% | 0.4592 | 0.4462 |
| DermaCon-IN official, shared-19 (rank within 19) | 750 | 65.73% | 87.33% | 93.47% | - | - |
| MILK10k clinical, 37-class head | 4,635 | 64.62% | 88.72% | 94.65% | 0.4892 | 0.4234 |
| MILK10k clinical, 7-class probe (E27 cfg) | 4,635 | 67.16% | 93.87% | 98.43% | 0.5382 | 0.5006 |

## Per-class: DermaCon-IN shared-19 (37-class head, n=750)

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| drug eruption | 5 | 0.0000 | 0.0000 | 0.0000 |
| impetigo | 4 | 0.0000 | 0.0000 | 0.0000 |
| lichen planus | 14 | 0.0000 | 0.0000 | 0.0000 |
| vasculitis | 1 | 0.0000 | 0.0000 | 0.0000 |
| folliculitis | 5 | 0.2000 | 0.1429 | 0.1667 |
| nevus | 7 | 0.1429 | 1.0000 | 0.2500 |
| scar | 4 | 0.7500 | 0.1765 | 0.2857 |
| skin diseases caused by warts | 7 | 0.4286 | 0.3333 | 0.3750 |
| epidermolysis bullosa | 6 | 0.3333 | 0.6667 | 0.4444 |
| dermatitis / eczema | 156 | 0.3333 | 0.6753 | 0.4464 |
| psoriasis | 37 | 0.5135 | 0.6333 | 0.5672 |
| hemangioma | 9 | 0.4444 | 0.8000 | 0.5714 |
| scabies | 54 | 0.7407 | 0.5333 | 0.6202 |
| urticaria | 9 | 0.5556 | 0.8333 | 0.6667 |
| tinea | 224 | 0.7634 | 0.7246 | 0.7435 |
| herpes zoster | 8 | 0.7500 | 0.7500 | 0.7500 |
| vitiligo | 111 | 0.8739 | 0.8362 | 0.8546 |
| alopecia | 23 | 0.9565 | 0.7857 | 0.8627 |
| acne | 66 | 0.9394 | 0.8158 | 0.8732 |

## Per-class: MILK10k 7 classes (37-class head, n=4,635)

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| seborrheic keratosis | 340 | 0.1029 | 0.4167 | 0.1651 |
| hemangioma | 34 | 0.5588 | 0.2836 | 0.3762 |
| squamous cell carcinoma | 491 | 0.3931 | 0.4765 | 0.4308 |
| dermatofibroma | 52 | 0.4423 | 0.4600 | 0.4510 |
| melanoma | 450 | 0.5378 | 0.4540 | 0.4924 |
| nevus | 746 | 0.5751 | 0.7526 | 0.6520 |
| basal cell carcinoma | 2,522 | 0.8144 | 0.8256 | 0.8200 |

## Per-class: MILK10k 7 classes (7-class probe, E27 cfg)

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| seborrheic keratosis | 340 | 0.4000 | 0.2693 | 0.3219 |
| hemangioma | 34 | 0.5588 | 0.2346 | 0.3304 |
| squamous cell carcinoma | 491 | 0.4114 | 0.4764 | 0.4415 |
| dermatofibroma | 52 | 0.5000 | 0.4194 | 0.4561 |
| melanoma | 450 | 0.5022 | 0.4405 | 0.4694 |
| nevus | 746 | 0.5710 | 0.7745 | 0.6574 |
| basal cell carcinoma | 2,522 | 0.8239 | 0.8312 | 0.8276 |

## Per-class: in-domain v3 sealed test, 37 classes (37-class head, n=14,170)

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| dermatitis / eczema | 1709 | 0.0825 | 0.5618 | 0.1439 |
| psoriasis | 500 | 0.1420 | 0.2509 | 0.1814 |
| nevus | 365 | 0.1452 | 0.6974 | 0.2404 |
| epidermolysis bullosa | 195 | 0.4205 | 0.2419 | 0.3071 |
| basal cell carcinoma | 412 | 0.2767 | 0.3666 | 0.3154 |
| scabies | 340 | 0.3206 | 0.3105 | 0.3155 |
| lichen planus | 457 | 0.2954 | 0.3678 | 0.3277 |
| lupus erythematosus | 330 | 0.3758 | 0.3473 | 0.3610 |
| bullous disease | 177 | 0.4520 | 0.3019 | 0.3620 |
| cellulitis | 318 | 0.4560 | 0.3066 | 0.3666 |
| lentigo | 268 | 0.4552 | 0.3211 | 0.3765 |
| syphilis | 182 | 0.6484 | 0.2790 | 0.3901 |
| melanoma | 415 | 0.7349 | 0.2718 | 0.3969 |
| tinea | 572 | 0.2902 | 0.6434 | 0.4000 |
| vasculitis | 336 | 0.4137 | 0.3872 | 0.4000 |
| herpes simplex virus | 297 | 0.3939 | 0.4077 | 0.4007 |
| erythema multiforme | 146 | 0.6644 | 0.2878 | 0.4017 |
| neurofibromatosis | 157 | 0.6752 | 0.2986 | 0.4141 |
| dermatofibroma | 220 | 0.2818 | 0.8732 | 0.4261 |
| drug eruption | 230 | 0.5478 | 0.3490 | 0.4264 |
| kaposi sarcoma | 192 | 0.7188 | 0.3101 | 0.4333 |
| impetigo | 279 | 0.5305 | 0.3663 | 0.4334 |
| scar | 296 | 0.5000 | 0.3854 | 0.4353 |
| seborrheic keratosis | 815 | 0.3190 | 0.7407 | 0.4460 |
| squamous cell carcinoma | 469 | 0.4307 | 0.4731 | 0.4509 |
| folliculitis | 459 | 0.5120 | 0.4031 | 0.4511 |
| acne | 412 | 0.4029 | 0.5461 | 0.4637 |
| ichthyosis | 200 | 0.6450 | 0.3718 | 0.4717 |
| rosacea | 437 | 0.5309 | 0.4989 | 0.5144 |
| hemangioma | 276 | 0.6123 | 0.4519 | 0.5200 |
| herpes zoster | 366 | 0.6339 | 0.5133 | 0.5672 |
| vitiligo | 419 | 0.4916 | 0.6710 | 0.5675 |
| urticaria | 416 | 0.6034 | 0.5363 | 0.5679 |
| skin diseases caused by warts | 404 | 0.6485 | 0.5358 | 0.5868 |
| molluscum contagiosum | 401 | 0.6110 | 0.5684 | 0.5889 |
| alopecia | 369 | 0.6883 | 0.5510 | 0.6120 |
| pityriasis rosea | 334 | 0.7335 | 0.5420 | 0.6234 |

## Notes / caveats

- Top-k = true class within the k highest scores of the model over its 37-class (or 7-class)
  output. DermaCon shared-19 "rank within 19" is an in-cohort supplementary view.
- DermaCon filtered: shared-19 = classes with >=15 mapped images (750 of 767 test rows).
- In-domain numbers are measured against noisy Derm1M labels (audit: 45.9% strict agreement /
  52.8% of-lesion) - they are a label-noise-capped metric, not a clean accuracy estimate.
- Offsets and the SK boost lambda (and the z standardisation constants) were tuned on MILK;
  MILK is a dev-tainted external benchmark as of E25-E27.
- v3 quarantined classes (syphilis, cellulitis, neurofibromatosis) remain in the 37-class
  label space; the active-core-34 row excludes them.
- Reproduce: `python e29_final_report.py` (writes final_report.json + 4 per-class CSVs in
  `E:\SkinShield\dermacon`).
