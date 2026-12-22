# Contagion Gate Plan - contagious vs non-contagious safety engine

**Date:** 22 Dec 2026  
**Status:** Planned for later; not implemented. Current workstream paused for IoT sensor integration.  
**Scope:** Add a safety-first gate in front of the existing 37-class SkinShield triage demo so the system first decides whether an image is possibly contagious/spreadable, and only then predicts specific disease possibilities.

---

## 1. Executive summary

- The deployed SkinShield app is a single closed-set 37-class softmax head (`models/unified37.npz`). It always returns top-5 classes from those 37 classes.
- There is **no separate contagious/non-contagious head**, no `normal/no-lesion/unknown` class, and no deployed Stage-1 gate.
- The earlier Stage-1 experiment in the prototype repo used Derm1M `infectious vs non-infectious` hierarchy labels, was never externally validated, and is not part of the final unified 37-class model.
- Therefore a contagious disease misclassified into a non-contagious class is shown as non-contagious. This is an architecture and data gap, not a small UI bug.
- Fix: build a separate, high-sensitivity safety gate using a shared frozen DermLIP image encoder and small calibrated heads. Do not derive the gate only from the 37-class argmax.
- Binary "contagious vs non-contagious" alone is unsafe: serious non-contagious conditions (melanoma, BCC, SCC, Kaposi sarcoma, cellulitis, etc.) also need referral. Use separate safety tiers:
  1. **possible spreadable / contagious infection** -> refer immediately
  2. **urgent non-contagious condition** -> refer promptly
  3. **non-contagious routine** -> top-k possible classes
  4. **normal / no lesion / non-skin / unknown** -> no disease prediction; advise clinician if concerned

---

## 2. Why the current 37-class model fails the gate requirement

1. **No gate exists in deployment.** The 37-class head must choose one of 37 classes; it cannot output "contagious", "unknown", or "no lesion".
2. **Only about 8 of 37 classes are clearly person-to-person contagious:** tinea, scabies, impetigo, warts, molluscum contagiosum, herpes simplex, herpes zoster, syphilis.
3. **Infectious is not the same as contagious.** Cellulitis and folliculitis are infectious but not usually spread person-to-person; they still need clinical care. `cellulitis`, `folliculitis`, `erythema multiforme`, `drug eruption`, cancers, etc. need urgent/non-contagious referral logic.
4. **Taxonomy misses major rural-India conditions:** leprosy, pediculosis/lice, pityriasis versicolor, candidiasis, pyoderma/furunculosis, cutaneous TB, chickenpox/varicella, and others. A closed 37-class head forces these into a wrong known class.
5. **Structured inputs are not supervised for contagion.** The 6 symptom flags are supervised only by PAD-UFES-20's 5 non-contagious classes (BCC, SCC, melanoma, nevus, seborrheic keratosis). Descriptor/metadata tokens are supervised mainly by DermaCon-IN mapped rows. Five of the 37 classes have no structured supervision at all.
6. **Training labels are noisy.** SkinShield's own Derm1M label audit found 45.9% strict agreement on sampled images, with much lower agreement for some classes (for example tinea about 12.5%, syphilis about 7.5%). A safety gate trained only on those labels without clinical validation would repeat the problem.
7. **Old Stage-1 results are not sufficient.** The old experiment reported about 93.1% sensitivity on Derm1M's infectious vs non-infectious split, but it was not "contagious vs non-contagious", not externally validated, and not in the deployed app.
8. **No OOD / normal-skin rejection in the current reverted demo.** Normal skin, non-skin images, poor photos, or diseases outside the 37 list are all forced into one of the 37 classes.

---

## 3. Rural-India epidemiology evidence

Rural India has both infectious and non-infectious skin disease, but infections are a very large part of the burden, especially fungal infections, scabies, and bacterial pyoderma.

