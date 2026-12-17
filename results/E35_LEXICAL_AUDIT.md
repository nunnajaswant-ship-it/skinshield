# E35 - lexical text audit: clinical vocabulary or residual leakage?

Date: 17 Dec 2026. Machine: college PC. Code: `e35_text_lexical_audit.py` at commit `6521d82`.
Same sealed v3 rows / de-leak (E1) / dedup>0.95 mask as E34 (67,970 rows; test 14,170;
kept 11,981).

## 1. Word vs char TF-IDF (text-only, and fused with image)

| model | full top1 / F1 | dedup95 top1 / F1 | +image dedup95 top1 / F1 |
|---|---|---|---|
| word 1-2 TF-IDF + LR | 0.7171 / 0.7360 | 0.7602 / 0.7594 | 0.7915 / 0.7845 |
| char_wb 3-5 TF-IDF + LR | 0.6954 / 0.7151 | 0.7363 / 0.7370 | 0.7847 / 0.7781 |
| **word+char union + LR** | **0.7241 / 0.7444** | **0.7687 / 0.7691** | **0.8099 / 0.8037** |

Union text-only dedup95 F1 0.7691; fused with image 0.8037. (E33 DermLIP-text fused was
0.6553; E34 char-only fused 0.7777.)

## 2. What the word model reads (top positive terms)

Mostly genuine clinical vocabulary: acne `comedones, pustules, sebum`; scabies
`mites, burrows, crusted`; pityriasis rosea `herald patch, oval`; erythema multiforme
`target, targetoid`; impetigo `honey, crust, pustules`; zoster `shingles, dermatome,
vesicles, acyclovir`; tinea `ringworm, annular, capitis`; urticaria `hives, wheals,
antihistamines`; vitiligo `depigmentation, white patches, repigmentation`; psoriasis
`scaly, plaque, guttate`; rosacea `telangiectasia, papulopustular`; etc.

BUT a large share are **residual diagnosis synonyms / abbreviations / single words** the E1
de-leak did not strip (it only replaced the exact class-name phrase and parent):
`bcc, scc, bowen, shingles, hives, ringworm, pityriasis, nevi, lentigines, molluscum,
kaposi, sarcoma, erysipelas, pemphigus, pemphigoid, comedones(?), 玫瑰糠疹`... plus
template fragments (`this image`, `image of`, `as lesion`) and de-leak artefacts
(`lesionl`, `lesionring`, `lesion areata`).
Weak/odd classes: seborrheic keratosis top terms (`skin, autoimmune, hyperkeratotic,
psoriasis...`) - low specificity; psoriasis has `eczema` as top word.

## 3. Source shortcut diagnostics

- source predicted from caption text (word TF-IDF, balanced LR): **acc 0.9133, balanced
  0.7782** vs majority baseline 0.4319.
- class x source Cramer's V on test rows: **0.245**.
- word model accuracy by source (n>=60): youtube 0.851 (n=6120), IIYI_chinese 0.871 (2415),
  textbook_english 0.748 (896), pubmed_english 0.703 (876), pubmed_fail 0.731 (486),
  textbook_fail 0.701 (461), twitter_english 0.712 (163), textbook_chinese 0.658 (120),
  public_medical_dataset 0.714 (84), **public 0.240 (n=2523)**.

So captions carry strong source/style identity; the model works very differently across
sources (public = 18% of test, accuracy 0.24). Part of that may be caption format/length
in `public` (to inspect) but the lexical scores cannot be trusted as "clinical text skill"
until residual synonyms are removed and source behaviour is addressed.

## 4. Verdict and next step

The lexical signal is real and strongly clinical (not only template trickery) - but the
E33/E34/E35 numbers are **inflated by residual diagnosis synonyms + abbreviations** that
the E1-style de-leak left in. Next (E36): **de-leak v2** - strip class synonyms/abbreviations
(bcc, scc, shingles, hives, ringworm, ...), the old 'lesion' artefacts, then re-score the
union TF-IDF and the DermLIP text tower: that gives the honest text-only / fusion numbers,
and a real baseline for the deployment symptom-text plan.
