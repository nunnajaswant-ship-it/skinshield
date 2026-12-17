# SkinShield text branch - current state and plan for a better text model

Prepared 17 Dec 2026. Facts from E1/E0 and the repo logs.

## 1. What the text branch is today

- **Encoder**: frozen DermLIP ViT-B-16 text tower (same CLIP family as the image
  encoder, 77-token context) -> 512-d caption embedding, l2-normalised; probe = logistic
  regression. Text features live in `E:\SkinShield\e1\txt.npy` (de-leaked caption
  embeddings, one per image row of the sealed split).
- **De-leak**: regex strips the condition phrase and its words >= 5 chars, then falls back
  to "skin image" if too short (`e1_extract.py` / `stage2_deleak.py`).
- **Data**: Derm1M captions (`truncated_caption`/`caption`), 423,016 image-text rows,
  web-sourced image descriptions (YouTube 47%, public sets, textbooks, IIYI ...).

### Honest numbers we already have (sealed split, 50-class, E1)

| configuration | acc | balanced | macro-F1 |
|---|---|---|---|
| image only (A, cls12 probe) | 0.4243 | 0.4493 | 0.4202 |
| **de-leaked text only** (distillation teacher, 3-way split) | 0.5428 | - | **0.5398** |
| image features + de-leaked text (D) | 0.6144 | 0.6379 | **0.6132** |
| raw (leaky) captions, old split | 0.8734 | 0.8785 | 0.8736 |
| de-leaked captions, old split | 0.6879 | 0.7046 | 0.6814 |

- 53% of captions literally named the diagnosis; the leak was worth ~0.19 macro-F1. The
  image-only branch was rebuilt on a sealed split since, the text branch was not.
- Stage-1 gate: old-split text_only 0.9292 acc (unsealed, leaky) - needs re-baselining.
- text -> image distillation failed (teacher 0.54 too weak).
- **Not yet done**: text baseline in v3 37-class taxonomy, dedup-corrected evaluation
  (E30/E31), any clean external text test.

### Structural problems

1. **Captions are not symptoms.** Derm1M text = poster-written image descriptions, often
   naming the diagnosis or describing the photo ("close-up view of..."). Deployment text
   = patient/health-worker symptom notes. A model trained on captions can learn caption
   artefacts rather than symptom -> disease logic.
2. **Label noise** (audit: 45.9% strict agreement) caps text-only metrics as it capped
   image-only.
3. **No clean external text benchmark** yet: DermaCon-IN / MILK10k / DERM12345 have no
   free-text symptom field.
4. English only; deployment may be Telugu/Hindi/Kannada/Tamil or translated ASR text.

## 2. Target text contract (deployment)

A rural-clinic triage form, optional but low-effort:
- structured slots: body site, duration band, itch, pain, bleed, growth, spread, fever,
  prior treatment, age, sex;
- optional free-text note (local language, translated to English or encoded multilingually).
- Model must work with missing text (fall back to image only), be calibrated, and fit the
  edge compute budget.

## 3. Plan

### Phase 0 - Re-baseline + de-leak audit (this week, CPU)
- **E33**: text-only and fused (image v3 model + text) baselines on the v3 37-class sealed
  split, with the E30/E31 dedup masks; top-1/3/5, balanced, macro-F1, per-class. Also
  re-measure the stage-1 gate (infectious vs non-infectious) on the sealed split with
  de-leaked text.
- **De-leak v2**: stricter phrase/synonym removal; an LLM-rewrite pass that turns captions
  into symptom-style descriptions without the diagnosis; measure residual leakage with a
  probe trained on the removed terms only + a keyword audit on a 200-caption sample.
- Exit: one honest text-baseline table + leak audit.

### Phase 1 - Text-encoder bake-off (frozen features, cheap)
Same de-leaked captions, same probe, compare:
- DermLIP text tower (current baseline)
- biomedical LM embeddings (PubMedBERT / BioLINK / SapBERT, mean-pooled)
- general sentence encoders (E5 / BGE / MiniLM) - likely stronger English semantics
- multilingual encoders (LaBSE / multilingual-E5) - for Indian-language text
- TF-IDF char n-grams (lexical sanity baseline)

Metrics: sealed top-1/3/5 + balanced + macro-F1, **fusion delta over the image v3 model**,
and size/latency for edge. Accept only what clears the detection floor (+1 pp+).
80k captions x a few CPU encoders is a few GPU/CPU hours, cached to .npy like E1.

### Phase 2 - Symptom-like text and a clean text test bed
- **PAD-UFES-20** (UFES, Brazil; CC BY): 1,373 patients, 1,641 lesions, 2,298 smartphone
  images, 6 classes (BCC, SCC, melanoma, nevus, SK, AK) with up to ~22 clinical features
  including age, sex, site, Fitzpatrick, diameter, **itch / grew / hurt / changed /
  bleed / elevation**, biopsy status. Map 5 classes onto v3 (drop AK) -> the first clean
  external *symptom+image* benchmark. Small and Brazilian: a check, not proof for India.
- **DermaCon-IN clinical fields** (age, sex, site, 47 descriptors) as a structured-clinical
  external check (concept/metadata model, not patient text).
- **Real Indian symptom text**: a structured form at the partner clinics (target 500-1,000
  cases with dermatologist diagnosis); translated free-text notes; optionally
  LLM-generated symptom vignettes per disease validated by a dermatologist (clearly marked
  synthetic).
- **Caption-to-symptom rewrite** of Derm1M (LLM) for training-time distribution alignment.

### Phase 3 - Model + fusion
- text representation = structured slots (small GBM/logistic) + free-text embedding.
- late fusion with calibrated logits, **missing-modality dropout** in training (text
  absent at inference is normal), fall back to image-only.
- keep the image branch frozen; report fused vs image-only E28 numbers on sealed +
  PAD-UFES + structured-clinical sets; per-class + gate.
- edge: MiniLM-class ONNX (or structured-only if free-text cost is too high).

### Phase 4 - Evaluation and guardrails
- sealed protocol + dedup masks; top-1/3/5, balanced, macro-F1; cluster bootstrap;
  per-class; calibration; robustness to empty/translated/noisy text.
- no text-fusion claim on external beds until a text-bearing external set is scored.
- safety: text never overrides the image for high-acuity classes without confidence.

## 4. Realistic expectations
- De-leaked caption text-only ~0.54 macro-F1 (noisy labels cap it); fusion with the old
  image probe gave +0.19 macro-F1. With the clean v3 image model the fusion increment will
  be smaller and concentrated in classes where images are weak (inflammatory, infectious,
  pigmentary).
- The bigger real gain is likely from **structured symptoms + a stronger encoder +
  clean-text training**, not caption tuning.
- A clean text-fusion claim needs PAD-UFES-20 and/or collected symptom data.

## 5. Immediate next actions
1. E33 text baseline script (sealed v3, text-only + fused, dedup masks).
2. PAD-UFES-20 download + recon.
3. De-leak v2 pilot (LLM rewrite) on 200 captions + leakage audit.
4. Draft the structured symptom form with the dermatology partner.
