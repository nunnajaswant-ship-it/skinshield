# E36 - de-leak v2 (synonyms/abbreviations stripped): text branch re-scored

Date: 17 Dec 2026. Machine: college PC. Code: `e36_deleak_v2.py` at commit `908d31c`.
Same sealed v3 rows as E33/E35 (67,970; 37 classes; test 14,170; dedup>0.95 kept 11,981).

> **Post-audit correction (E45, 17 Dec 2026):** the E36 headline below is **DEMOTED**.
> E45 found de-leak v2 still leaves diagnosis/treatment/Chinese-label words in top features,
> 6,888/14,170 test captions are approximate caption near-duplicates of train (fused .904
> there vs .756 rest), and the image 0.95-0.99 band is still inflated. Do not quote the
> 77.43% text / 80.84% fused numbers as clean accuracy. E47 (`e47_deleak_v3_dedup.py`,
> commit `aa316bd`) ran de-leak v3 + exact caption dedup: full text .7207 / fused .7918;
> clean subset (image<=.90 & caption<=.90, n=4,996) research-only fused .7082 top1 / .7039
> bal / .6874 F1, still optimistic (residual label/treatment words, 58% YouTube, 5,461 raw
> exact caption duplicates). Caption branch excluded from deployment claims; see
> `results/E47_DELEAK_V3.md`, `results/AUDIT_REPORT.md`.

## De-leak v2
Replaces the v3 class phrase + a curated synonym/abbreviation/subtype list per class
(bcc, scc, bowen, shingles, hives, ringworm, pityriasis, nevi, lentigines, molluscum,
kaposi, erysipelas, pemphigus, pemphigoid, ...; plus previously missed single words)
with "lesion". 54,963 of 67,970 captions contain replaced terms. Samples checked manually.

## Results

| model (v2 captions) | full top1 / F1 | dedup95 top1 / F1 | v1 reference (dedup95 top1 / F1) |
|---|---|---|---|
| union word+char TF-IDF text-only | 0.7893 / 0.7846 | 0.7743 / 0.7687 | 0.7687 / 0.7691 |
| union word+char TF-IDF + image | 0.8284 / 0.8224 | 0.8084 / 0.8012 | 0.8099 / 0.8037 |
| DermLIP text tower text-only | 0.5843 / 0.5820 | 0.5527 / 0.5514 | 0.5930 / 0.5958 |
| DermLIP text tower + image | 0.6660 / 0.6678 | 0.6316 / 0.6327 | 0.6485 / 0.6553 |

## Reading

1. **The union lexical model does not depend on class-name synonyms**: stripping them
   leaves text-only dedup95 F1 at 0.7687 (v1 0.7691) and fused 0.8012 (v1 0.8037).
   De-leaked clinical vocabulary (descriptors like burrows, herald patch, honey, targetoid,
   wheals, silvery scales...) still identifies the class very strongly.
2. **The DermLIP text tower was relying more on the leaked words**: text-only F1 0.5958 ->
   0.5514; fused 0.6553 -> 0.6327. Still well below the lexical union on v2.
3. Caveats remain: source-style shortcut (E35: source predictable 91%; per-source accuracy
   youtube .85 vs public .24); treatment words (acyclovir, isotretinoin, propranolol...)
   and some template/source terms remain in captions; in-domain labels noisy. Next checks:
   top v2 features for leftover leakage, then PAD-UFES-20 symptom recon (E37).
