# External datasets: DermaCon-IN and MILK10k - reference notes

Prepared 16 Dec 2026. Facts from the dataset publications / archive pages and from our own
inventory runs (`e12_dermacon_inspect.py`, `e5_inspect_dataset.py`).

## DermaCon-IN

**Paper.** "DermaCon-IN: A Multi-concept Annotated Dermatological Image Dataset of Indian Skin
Disorders for Clinical AI Research". arXiv:2506.06099 (v1 Jun 2025, v2 Jan 2026).
Accepted at **NeurIPS 2025 Datasets & Benchmarks Track**.

**Authors.** Shanawaj S Madarkar*, Mahajabeen Madarkar*, Madhumitha Venkatesh*, Deepanshu
Bansal, Teli Prakash, Konda Reddy Mopuri, Vinaykumar MV, KVL Sathwika, Adarsh Kasturi, Gandla
Dilip Raj, PVN Supranitha, Harsh Udai (*equal contribution).
Affiliations include the Department of Artificial Intelligence, IIT Hyderabad; S R Patil
Medical College; S Nijalingappa Medical College; Sri Chamundeshwari Medical College; Indian
Navy; IIT Hyderabad interns.

**What it is.** 5,450 high-resolution clinical photographs from **3,002 patients** collected in
outpatient clinics across **North Karnataka / South India** (cohort from Karnataka,
Maharashtra, Goa, Andhra Pradesh), 2024-2025. Multi-institutional: three tertiary-care
hospitals and affiliated regional clinics. Ethics: IIT Hyderabad IEC protocol
IITH/IEC/2025/01/05.

**How images were taken.** Smartphones/cameras (108 MP Android, 48 MP iPhone Pro, 12-36 MP),
ambient clinical lighting, lesional body part with surrounding skin kept for anatomical
context. Mean resolution 2,300 x 2,057 px (range 296-4,608). Faces masked/cropped for privacy.

**Annotation.** Four board-certified dermatologists (11, 3, 3, 1 years experience). All images
annotated; 10-15% of each batch cross-reviewed; Cohen's kappa 0.84; disagreements resolved by
consensus or a third expert. Inclusion: clinically confirmed diagnosis agreed by two
dermatologists or follow-up validation, complete metadata, gradable image. Exclusion: poor
quality, obstructions (tattoos, accessories), missing metadata, ambiguous diagnosis.

**Label structure.** Three-tier hierarchy adapted from Rook's Textbook of Dermatology:
- 8 Main classes (aetiology-based): Infectious Disorders 2,227; Inflammatory Disorders 1,592;
  Pigmentary Disorders 831; Skin Appendages Disorders 480; Other skin disorders 159;
  Keratanisation Disorders 72; Neoplasms and tumors 52; No Definite Diagnosis 37.
- 19 Sub classes (include hybrid co-occurrence groups, e.g. Inflammatory + Infectious -
  Bacterial 104).
- 245 Disease labels (long-tailed). Top: Vitiligo 601, Tinea Cruris 545, Tinea Corporis 323,
  Scabies 183, Acne 181, Psoriasis 159, Eczema 156, Contact Dermatitis 141, Tinea Faciei 137,
  Steroid Modified Tinea 114, Candidal Intertrigo 112, Alopecia Areata 83, Melasma 80,
  Tinea Versicolor 78, Acne Conglobata 76, Infected Eczema 73, ...

**Concept annotations.** 47 lesion descriptors + 49 body-part locations = 96 concepts per
image (e.g. Descriptor_Plaque, Descriptor_Pigmented, Descriptor_Scale; Body_part_Back ...).
**Skin tone.** Fitzpatrick (FST 3: 1,403; FST 4: 2,620; FST 5: 1,285; FST 6: 136) and Monk
Skin Tone (MST 4: 152; MST 5: 1,272; MST 6: 1,961; MST 7: 1,684; MST 8: 368; MST 9: 7).
**Quality fields.** Gradability (all Yes), Quality (sufficient 5,429; no discernible pathology
19; insufficient 2), Confidence 1-5 (5: 5,209). Sex: male 3,386 / female 2,064.

**Files (Harvard Dataverse download).** README.md, Metadata_schema.md, METADATA/
Skin_Metadata-1.csv (5,450 rows x 14 cols: Age, Body_part, Descriptors, Confidence,
Disease_label, Fitzpatrick, Gradability, Image_name, Main_class, Monk_skin_tone, Quality,
Sex, Sub_class, Subject_ID), train_split-1.csv (4,399 rows x 108 cols), test_split-1.csv
(1,051 rows x 108 cols), DATASET/DATASET_0.zip + DATASET_1.zip (5,450 JPGs; 2,626 + 2,824),
checkpoints/ (CBM_MC_best_model.pth, CBM_SC_MC_type1.pth, CBM_SC_MC_type2.pth,
Swin_MC_best_model.pth), training scripts and two inference notebooks.

**Official split.** Subject-wise 80:20: train 4,399 images / 2,396 subjects, test 1,051
images / 606 subjects, **0 subject overlap** (verified in our inventory).

**Licence.** CC BY-NC-SA 4.0 (non-commercial, share-alike). Available on Harvard Dataverse.
Code on GitHub.

**Paper benchmarks (their numbers).** 8-class Main-class task: best Swin-B/4W12-384 70.41%
accuracy, 45.06% balanced accuracy, F1 69.69. 19-subclass task 58.27% accuracy. Concept
Bottleneck Models (47 descriptors / 49 body parts / both) reported as well.