| Setting | Key finding | Source |
|---|---|---|
| Rural camps, Pudukottai, Tamil Nadu (2025) | 25% of 5,870 attendees had skin complaints; infections 31.6% of skin cases; fungal infections 71.6% of infections; top infections tinea corporis, pyoderma, pityriasis versicolor, scabies, warts | https://ijced.org/archive/volume/10/issue/4/article/7976 |
| Rural camp, Kausambi / Allahabad | Infective disorders 59.1%; fungal 54.5% of infective; scabies 23%; bacterial 16.9%; leprosy 3.8% | https://pmc.ncbi.nlm.nih.gov/articles/PMC2763758 |
| Rural OPD, Belthangady, Karnataka | Communicable 59.9% vs non-communicable 40.1%; fungal 60.3% of communicable; tinea corporis 62.2% of fungal; scabies common | https://www.ilds.org/what-we-do/our-foundation/csh-journal/Epidemiological-snapshot-of-dermatological-conditions-in-a-rural-healthcare-setting |
| Tribal villages, Dahod, Gujarat | Skin disease confirmed in 20% of 2,214 people; infections and eczema together two-thirds of skin disease | https://pmc.ncbi.nlm.nih.gov/articles/PMC7467180 |
| GBD 2017, India | Skin/subcutaneous diseases 4.02% of total YLD; infections/infestations about 30% of skin YLD (fungal 12.6%, viral 10.0%, scabies 10.3%) | https://ijdvl.com/the-burden-of-skin-diseases-in-india-global-burden-of-disease-study-2017 |
| WHO | Scabies affects >200 million people at any time; 5-50% of children in resource-poor tropical areas; spreads by skin-to-skin contact | https://www.who.int/news-room/fact-sheets/detail/scabies |

### Common rural conditions by category

**Usually contagious / spreadable by contact or close contact**

- Dermatophytosis / tinea: tinea corporis, cruris, capitis, pedis
- Scabies; pediculosis (lice)
- Impetigo and pyoderma / furunculosis
- Viral warts; molluscum contagiosum
- Herpes simplex; herpes zoster (lesion contact can transmit varicella to susceptible people)
- Syphilis and other skin STIs
- Leprosy (low transmissibility but public-health critical; not in current 37)

**Infectious but not usually person-to-person contagious**

- Cellulitis, folliculitis, candidiasis, pityriasis versicolor (usually not contagious), some fungal/opportunistic infections

**Common non-contagious**

- Eczema / dermatitis, acne, pigmentary disorders (vitiligo, melasma), psoriasis, urticaria, seborrheic dermatitis, alopecia, benign lesions

**Implication:** the current 37-class list is not aligned with the major rural-India burden. The gate taxonomy must include rural priorities or route out-of-scope cases to "unknown / clinician review".

---

## 4. Candidate methods (all approaches considered)

| Approach | What it does | Data needed | Verdict |
|---|---|---|---|
| A. Current 37-class probability aggregation | Sum probabilities of the 8 contagious classes | Existing model only | Reject as a safety gate: inherits every misclassification, no unknown/normal class |
| B. Dedicated binary image head on frozen DermLIP features | Logistic regression or small MLP: image feature -> contagious vs non-contagious | Existing E1 features + mapped labels; buildable now as a baseline | Fastest real baseline; tiny model; runs in NumPy on Jetson |
| C. Multimodal gate: image + symptoms + metadata + descriptors | Train gate over image feature plus structured tokens | Needs sources with both structured inputs and labels | Main candidate for final design; data coverage is the bottleneck |
| D. Multi-task / hierarchical heads | Shared feature encoder; Gate 0 (lesion/normal/OOD), Gate 1 (contagious/urgent/other), Stage 2 class head | Labeled data for all tasks | Best target architecture after collecting data |
| E. OOD / abstention models | Mahalanobis distance, kNN/prototypes, energy/entropy, Deep Isolation Forest, explicit no-lesion class | Normal/no-lesion/OOD validation data | Required for Gate 0; normal-skin detection is a separate problem from contagion |
| F. Retrieval / nearest-reference prototypes | Compare image embedding with curated reference embeddings | Clean reference library | Useful for interpretability/top-k hints; not sufficient as sole gate |
| G. Vision-language / zero-shot text prompts | DermLIP text embeddings for "contagious skin infection" and related prompts | Text encoder + validation | Research alternative only; no claim without external validation |
| H. Fine-tune DermLIP / LoRA on rural data | Adapt encoder to Indian rural skin images | Large clean rural dataset + GPU | Later after data; strongest potential, not first step |
| I. Red-flag questionnaire + human referral rules | Spreading, fever, pain, blisters, purulent, unwell -> refer regardless of image | No training data | Always include as a safety net, especially when image uncertain |
| J. Calibrated ensemble + conformal / selective threshold | Combine image gate + OOD + symptom rules; choose threshold for high sensitivity | Validation set | Deployment wrapper, not a standalone model |

