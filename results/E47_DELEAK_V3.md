# E47 - de-leak v3 + exact caption-near-duplicate re-score (in-domain caption branch)

Date: 18 Dec 2026. Machine: college PC. Code: `codes/e47_deleak_v3_dedup.py` at commit
`aa316bd`. Outputs: `E:\SkinShield\text\e47_deleak_v3_dedup.json`,
`E:\SkinShield\text\e47_word_top_features_v3.csv`.

Question: after E45 showed the de-leak v2 caption-fusion headline (E36/E44: 80.84% dedup /
82.84% full) was inflated by residual label words and caption near-duplicates, what does a
stricter de-leak v3 + exact caption-dedup + clean masks give? This remains a Derm1M caption
research experiment, not deployment symptom text.

## What E47 did

- De-leak v3: ASCII-only (drops Chinese label names), remove digits; replace ALL 37 v3 class
  names + all E36 class-specific synonyms globally (not only the row's own class) + residual
  disease/subtype/treatment terms (315 global terms total) and drop stopwords/template
  boilerplate tokens, keeping morphology/symptom words. 67,970 rows; 1,175 captions -> `unk`.
- Exact sparse word-TF-IDF cosine test->train for captions (no SVD), 1-NN label agreement,
  raw normalized exact-duplicate count, accuracy by caption-similarity band.
- Full metrics (n, top1, top3, top5, balanced, macro-F1) for image-only, text-v3 and
  fused-v3 on full and clean masks.
- Top v3 word features per class and per-source accuracy (full + clean).

## Clean-mask metrics (the important table)

Fused = image cls12 + union word/char TF-IDF (v3), LR C=3 balanced, same recipe as E36/E45.

| mask | n | image top1 / bal / F1 | text-v3 top1 / bal / F1 | fused top1 / top3 / top5 / bal / F1 |
|---|---:|---|---|---|
| FULL | 14,170 | .4434 / .5022 / .4519 | .7207 / .7266 / .7097 | .7918 / .9131 / .9478 / .8010 / .7845 |
| image-cos <=0.95 | 11,981 | .4049 / .4642 / .4138 | .7154 / .7181 / .7026 | .7706 / .9013 / .9404 / .7784 / .7620 |
| image-cos <=0.90 | 6,964 | .3769 / .4258 / .3757 | .7063 / .6926 / .6778 | .7579 / .8913 / .9322 / .7542 / .7363 |
| caption-cos <=0.95 | 8,123 | .4125 / .4360 / .4004 | .6633 / .6600 / .6497 | .7124 / .8730 / .9224 / .7139 / .7021 |
| caption-cos <=0.90 | 7,882 | .4122 / .4322 / .3978 | .6691 / .6641 / .6543 | .7131 / .8721 / .9213 / .7118 / .7007 |
| **CLEAN: image<=.90 & caption<=.90** | **4,996** | **.4013 / .4160 / .3805** | **.6527 / .6423 / .6273** | **.7082 / .8681 / .9169 / .7039 / .6874** |
| CLEAN minus raw caption duplicates | 4,991 | .4011 / .4157 / .3802 | .6524 / .6418 / .6269 | .7081 / .8680 / .9169 / .7038 / .6872 |

Reading: de-leak v3 cuts full text-only top1 .7893 -> .7207 and full fused .8284 -> .7918
vs E45 v2. Exact caption clean-up removes a further ~8 pp fused (.7918 -> .7082) on the
clean subset. The clean fused result is still far above image-only (+30.7 pp top1), so
morphology text carries real in-domain signal; but it is a heavily filtered research subset,
not a clinical deployment estimate.

## Exact caption near-duplicates confirm the Derm1M text problem

- Exact caption cosine (v3 word TF-IDF, no SVD): median .712, p99 1.000, max 1.000;
  >.95: 6,047; >.90: 6,288; >.85: 6,498; 1-NN label agreement .609.
- **Raw normalized exact duplicate in train: 5,461 test rows (38.5%)**; v3-cleaned exact
  duplicate: 5,616. So the caption branch has massive direct text duplication, not just
  style similarity. E45's SVD median .937 overstated generic similarity; the exact median
  is .712, but the >.95 exact-duplicate block is large and real.

| caption-sim band | n | image | text-v3 | fused-v3 |
|---|---:|---:|---:|---:|
| <=0.90 | 7,882 | .4122 | .6691 | .7131 |
| 0.90-0.95 | 241 | .4232 | .4730 | .6888 |
| >0.95 | 6,047 | .4849 | .7978 | .8985 |

## Top v3 features: much cleaner, still not fully clean

Most top features are now morphology/symptom words (pearly, pigmented, blisters, targetoid,
vesicles, pain, honey, burrows, depigmentation, scaly, erythema, etc.). But explicit
label-adjacent or treatment terms remain in top features, for example:

- explicit/adjacent label words: lupus `erythematosus` (weight 18.16), Kaposi `kaposis`
  (6.96), hemangioma `angioma` / `angiomas` (5.05 / 5.66), melanoma `melanocytes` (4.94),
  SCC `squamous` (4.37) and `bowens` (6.20), nevus `ota` / `spitz`, alopecia `aa` (4.55),
  neurofibromatosis `nf` (10.87), molluscum `mc` (5.23), bullous `bp` (6.93),
  lichen planus `lp` (5.41), erythema multiforme `em` (5.09);
- treatments/procedures/tests: BCC `vismodegib` (4.41), impetigo `mupirocin` (6.02),
  scabies `sulfur` (6.39), bullous `immunofluorescence` (5.00), psoriasis `creams` (5.00),
  drug eruption `taking` (5.37);
- subtype/organism terms: `conglobata`, `mucinosa`, `decalvans`, `eosinophilic`,
  `perforating`, `whitlow`, `zosteriform`, `ichthyosiform`, `amiantacea`, `rhinophyma`,
  `incognito`, `norwegian`, `scabiei`, `trichophyton`, `pallidum`, `gumma`, `syphilid`,
  `dystrophica`, `cicatricial`.

So v3 reduced explicit leakage substantially but did not eliminate every label-adjacent
cue. This is another reason the caption branch stays out of product accuracy claims.

## Source distribution on the clean subset (n>=30)

| source | n | image | text-v3 | fused-v3 |
|---|---:|---:|---:|---:|
| IIYI_chinese | 612 | .3758 | .5556 | .6552 |
| public | 30 | .3000 | .1000 | .3667 |
| pubmed_english | 567 | .3810 | .5238 | .5979 |
| pubmed_fail | 243 | .3868 | .5514 | .5802 |
| textbook_english | 404 | .4208 | .5569 | .6584 |
| textbook_fail | 148 | .3311 | .5811 | .6554 |
| twitter_english | 67 | .4328 | .6716 | .7015 |
| youtube | 2,897 | .4139 | .7294 | .7653 |

The clean subset is 58% YouTube; text accuracy ranges .10-.73 across sources (public n=30),
and even on the cleanest mask source/style and caption template effects remain. Full-mask
per-source numbers are in the JSON (IIYI .8298, public .6116, pubmed .5982, textbook .5960,
twitter .6687, youtube .7799 text accuracy).

## Verdict

1. **The in-domain caption branch is closed and excluded from deployment claims.** E47 gives
   a clean-subset research estimate of **70.82% top-1 / 86.81% top-3 / 91.69% top-5 /
   balanced .7039 / F1 .6874** (n=4,996), down from the demoted 80.84-82.84% headline, and
   that estimate is still optimistic (residual label/treatment terms, 58% YouTube, source
   style). It is NOT a clinical symptom model.
2. **The 80.84% / 82.84% in-domain caption+image numbers must not appear as accuracy**
   in any summary, slide, or report. Quote instead: image-only dedup row + structured
   triage form, and external PAD/DermaCon fusion.
3. **No more caption de-leak iterations.** Chasing the remaining caption words cannot make
   Derm1M captions into deployment symptom text; the product path is the image model +
   structured triage form + PAD/DermaCon evidence, with Indian symptom-text collection as
   the real data task.
4. **Image-only and PAD/DermaCon conclusions stand unchanged.** The E47 image-only probe
   on image-cos <=0.90 is .3769 / .4258 / .3757 (top1/bal/F1) for this plain cls12 probe;
   the final combined image model stays at E32 dedup>0.95 .3824 / .4427 / .3872 (E29
   full 41.88% qualified).

Evidence: `e47_deleak_v3_dedup.json`, `e47_word_top_features_v3.csv`; audit context:
`results/AUDIT_REPORT.md`, `results/E45`/`E46` sections there.
