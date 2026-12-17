# E41 - DermaCon-IN structured-clinical fusion (Indian cohort, 19 shared v3 classes)

Date: 17 Dec 2026. Machine: college PC. Code: `e41_dermacon_meta_fusion.py` at commit `29e3aaf`.
DermaCon-IN official split: train 3,093 / test 750 (shared-19 classes).

> **Post-audit note (E46): PASS.** All 47 descriptors are pure morphology (no diagnosis or
> treatment names). Excluding 12 test rows with image cosine >.95 (0 >.99) changes fused
> .7613/.6498/.6034 to .7588/.6521/.6032 (n=738). Shuffling meta+D rows collapses fused
> w=.5 to .4160/.2749/.2578 -> pairing sanity passes. Caveats remain: descriptors are
> dermatologist-observed (not patient text), official test used for w/descriptor selection
> (dev-external), single n=750 test set. See `results/AUDIT_REPORT.md`.

Image model: final 37-class v3 model (E28-B recipe, refit here: ours 53,800 + DermaCon
official train x5 + DERM12345 7-class train x1); scores restricted to the 19 shared classes
-> softmax P_img19.

| model | acc | balanced | macro-F1 |
|---|---|---|---|
| image-only, restricted-19 | 0.6573 | 0.4695 | 0.4535 |
| image-only, 37-class-head protocol (E28 reference) | 0.6493 | - | - |
| **meta only** (age, sex, body-site tokens, FST, Monk) | 0.2947 | 0.1869 | 0.1691 |
| **meta + 47 descriptors** (dermatologist concepts) | **0.6907** | **0.6283** | **0.5554** |
| fusion meta + image, best w=0.20 | 0.6693 | 0.4833 | 0.4661 |
| **fusion meta+D + image, best w=0.50** | **0.7613** | **0.6498** | **0.6034** |

Per-class recall for meta+D fusion w=0.5: acne .924, alopecia 1.0, dermatitis/eczema .455,
drug eruption .20, EB .333, folliculitis .60, hemangioma .667, zoster .875, impetigo .25,
lichen planus .643, nevus .429, psoriasis .622, scabies .889, scar .75, warts 1.0,
tinea .821, urticaria .889, vasculitis 0, vitiligo 1.0.

## Reading

1. **Demographics + site alone are weak** on DermaCon (balanced .187) and add only a little
   to the image (.4695 -> .4833 bal; F1 .4535 -> .4661 at w=0.2). Unlike PAD-UFES - here
   there are no patient symptom flags, only age/sex/site/FST/Monk.
2. **The 47 physician-observed descriptors carry the clinical-text signal**: alone acc .6907
   / bal .6283 / F1 .5554; fused with the image they lift it to acc .7613 / bal .6498 /
   F1 .6034 (+18 pp balanced, +15 pp macro-F1 over image-only). This is the Indian-data
   analogue of the PAD symptom fusion result.
3. Caveats: descriptors are dermatologist annotations of the same images (not automatically
   collectible by a rural health worker - though a simplified descriptor checklist or an
   image-predicted concept head are both options); official test was used for the w sweep
   (dev); single 750-row test set.
4. Next (E42): how many descriptors does a deployable checklist need? Frequency-selected and
   mutual-information-selected top-k (k = 0, 5, 10, 15, 25, 47), metadata-only + fused.
