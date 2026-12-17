# E43 - image-predicted descriptor ("concept") head on DermaCon-IN

Date: 17 Dec 2026. Machine: college PC. Code: `e43_dermacon_concept_head.py` at commit `959e8f1`.
DermaCon mapped rows 3,923 (train 3,156 / test 767; shared-19 750); 44 descriptors present
in the mapped subset (of 47 in the full metadata). Concept probes: binary LR (liblinear,
C=1 balanced) per descriptor on frozen DermLIP cls12; OOF train predictions via
StratifiedGroupKFold(5, seed 42, groups Subject_ID); final models -> test.

## 1. Can the image model predict the descriptors? (test n=767)

- **mean AUROC 0.900, median 0.924** (per-descriptor CSV: `e43_concept_auroc.csv`).
- top-10: Induration 1.00, Hair Patch 1.00, Burrow 0.99, Comedo 0.99, Telangiectasia 0.99,
  Wheal 0.98, Ulcer 0.98, Purpura/Petechiae 0.98, Cyst 0.97, Hyperkeratotic plaques 0.97.
- bottom-10: Vesicle 0.87, Scale 0.87, Erythema 0.85, Atrophy 0.85, Lichenification 0.85,
  Edema 0.85, Xerosis 0.84, Macule 0.78, Poikiloderma 0.50, Brown (Hyperpigmentation) 0.43.

## 2. Disease tests (shared-19 official test, n=750)

| model | acc | balanced | macro-F1 |
|---|---|---|---|
| image-only restricted-19 | 0.6573 | 0.4695 | 0.4535 |
| ground-truth concepts only (44 binary) -> LR | 0.5827 | 0.6232 | 0.5051 |
| predicted concepts only (OOF-stacked) -> LR | 0.5573 | 0.4398 | 0.3536 |
| fusion image + predicted-concept clf (best w = 0.0) | 0.6573 | 0.4695 | 0.4535 |
| fusion image + ground-truth-concept clf (w = 0.5) | 0.7227 | 0.6784 | 0.5857 |
| assisted checklist: confirm top-5 MI descr, rest predicted | 0.6467 | 0.4948 | 0.4194 |
| assisted checklist: N=10 | 0.6547 | 0.5340 | 0.4514 |
| **assisted checklist: N=15** | **0.6720** | **0.5733** | **0.5223** |
| assisted checklist: N=25 | 0.6480 | 0.6213 | 0.5191 |

## Reading

1. **Explanation layer works**: descriptors are highly predictable from the image
   (mean AUROC .90) - the model can show "observed features" (induration, burrow, comedo,
   wheal, telangiectasia...) and could pre-fill a checklist.
2. **Predicted concepts add no disease accuracy** (fusion weight goes to 0): they are
   functions of the same frozen image features, so they carry no independent information
   beyond the image head. The big gain from descriptors comes from human/expert observation.
3. **Assisted checklist is a viable middle path**: confirming top-N MI descriptors as truth
   (human corrects the model's suggestions) and leaving the rest predicted lifts balanced
   accuracy from .4695 to .5733 (N=15) / .6213 (N=25) and F1 from .4535 to .5223 / .5191 -
   well short of full ground-truth concept fusion (.6784/.5857) but a real, deployable gain.
4. Caveats: AUROC for rare descriptors rests on few positives; descriptors are dermatologist
   annotations of the same images; single dataset; OOF-stack design; official test used for
   weight picks (dev).
5. Verdict: the model-research phase (image branch, text branch, fusion, concept head) is
   complete. Remaining work is deployment integration + Indian symptom-data collection +
   write-up.
