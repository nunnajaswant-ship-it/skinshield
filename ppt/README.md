# SkinShield - Presentation Decks

## Technical review deck (HTML + editable PPTX, 23 slides, 18 Dec 2026)

| File | Use |
|---|---|
| `SkinShield_Technical_Review.html` | Browser version; arrow keys / on-screen arrows navigate; print to PDF for slides |
| `SkinShield_Technical_Review.pptx` | Editable PowerPoint version; same 16:9 design, text, cards, tables and bar rows as shapes/text boxes |
| `build_technical_review_pptx.py` | Rebuild script: `python ppt/build_technical_review_pptx.py` (needs playwright + python-pptx) |

Covers problem, solution, architecture, prerequisites, datasets, taxonomy, features, splits, image encoder bake-off (why DermLIP ViT-B-16), text encoder bake-off and selection, final image model and results, structured text form, caption audit exclusion, PAD-UFES/DermaCon fusion and final results. Every slide has a one-line `KEY TAKEAWAY` footer; slides after the problem statement are points-only. The old 4-slide pitch deck below is kept unchanged.

## 4-Slide Pitch Deck

Submitted to the **Brahmam Global Innovation Grand Challenge 2026**.

| File | Use |
|---|---|
| `SkinShield_PitchDeck.pdf` | Shareable version |
| `SkinShield_PitchDeck.pptx` | Editable source |

## Slides

1. **Title** — SkinShield: A Multimodal Edge-AI Framework for Real-Time Skin Disease Detection, Triage and Referral. Team: N. Jaswanth Sriram (Team Leader), Harini Shree R (Research Scholar), Dr. K. Deepa (Professor), Amrita Vishwa Vidyapeetham.
2. **Ideology of the Proposed Research Framework** — the full flowchart: image + symptom text + IoT sensor data → preprocessing / sensor conditioning → feature extraction → multimodal fusion → Stage 1 contagion gate → Stage 2 disease identification → explainable output → edge deployment → performance evaluation.
3. **Key Research Activities and Proposed Work** — five work packages: multimodal data integration, multimodal feature learning, two-stage safety-gated classification, edge deployment on Raspberry Pi / Jetson, and clinical validation with responsible AI.
4. **Support Needed** — from research to real-world rural healthcare: AI development, clinical partnerships, edge hardware, computing and storage, rural pilot access, funding and mentorship.