### Supporting literature / candidate data

- Derm1M: million-scale vision-language dermatology dataset; clinical ontology with >390 conditions and four hierarchy levels: https://arxiv.org/abs/2503.14911
- SCIN: 10,000+ dermatology images with dermatologist labels, self-reported symptoms, demographics, estimated Fitzpatrick and Monk skin tone; US internet-user data, external-domain only; check license first: https://github.com/google-research-datasets/scin and https://research.google/blog/scin-a-new-resource-for-representative-dermatology-images
- OOD detection for long-tailed/fine-grained skin lesions: https://research-repository.rmit.edu.au/ndownloader/files/67412235/1
- "Does your dermatology classifier know what it doesn't know?": https://pubmed.ncbi.nlm.nih.gov/34731777
- Dedicated infectious vs non-infectious CNN example (research context only): HSCFNet, https://onlinelibrary.wiley.com/doi/10.1002/ima.70052

---

## 5. Recommended architecture

Do not use one 37-class argmax. Use a two-stage / multi-head safety flow:

```text
Input: image + symptoms + metadata + descriptors
                |
                v
[Gate 0] Quality / normal / OOD / unknown
  - no visible lesion, non-skin, poor image, outside scope
  - -> no disease prediction; advise clinician if concerned
                |
                v
[Gate 1] Safety gate (high sensitivity)
  - possible spreadable / contagious infection
  - urgent non-contagious condition (possible cancer, severe infection)
  - other non-contagious
                |
        +-------+------------------+
        |                          |
   contagious/urgent           non-contagious
        |                          |
  refer immediately           [Stage 2] specific
  + optionally show            top-k over full
  top probable contagious     taxonomy, including
  categories for clinician     contagious classes
```

### Safety rules

1. Never let "non-contagious" mean "safe." Serious non-contagious conditions (melanoma, BCC, SCC, Kaposi sarcoma, cellulitis, etc.) also need prompt referral.
2. Gate 1 must optimize sensitivity for spreadable/infectious disease, not overall accuracy. Over-referral is acceptable; falsely calling a contagious disease non-contagious is the worst error.
3. Stage 2 can predict contagious disease names too, but only under the referral path for clinician/ASHA use. For ASHA-facing output, show referral first; show probable conditions only as "possible, not a diagnosis."
4. Gate 0 is separate. A manual normal-skin radio or confidence threshold is not a real OOD solution; we need validated normal/no-lesion/non-skin data.
5. Reuse the existing Jetson vision encoder. Gate inference can use the existing TensorRT 512-d feature plus small NumPy heads; latency impact is negligible. No backbone change is needed for v1.
6. Wording: avoid definitive "you have a contagious disease" labels; use "possible spreadable infection - see a doctor/ASHA; avoid sharing towels/clothes until checked" to reduce stigma and false certainty.

### Planned label tiers

- `contagious_spreadable`: likely spread person-to-person (tinea, scabies, impetigo, warts, molluscum, HSV, HZ, syphilis, leprosy in scope, etc.)
- `infectious_not_usually_contagious`: cellulitis, folliculitis, candidiasis, etc.
- `urgent_noncontagious`: melanoma, BCC, SCC, Kaposi sarcoma, erythema multiforme, drug eruption, bullous disease, EB, vasculitis, lupus, etc.
- `routine_noncontagious`: eczema, acne, psoriasis, vitiligo, urticaria, etc.
- `normal_or_ood`: normal skin, no lesion, non-skin, unusable image, unknown

Build this map at condition level, not via Derm1M's raw infectious flag. A condition can be infectious without being contagious.

---

## 6. Phased execution plan

### Phase 0 - Label definition and baseline experiments on existing data

Can be done on the college PC without new data collection; research baseline only.

1. Create `contagion_label_map` for the 37 classes plus Derm1M hierarchy:
   - contagious/spreadable
   - infectious but not usually person-to-person
   - urgent/serious non-contagious
   - non-contagious routine
   - normal/no-lesion/unknown where data permits
2. Do not use Derm1M raw `infectious` field directly; map at condition level.
3. Train and compare:
   - current 37-class probability-sum baseline;
   - image-only binary logistic gate on frozen DermLIP features;
   - small MLP gate;
   - multimodal gate using available symptoms/metadata/descriptors;
   - simple OOD scores (max probability, margin, entropy, Mahalanobis on features).