**Our use.** Mapped 102 of its 245 labels onto 34 of our 38 v2 classes (72.0% = 3,923
images; 3,156 official-train rows used for training with weight x5). Shared classes with
>= 15 images = 20 classes, n = 3,843. Used as dev set + clean training source; evaluated on
its official test split. Results: `results/E14_DERMACON_IN.md` ... `E17_FULL_COMBINED.md`.

## MILK10k

**Paper.** "MILK10k: A Hierarchical Multimodal Imaging-Learning Toolkit for Diagnosing
Pigmented and Nonpigmented Skin Cancer and its Simulators".
Journal of Investigative Dermatology, 2026 Feb;146(2):357-364.e7. DOI
10.1016/j.jid.2025.06.1594 (online Jul 2025; article CC BY 4.0).
ISIC Archive dataset DOI **10.34970/648456** ("MILK study team", licence **CC-BY-NC**).
Benchmark challenge subset: "MILK10k Benchmark" within ISIC.

**Authors.** Philipp Tschandl, Bengu Nisa Akay, Cliff Rosendahl, Veronica Rotemberg, Verche
Todorovska, Jochen Weber, Anna Katharina Wolber, Christoph Muller, Nicholas Kurtansky, Allan
Halpern, Wolfgang Weninger, Harald Kittler.

**Originating institutions.** Department of Dermatology, Medical University of Vienna;
Department of Dermatology, Ankara University; Mayne Academy of General Practice, University
of Queensland; Dermatology Service, Memorial Sloan Kettering Cancer Center (New York);
independent researcher (Skopje).

**What it is.** 10,480 images = **5,240 lesions, each with a paired clinical close-up AND a
dermatoscopic image**. **95.7%** of lesions biopsied/excised with histopathology as ground
truth. Metadata: age (5-year intervals), sex, anatomic site, skin tone (6 levels 0 very dark
... 5 very light, distinct from Fitzpatrick), diagnosis hierarchy (diagnosis_1..4), ground
truth method, image type, lesion id, melanocytic flag. Diagnoses mapped to the ISIC-Dx tree
(specific diagnosis + parent branch) and to **11 broad categories**: bcc, nv, bkl, sccka
(SCC/keratoacanthoma), mel, akiec, df, inf (inflammatory/infectious), vasc, ben_oth, mal_oth.
**MONET** concept annotations: 7 groups (ulceration/crust, hair, vessels, erythema,
pigmentation, immersion fluid, markings) as probabilities. Where a dermoscopic image already
existed in ISIC, its ISIC id is reported.

**Files (344.7 MB bundle).** images/ (10,480 JPGs), metadata.csv (10,480 rows x 17 cols),
licenses/, supplements/training_input.csv (2.5 MB; model input metadata incl. skin tone,
MONET), supplements/training_supp.csv (626 KB; diagnosis_full, confirmation type), etc.

**Our use.** Clinical close-ups only (device-relevant modality): 5,240 rows. Mapping to our
v2 taxonomy gave **4,635** evaluable images in 7 classes: BCC 2,522, nevus 746, SCC 491,
melanoma 450, SK 340, dermatofibroma 52, hemangioma 34. No official train/test split in the
release - we score all mapped clinical close-ups as a blind external test (never trained on).
Tone distribution of mapped rows: 0: 3, 1: 66, 2: 445, 3: 2,809, 4: 962, 5: 350.

**Results (ours).** `results/E6_E7_EXTERNAL_MILK.md`, `E17_FULL_COMBINED.md`,
`E18_DERM12345.md`. Headline: 38-class combined-model head accuracy 0.5853; restricted
7-class probe 0.6263 acc / 0.5183 balanced / 0.4108 macro-F1; within-MILK 5-fold CV ceiling
0.6451 / 0.6616 / 0.5151; zero-shot text prototypes 0.5991 / 0.4535 / 0.3839.

## Side-by-side

| | DermaCon-IN | MILK10k |
|---|---|---|
| Origin | South India outpatient clinics (IIT Hyderabad + medical colleges) | Vienna, Ankara, Queensland, MSKCC, Skopje |
| Images | 5,450 clinical photos | 10,480 = 5,240 lesions x 2 modalities |
| Patients | 3,002 | 5,240 lesions |
| Modalities | clinical photograph (multi-lesion, contextual) | paired clinical close-up + dermoscopy |
| Labels | 245 diseases; 8 main / 19 sub classes; Rook's-based | ISIC-Dx hierarchy; 11 broad categories |
| Ground truth | 4 board-certified dermatologists, kappa 0.84 | 95.7% histopathology |
| Tone | Fitzpatrick 3-6 + Monk 4-9 | 6-level skin tone 0-5 (not Fitzpatrick) |
| Concepts | 47 descriptors + 49 body parts | MONET (7 concept groups, probabilities) |
| Official split | 4,399 train / 1,051 test, subject-wise, 0 overlap | none in release; separate challenge benchmark |
| Licence | CC BY-NC-SA 4.0 | CC-BY-NC (dataset); article CC BY 4.0 |
| Role in our work | dev set + clean training data (x5) | blinded external test (7 classes) |

## Why both matter to the story

- DermaCon-IN is the **Indian-skin clinical** test: exactly the population and conditions the
  device will see (fungal, inflammatory, pigmentary, acne). Its labels are expert-made with
  published inter-rater kappa.
- MILK10k is the **histopathology-grounded** test: lesion classes with objective labels, a
  paired-modality design, and a tone field - ideal for checking whether the lesion classes
  generalise and for skin-tone analysis.
- Both are non-commercial licences (CC BY-NC-SA / CC-BY-NC) - fine for research and the patent
  evidence, a constraint for a product.
