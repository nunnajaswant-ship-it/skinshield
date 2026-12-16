# E32 - de-duplicated in-domain metrics for the final model

Date: 17 Dec 2026. Machine: college PC. Code: `e32_dedup_indomain.py` at commit `4821110`.
Context: E30/E31 found the in-domain sealed test contains cross-filename near-duplicates
the cluster rule missed (>0.99 cosine to a training row: 304; >0.95: 2,189). External test
beds have zero >0.99 duplicates (E30). This report re-scores the final model excluding the
in-domain near-duplicate test rows.

## In-domain v3 sealed test (final 37-class model)

| evaluation | n | top-1 | top-3 | top-5 | balanced | macro-F1 |
|---|---|---|---|---|---|---|
| full set (E29 / E32) | 14,170 | 41.88% | 62.78% | 72.31% | 0.4780 | 0.4240 |
| excluding cos >0.99 twins | 13,866 | 41.41% | 62.38% | 72.05% | 0.4737 | 0.4195 |
| **excluding all cos >0.95 near-dups (primary)** | **11,981** | **38.24%** | **59.14%** | **69.33%** | **0.4427** | **0.3872** |

Quote the de-duplicated value as the honest in-domain number: near-duplicate test rows are
much easier for the model (>0.99 band acc 63.2%, 0.95-0.99 band 61.5%, <=0.95 band 38.2%).
The in-domain labels are also noise-capped (audit 45.9% strict agreement).

## Per-class (after excluding >0.95 near-duplicates, n = 11,981)

| class | n | recall | precision | F1 |
|---|---|---|---|---|
| dermatitis / eczema | 1586 | 0.0801 | 0.5427 | 0.1396 |
| psoriasis | 460 | 0.1283 | 0.2296 | 0.1646 |
| nevus | 287 | 0.1080 | 0.7045 | 0.1873 |
| scabies | 271 | 0.2657 | 0.2474 | 0.2562 |
| seborrheic keratosis | 568 | 0.1690 | 0.5854 | 0.2623 |
| drug eruption | 128 | 0.3906 | 0.2232 | 0.2841 |
| basal cell carcinoma | 390 | 0.2487 | 0.3452 | 0.2891 |
| epidermolysis bullosa | 186 | 0.4086 | 0.2397 | 0.3022 |
| tinea | 401 | 0.2070 | 0.5608 | 0.3024 |
| vasculitis | 252 | 0.3294 | 0.3086 | 0.3186 |
| rosacea | 276 | 0.3370 | 0.3218 | 0.3292 |
| herpes simplex virus | 224 | 0.3125 | 0.3553 | 0.3325 |
| lichen planus | 430 | 0.2977 | 0.3787 | 0.3333 |
| lupus erythematosus | 297 | 0.3502 | 0.3270 | 0.3382 |
| cellulitis | 244 | 0.4303 | 0.2785 | 0.3382 |
| bullous disease | 168 | 0.4464 | 0.2930 | 0.3538 |
| lentigo | 223 | 0.4709 | 0.3052 | 0.3704 |
| melanoma | 355 | 0.7183 | 0.2555 | 0.3769 |
| syphilis | 156 | 0.6667 | 0.2730 | 0.3873 |
| impetigo | 239 | 0.4937 | 0.3324 | 0.3973 |
| neurofibromatosis | 144 | 0.6597 | 0.2861 | 0.3992 |
| scar | 267 | 0.4719 | 0.3621 | 0.4098 |
| folliculitis | 377 | 0.4801 | 0.3591 | 0.4109 |
| dermatofibroma | 210 | 0.2714 | 0.8636 | 0.4130 |
| erythema multiforme | 140 | 0.6786 | 0.3006 | 0.4167 |
| kaposi sarcoma | 181 | 0.7072 | 0.3092 | 0.4303 |
| squamous cell carcinoma | 424 | 0.4269 | 0.4629 | 0.4442 |
| acne | 373 | 0.3914 | 0.5233 | 0.4479 |
| ichthyosis | 187 | 0.6203 | 0.3547 | 0.4514 |
| hemangioma | 246 | 0.5935 | 0.4269 | 0.4966 |
| molluscum contagiosum | 251 | 0.4940 | 0.5145 | 0.5041 |
| herpes zoster | 317 | 0.6151 | 0.4851 | 0.5424 |
| urticaria | 363 | 0.5840 | 0.5287 | 0.5550 |
| vitiligo | 379 | 0.4855 | 0.6571 | 0.5584 |
| skin diseases caused by warts | 362 | 0.6298 | 0.5229 | 0.5714 |
| alopecia | 302 | 0.6656 | 0.5115 | 0.5784 |
| pityriasis rosea | 317 | 0.7445 | 0.5527 | 0.6344 |

CSV: `E:\SkinShield\dermacon\final_indomain_dedup095_per_class.csv`.
External test beds (DermaCon-IN, MILK10k) unchanged by the audit - see E29 +
`E30_E31_LEAK_AUDIT.md`.
