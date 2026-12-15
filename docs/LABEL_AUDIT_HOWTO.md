# Label audit - how to do it

Prepared 15 Dec 2026. The kit is on this laptop at:

    D:\SkinShield\audit\audit.html

It contains 2,000 images, 40 per class, sampled from the sealed **training** split,
each shown with the class Derm1M claims for it.

## Why this matters more than another model

Six model-side attempts all landed at or below 0.420 macro-F1. The evidence says the
ceiling is the data, not the architecture. This audit measures the data directly:

- if expert agreement with the Derm1M label is **below ~85%**, then 0.42 is close to the
  label-noise ceiling and no model change will move it - the fix is labels;
- if agreement is **~95% or better**, the labels are fine, 0.42 is a modelling failure, and
  fine-tuning on more data becomes worth the GPU hours.

It is also the number a reviewer or a patent examiner will ask for and that we currently
cannot answer.

## How to run it

1. Double-click `D:\SkinShield\audit\audit.html` (opens in Edge or Chrome).
2. You will see one image, the claimed class, a progress bar, and four buttons.
3. Judge each image with **one keystroke**:

   | Key | Verdict | Use it when |
   |---|---|---|
   | **1** | Correct | the image clearly shows the claimed condition |
   | **2** | Wrong label | it is a skin lesion, but a different condition |
   | **3** | No lesion | no visible skin lesion: face, body part, scene, document, normal skin |
   | **4** | Unsure | image too poor, or you cannot tell |

   **Backspace** undoes the last judgement.

4. Progress saves automatically in the browser. You can close the page and come back -
   as long as you use the **same browser on the same machine** and do not clear site data.
5. Pace: about 3-4 seconds per image, so 2,000 images is roughly **2 hours**. Two sittings
   of an hour each is fine.
6. At the end click **Export CSV**. It downloads `audit_verdicts.csv`. Send that file back.

## What we compute from it

| Metric | What it tells us |
|---|---|
| overall agreement | the headline number for the paper and the patent |
| share of `no_lesion` | how much of the corpus is not a dermatology image at all |
| agreement per class | which of the 50 classes are unusable and should be dropped or merged |
| disagreement pattern | whether errors cluster in one family (e.g. dermatitis / eczema / psoriasis) |

That last one feeds directly into the v2 taxonomy: classes with poor agreement and heavy
confusion inside one family get merged or dropped, not tuned.

## Two practical notes

- **Judge the image, not the caption.** The claim comes from a web caption; your job is to
  say what the picture actually shows.
- **Do not skip the boring ones.** Normal skin and body-part shots are exactly the images
  that poison training, and they are the easiest to judge.

## After the csv comes back

1. I compute agreement, per-class and per-family breakdown, and write it into
   `results/LABEL_AUDIT.md`.
2. We apply the result:
   - agreement < 85%: rebuild the class list from what survived, retrain, and report the
     ceiling honestly;
   - agreement >= 95%: keep the 50 classes, adopt the 38-class v2 taxonomy for the reported
     numbers, and spend GPU hours on external data instead.
3. The v2 taxonomy is already coded in `codes/labels_v2.py` so every later run uses the same
   labels rather than re-deriving them by hand.
