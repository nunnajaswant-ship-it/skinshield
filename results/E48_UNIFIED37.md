# E48 - Unified 37-class multimodal model (image + symptoms + metadata + descriptors)

**Status:** trained and deployed to the offline UI head (`models/unified37.npz`); research triage support only.

## What it is

One multinomial logistic head over:

- frozen DermLIP ViT-B-16 `cls12_proj` image feature (512-d, L2-normalized)
- 6 PAD-UFES symptom flags: itch, grew, hurt, changed, bleed, elevation
- metadata tokens: age bin, sex, body-site bucket, Fitzpatrick type, PAD diameter bin
- morphology descriptors from DermaCon-IN metadata (all 44 seen in mapped training rows; top-15 and top-25 MI checklists saved)

Score equation:

```text
scores = l2(image) @ W_img.T + b + sum(W_text[:, active_token_cols], axis=1)
```

## Training sources (v3 37-class label space)

| Source | Rows used | Structured inputs | Weight |
|---|---:|---|---:|
| Derm1M sealed train | 53,800 | image only | 1 |
| DermaCon-IN official train | 3,156 | meta + descriptors (full) / blank copy | 5 / 1 |
| DERM12345 official train | 9,612 | image only | 1 |
| PAD-UFES-20 mapped rows | 1,568 | symptoms + metadata (full) / blank copy | 5 / 1 |

- PAD-UFES 5-class rows are evaluated by patient-grouped 5-fold OOF; the final head trains on all 1,568 PAD rows.
- DermaCon-IN has 3,156 train rows in 33 mapped classes and 767 official test rows (750 in the shared-19 classes with >=15 examples).
- Five classes have no structured supervision in either source: dermatofibroma, ichthyosis, kaposi sarcoma, lentigo, neurofibromatosis.
- Total token vocabulary: 79 (`sx=6`, metadata + descriptors).

## Results

### PAD-UFES-20 5-class OOF (n=1,568, patient-grouped)

| Input | Top-1 | Balanced | Macro-F1 |
|---|---:|---:|---:|
| Image + symptoms + metadata (`full`) | 0.8112 | 0.7690 | 0.7605 |
| Image-only fallback | 0.7526 | 0.6899 | 0.6660 |
| Image + metadata, no symptoms | 0.7309 | 0.7470 | 0.7083 |

Full top-3 0.9898, top-5 1.0000.

### DermaCon-IN shared-19 official test (n=750)

| Input | Top-1 | Top-3 | Top-5 | Balanced | Macro-F1 |
|---|---:|---:|---:|---:|---:|
| Image + meta + top-15 descriptors | 0.7800 | 0.9387 | 0.9653 | 0.5689 | 0.5547 |
| Image + meta + top-25 descriptors | 0.7840 | 0.9520 | 0.9773 | 0.6128 | 0.5893 |
| Image + meta + all 47 descriptors (44 in vocab) | 0.7853 | 0.9573 | 0.9840 | 0.6126 | 0.5925 |
| Image + metadata only | 0.5507 | 0.8440 | 0.9173 | 0.3494 | 0.3433 |
| Unified image-only fallback | 0.6280 | 0.8480 | 0.9307 | 0.4967 | 0.4590 |

- All-mapped DermaCon test (n=767): top-1 0.7666, top-3 0.9296, top-5 0.9700, balanced 0.4687, macro-F1 0.4346.
- Earlier separate-model references (E44, not this unified head): final image-only 65.73% top-1 / 0.4695 balanced / 0.4535 F1; image+meta+descriptors fusion 76.13% / 0.6498 / 0.6034. E48 is a single unified head and improves top-1 to 78.53% but is slightly lower on balanced/F1 than the separate best fusion; report both honestly.

### Fallback evaluations (image-only, unified head)

| Bed | n | Top-1 | Top-3 | Top-5 | Balanced | Macro-F1 |
|---|---:|---:|---:|---:|---:|---:|
| Derm1M sealed test (37 classes) | 14,170 | 0.4225 | 0.6304 | 0.7236 | 0.4892 | 0.4271 |
| Derm1M dedup>0.95 | 11,981 | 0.3860 | 0.5939 | 0.6934 | 0.4530 | 0.3903 |
| MILK locked test | 4,635 | 0.5832 | 0.8634 | 0.9402 | 0.5073 | 0.0981 |

## Top-15 and top-25 descriptors

Top-15 (MI-selected on DermaCon shared-19 training rows, E48):

Plaque, White (Hypopigmentation), Patch, Papule, Pigmented, Scale, Hair Patch, Erythema, Vesicle, Comedo, Lichenification, Scar, Warty, Wheal, Nodule

Top-25:

Plaque, White (Hypopigmentation), Patch, Papule, Pigmented, Scale, Hair Patch, Erythema, Vesicle, Comedo, Lichenification, Scar, Warty, Wheal, Nodule, Erosion, Pustule, Atrophy, Crust, Bulla, Abscess, Burrow, Edema, Exudate, Cyst

UI descriptors without training weights: Dilated Vein, Gray, Yellow (stored for record only).

## Deployment

- `models/unified37.npz`: W_img `(37,512)`, W_text `(37,79)`, b `(37)`, classes, vocab, top15, top25, all_descriptors.
- `unified37_tokens.py` mirrors trainer token construction; `unified37_infer.py` loads npz and scores `image + form tokens`.
- `app.py` uses the unified head whenever `models/unified37.npz` is present; otherwise falls back to the old image-only `head37.npz` with a visible warning.
- End-to-end tested locally with ONNX image encoder (same `image_branch.onnx`), real reference image, form POST, SQLite session save; matched active tokens and unsupported descriptor ignored safely.

## Limits

- Symptom tokens are supervised only by PAD-UFES-20 (5 classes); descriptor tokens only by DermaCon-IN training rows (33 classes). For classes outside those sources, structured inputs can shift predictions toward supervised classes.
- The image-only fallback of E48 is weaker on DermaCon top-1 than the old final image-only head (62.80% vs 65.73%); keep old `head37.npz` as optional fallback if desired, but a deployed unified head is required to use the four inputs.
- Not a clinically validated diagnostic device; triage support only.