4. Evaluate on:
   - Derm1M sealed test (with label-noise caveat);
   - DermaCon-IN official test mapped to contagion labels;
   - any external data available locally.
5. Report per-class contagious recall, false reassurance rate, specificity, NPV, and confusion matrix. Derm1M results are internal baseline only.

### Phase 1 - External public data check

- Investigate SCIN as an external common-dermatology dataset (10,000+ images, dermatologist labels, symptoms, Fitzpatrick/Monk skin tone, demographics; US internet users; check license and label mapping).
- Use only as external-domain sanity check, not rural-India proof.
- Review published OOD dermatology methods for Gate 0.

### Phase 2 - Rural Indian data

This is the real blocker for a clinically safe gate.

Need clinician-confirmed data from rural/community settings:

- skin images + symptoms + metadata
- diagnosis/condition label
- contagious vs infectious vs urgent vs routine label
- normal/no-lesion/non-skin images
- skin tone, age, sex, site
- enough examples of contagious classes: tinea, scabies, impetigo, warts, molluscum, HSV/HZ, syphilis, leprosy, etc.
- patient-level and site/time-separated validation

Without this, we can build a research baseline but cannot honestly claim the gate works for rural India.

### Phase 3 - Train, calibrate, validate

- Train multi-task/cascade model on frozen DermLIP features + structured tokens.
- Pick thresholds for high contagious sensitivity on validation.
- Evaluate external data and prospective silent mode in a clinic/ASHA setting.
- Report sensitivity, false reassurance rate, NPV, per-class recall, OOD AUROC, calibration, skin-tone/age subgroups.
- Only deploy after passing pre-agreed safety thresholds.

### Phase 4 - Jetson integration

- Add small gate weights to existing `.npz` or a separate `gate.npz`.
- Use existing TensorRT 512-d feature; no vision backbone change for v1.
- Update UI flow:
  - contagious/infectious -> "See a doctor/ASHA immediately; avoid sharing towels/clothes"
  - urgent non-contagious -> "See a doctor/dermatologist promptly"
  - normal/unknown -> "No disease prediction; clinician if concerned"
  - other -> top-5 possible classes + disclaimer
- Log gate output for audit; never show a disease top-5 as reassurance for a positive/uncertain gate.

---

## 7. Evaluation metrics

Primary safety metrics:

- **Contagious sensitivity / recall** (most important)
- **False reassurance rate** = P(gate says non-contagious | true contagious)
- **Negative predictive value** for contagious disease
- **Urgent-case sensitivity**
- **OOD AUROC** for normal/no-lesion/unknown
- Per-class recall for tinea, scabies, impetigo, warts, molluscum, HSV/HZ, syphilis, leprosy
- Specificity / over-referral rate (secondary; acceptable to trade for sensitivity)
- Calibration and subgroup performance (skin tone, age, sex, site)
- External site/time validation and patient-level splits
- Prospective silent-mode clinic/ASHA evaluation before any clinical claim

Do not report one overall accuracy as the safety claim. A single missed contagious case is the failure that matters.

---

## 8. Decisions pending discussion

1. **Definition of "contagious":** person-to-person spread only, or any infectious condition needing treatment? Recommendation: separate flags for `possible spreadable/contagious` and `urgent non-contagious`.
2. **Data access:** Can we get rural clinic/ASHA images with clinician labels, or for now only Derm1M/DermaCon/PAD/SCIN? This determines whether we can build something real or only a research baseline.
3. **Contagious output:** If Gate 1 is positive, should UI show only "visit doctor immediately," or also top-3 probable contagious conditions for the clinician? Recommendation: referral first + top-3 clinician-facing possibilities.
4. **Professor demo:** Keep current always-top-5 37-class app as a clearly labelled research prototype, and build the new gate separately until validated?
5. **Pre-agreed safety thresholds:** What sensitivity/NPV must be reached before deployment? (Set before testing to prevent moving targets.)

---

## 9. Immediate recommendation

Start **Phase 0 only** when the contagion gate workstream resumes:

- build the label map and binary-gate baselines on the college PC,
- do not change the current Jetson demo,
- review the baseline numbers with the client,
- then decide whether to invest in rural data collection and a full safety-gate validation.

**Owner:** Athena / SkinShield team  
**Next workstream now:** IoT sensor integration (this plan is parked).
