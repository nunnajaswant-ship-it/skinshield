# E33 - text baseline on the sealed v3 split: text-only and image+text fusion

Date: 17 Dec 2026. Machine: college PC. Code: `e33_text_baseline.py` at commit `7c157bb`.
Cached E1 features: `cls12_proj` image (512-d) and `txt` de-leaked caption text (512-d,
DermLIP text tower). Logistic probes C=3, balanced, sealed-train rows only (53,800, 37 v3
classes); test 14,170; dedup masks from E30/E31.

| model | subset | n | top-1 | top-3 | top-5 | balanced | macro-F1 |
|---|---|---|---|---|---|---|---|
| image-only (cls12) | full | 14,170 | 44.34% | 65.36% | 75.15% | 0.5022 | 0.4519 |
| | excl >0.99 | 13,866 | 43.89% | 65.01% | 74.90% | 0.4976 | 0.4473 |
| | excl >0.95 | 11,981 | 40.49% | 61.85% | 72.33% | 0.4642 | 0.4138 |
| text-only (de-leaked caption) | full | 14,170 | 56.25% | 76.41% | 84.36% | 0.6029 | 0.5801 |
| | excl >0.99 | 13,866 | 56.49% | 76.66% | 84.48% | 0.6048 | 0.5815 |
| | excl >0.95 | 11,981 | 59.30% | 77.98% | 85.16% | 0.6238 | 0.5958 |
| image+text (concat) | full | 14,170 | 66.37% | 85.23% | 90.83% | 0.7036 | 0.6735 |
| | excl >0.99 | 13,866 | 66.21% | 85.11% | 90.76% | 0.7017 | 0.6715 |
| | excl >0.95 | 11,981 | 64.85% | 84.04% | 89.95% | 0.6855 | 0.6553 |

Fusion delta (excl >0.95): vs image-only **+0.2415 F1 / +0.2436 top-1**; vs text-only
**+0.0595 F1 / +0.0555 top-1**.

Fused-worst classes (dedup >0.95): drug eruption .4748, psoriasis .4837, erythema
multiforme .5339, rosacea .5362, vasculitis .5440, scabies .5444, nevus .5525,
cellulitis .5698, seborrheic keratosis .5722, SCC .5885. Per-class CSV:
`E:\SkinShield\text\e33_text_fused_dedup095_perclass.csv`.

## Reading

- With v3 labels the de-leaked caption text-only probe is 56.25% top-1 / 0.5801 macro-F1
  (E1 50-class was 0.5428 / 0.5398); it beats image-only on the in-domain test by ~12 pp
  top-1 - the caption signal survives de-leaking (but captions are poster-written image
  descriptions, not deployment symptom text).
- Fusion adds +24 pp F1 over image-only and +6 pp over text-only: the modalities are
  complementary on this split.
- Caveats: in-domain labels are noisy (audit 45.9% agreement); captions only exist in
  Derm1M (no external clean text test yet); next steps: encoder bake-off (E34) and
  PAD-UFES-20 symptom recon.
