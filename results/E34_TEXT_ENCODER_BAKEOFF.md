# E34 - text-encoder bake-off on de-leaked Derm1M captions (sealed v3 split)

Date: 17 Dec 2026. Machine: college PC. Code: `e34_text_encoder_bakeoff.py` at commit
`717bd4a`. Rows: 67,970 (53,800 train / 14,170 test, 37 v3 classes). Probe: balanced
logistic C=3, sealed-train only. Fusion = l2([image cls12, text]) concatenation.
`sentence-transformers` 6.3.0; embeddings cached in `E:\SkinShield\text\enc_<key>.npy`.

## Results (dedup >0.95 test set: top-1 / macro-F1; full-set in brackets)

| text encoder (dim) | text-only dedup95 | + image dedup95 | text-only full | + image full |
|---|---|---|---|---|
| image-only (no text) | - | 40.49% / 0.4138 | - | 44.34% / 0.4519 |
| DermLIP text tower (512) [baseline] | 59.30% / 0.5958 | 64.85% / 0.6553 | 56.25% / 0.5801 | 66.37% / 0.6735 |
| all-MiniLM-L6-v2 (384) | 62.06% / 0.6202 | 70.11% / 0.6969 | 58.95% / 0.6044 | 71.09% / 0.7106 |
| BGE-small-en-v1.5 (384) | 63.54% / 0.6365 | 70.12% / 0.6989 | 60.11% / 0.6183 | 71.00% / 0.7112 |
| S-PubMedBert-MS-MARCO (768) | 60.48% / 0.6016 | 66.92% / 0.6636 | 57.13% / 0.5830 | 68.12% / 0.6800 |
| multilingual-E5-small (384) | 61.71% / 0.6173 | 68.42% / 0.6781 | 58.38% / 0.5996 | 69.46% / 0.6931 |
| **TF-IDF char_wb 3-5 + LR (sparse)** | **73.56% / 0.7362** | **78.44% / 0.7777** | **69.47% / 0.7144** | **78.94% / 0.7878** |

Encode times: MiniLM 4.0 min, BGE 7.9 min, PubMedBERT 22.3 min, mE5 8.7 min, TF-IDF fit 1.9
min (CPU).

## Reading

1. **Every dense sentence encoder beats the DermLIP text tower** (DermLIP .5958 F1 text-only
   -> BGE-small .6365; fused .6553 -> .6989). General English encoders read these captions
   better than the dermatology-CLIP text tower.
2. **The lexical model is the clear winner: TF-IDF char 3-5 + LR text-only 0.7362 F1, fused
   with image 0.7777 F1 (dedup95) - about +12 pp F1 over every dense encoder's fusion and
   +17 pp over the DermLIP baseline.** Either character n-grams capture disease vocabulary /
   morphology ("kerat-", "papul-", "vesic-", scaly...) that dense 384-d embeddings lose, or
   TF-IDF exploits caption templates / source-correlated phrasing (Derm1M captions come from
   YouTube/textbooks/public/IIYI with known class-source dependence). **Must be audited
   before claiming a text-model win (E35).**
3. Practical upside if it survives the audit: a sparse linear text model is tiny (no text
   encoder on the edge device) and fuses strongly with the image probe.

## Next (E35)
- word vs char TF-IDF, union; top positive features per class for the word model (are they
  clinical terms or template tokens?)
- source-shortcut diagnostics: predict `source` from caption text; class x source
  association; per-source test accuracy of the text model
