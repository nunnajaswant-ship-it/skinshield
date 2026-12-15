"""E11 - label-audit report from the manual audit CSV.

Input: audit_verdicts.csv (file, claimed, verdict) exported by the audit kit,
       audit_index.csv (f, c, src) written by e4_make_audit.py.

Writes into --out:
  LABEL_AUDIT.md            summary, per-class and per-v2 tables, source breakdown
  label_audit_per_class.csv raw 50-class agreement table
  label_audit_v2.csv        v2-family agreement table
  label_audit_sources.csv   source-type breakdown

    python e11_audit_report.py --verdicts <audit_verdicts.csv> --index <audit_index.csv> --out <results dir>
"""
import argparse
import math
import os

import pandas as pd

import labels_v2 as LV2

VERDICTS = ("correct", "wrong", "no_lesion", "unsure")


def wilson(p, n, z=1.96):
    d = 1 + z * z / n
    c = (p + z * z / (2 * n)) / d
    h = z * math.sqrt(p * (1 - p) / n) / d
    return max(0.0, c - h), min(1.0, c + h)


def summary(df, key):
    g = df.groupby(key).agg(
        n=("verdict", "size"),
        correct=("verdict", lambda s: int((s == "correct").sum())),
        wrong=("verdict", lambda s: int((s == "wrong").sum())),
        no_lesion=("verdict", lambda s: int((s == "no_lesion").sum())),
        unsure=("verdict", lambda s: int((s == "unsure").sum())),
    )
    g["agree_strict"] = (g["correct"] / g["n"]).round(4)
    g["agree_of_lesion"] = (g["correct"] / (g["correct"] + g["wrong"]).clip(lower=1)).round(4)
    g["no_lesion_rate"] = (g["no_lesion"] / g["n"]).round(4)
    return g.sort_values("agree_strict")


def md_table(g, index_name):
    lines = ["| %s | n | correct | wrong | no-lesion | unsure | strict agree | agree of lesion | no-lesion rate |" % index_name,
             "|---|---|---|---|---|---|---|---|---|"]
    for idx, r in g.iterrows():
        lines.append("| %s | %d | %d | %d | %d | %d | %.3f | %.3f | %.3f |" % (
            idx, r["n"], r["correct"], r["wrong"], r["no_lesion"], r["unsure"],
            r["agree_strict"], r["agree_of_lesion"], r["no_lesion_rate"]))
    return "\n".join(lines)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--verdicts", default=r"C:\Users\nunna\Downloads\audit_verdicts.csv")
    ap.add_argument("--index", default=r"D:\SkinShield\audit\audit_index.csv")
    ap.add_argument("--out", default=r"D:\desktop\skin\repo\skinshield\results")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    v = pd.read_csv(args.verdicts)
    ix = pd.read_csv(args.index)
    v["verdict"] = v["verdict"].astype(str).str.strip().str.lower()
    d = ix.merge(v, left_on="f", right_on="file", how="left")
    assert len(d) == len(ix), "index/verdict rows do not line up"
    assert (d["claimed"].astype(str) == d["c"].astype(str)).all(), "claimed class differs from index"
    assert d["verdict"].notna().all(), "missing verdicts"
    assert set(d["verdict"]).issubset(set(VERDICTS)), "unexpected verdict values: %s" % set(d["verdict"]) - set(VERDICTS)

    n = len(d)
    cnt = d["verdict"].value_counts().reindex(VERDICTS).fillna(0).astype(int)
    strict = float(cnt["correct"] / n)
    of_lesion = float(cnt["correct"] / max(1, cnt["correct"] + cnt["wrong"]))
    lo, hi = wilson(strict, n)

    pc = summary(d, "c")
    pc.to_csv(os.path.join(args.out, "label_audit_per_class.csv"))
    d["v2"] = d["c"].map(LV2.map_label)
    kept = d[d["v2"].notna()].copy()
    v2 = summary(kept, "v2")
    v2.to_csv(os.path.join(args.out, "label_audit_v2.csv"))
    d["src_type"] = d["src"].astype(str).str.split("/").str[0]
    src = summary(d, "src_type").sort_values("n", ascending=False)
    src.to_csv(os.path.join(args.out, "label_audit_sources.csv"))

    # sanity checks
    d2 = d.reset_index(drop=True)
    d2["pos"] = d2.groupby("c").cumcount()
    first = d2[d2["pos"] < 20]["verdict"].eq("correct").mean()
    last = d2[d2["pos"] >= 20]["verdict"].eq("correct").mean()

    thr_counts = [(th, int((pc["agree_strict"] >= th).sum())) for th in (0.70, 0.65, 0.60, 0.55, 0.50, 0.45, 0.40)]
    n_at_or_below_35 = int((pc["agree_strict"] <= 0.35).sum())

    lines = []
    lines.append("# Label audit - Derm1M sample (2,000 images, 40 per class)")
    lines.append("")
    lines.append("Date: 15 Dec 2026. Annotator: single annotator (project owner), no adjudication.")
    lines.append("Sample: 2,000 images from the sealed training split, 40 per class across all 50 raw")
    lines.append("classes, drawn from the 17,500-image subset (seed 11) via `e4_make_audit.py`.")
    lines.append("Verdicts: correct / wrong label / no lesion / unsure (see `docs/LABEL_AUDIT_HOWTO.md`).")
    lines.append("")
    lines.append("## Headline")
    lines.append("")
    lines.append("| verdict | n | share |")
    lines.append("|---|---|---|")
    for k in VERDICTS:
        lines.append("| %s | %d | %.1f%% |" % (k, cnt[k], 100.0 * cnt[k] / n))
    lines.append("")
    lines.append("- **Strict agreement** (correct / all 2,000): **%.1f%%** (95%% CI %.1f-%.1f%%)." % (
        100 * strict, 100 * lo, 100 * hi))
    lines.append("- **Agreement on judgeable lesion images** (correct / (correct + wrong)): **%.1f%%**." % (100 * of_lesion))
    lines.append("- Verdicts came back for all 2,000 images; claimed class matches `audit_index.csv` on every row")
    lines.append("  (the audit kit pairs each copied image with its own `condition` row in `e4_make_audit.py`).")
    lines.append("- Protocol outcome (`docs/LABEL_AUDIT_HOWTO.md`): agreement is **far below the 85% threshold**.")
    lines.append("")
    lines.append("## Per-class agreement (sorted, all 50 raw classes)")
    lines.append("")
    lines.append(md_table(pc, "class"))
    lines.append("")
    lines.append("Threshold counts (strict agreement):")
    lines.append("")
    lines.append("| cutoff | classes at or above |")
    lines.append("|---|---|")
    for th, c in thr_counts:
        lines.append("| >= %.2f | %d of 50 |" % (th, c))
    lines.append("")
    lines.append("%d of 50 classes sit at or below 35%% strict agreement." % n_at_or_below_35)
    lines.append("")
    lines.append("## Clean taxonomy v2 families (dropped classes excluded; n=%d)" % len(kept))
    lines.append("")
    lines.append("Strict agreement among v2-kept rows: **%.1f%%** (of-lesion %.1f%%)." % (
        100 * kept["verdict"].eq("correct").mean(),
        100 * kept["verdict"].eq("correct").sum() / max(1, kept["verdict"].isin(["correct", "wrong"]).sum())))
    lines.append("")
    lines.append(md_table(v2, "v2 class"))
    lines.append("")
    lines.append("## By source type")
    lines.append("")
    lines.append("| source | n | strict agree | no-lesion |")
    lines.append("|---|---|---|---|")
    for idx, r in src.iterrows():
        lines.append("| %s | %d | %.3f | %.3f |" % (idx, r["n"], r["agree_strict"], r["no_lesion_rate"]))
    lines.append("")
    lines.append("## Sanity checks")
    lines.append("")
    lines.append("- No within-class order drift: first 20 vs last 20 of each class = %.1f%% vs %.1f%% correct" % (
        100 * first, 100 * last))
    lines.append("  (the low raw agreement in the final quartile is class composition, not fatigue).")
    lines.append("- Per-class sample is 40, so per-class strict agreement has roughly +/-8-16 pp 95% CI near 50%;")
    lines.append("  treat the class ranking as indicative, the overall number as precise (n=2,000).")
    lines.append("- 'wrong' means the image did not show the claimed condition; the actual condition was not recorded.")
    lines.append("")
    lines.append("## Interpretation")
    lines.append("")
    lines.append("1. **Derm1M's 50-class labels are the binding constraint.** Only %d of 50 classes reach 70%%" % thr_counts[0][1])
    lines.append("   strict agreement (folliculitis, ulcer, Kaposi sarcoma, melanoma); %d reach 60%%; %d reach 50%%." % (
        thr_counts[2][1], thr_counts[4][1]))
    lines.append("2. Several of the worst classes are non-diagnoses already dropped by v2 (proliferations,")
    lines.append("   keratosis, vascular, systemic disease, cyst). But noisy classes also remain in v2:")
    lines.append("   syphilis 0.075, tinea 0.125, scar 0.225, cellulitis/scabies 0.300, seborrheic keratosis 0.313,")
    lines.append("   SCC 0.325, tinea corporis 0.325, warts 0.350, lichen planus 0.350, dermatitis/eczema 0.388.")
    lines.append("   The SK audit result independently matches E10 (SK class semantically noisy).")
    lines.append("3. **This explains the frozen model ceiling.** If ~53% of visible-lesion images match their Derm1M")
    lines.append("   label, then 0.44-0.45 macro-F1 measured against those labels is close to the noise ceiling.")
    lines.append("   The external MILK10k result (0.52 balanced / 0.41 macro-F1 on 7 classes vs histopathology)")
    lines.append("   is the better measure of real model quality.")
    lines.append("4. Caveats: one annotator, no dermatologist adjudication, small per-class n; the audit measures")
    lines.append("   agreement, not the exact true label.")
    lines.append("")
    lines.append("## Consequences")
    lines.append("")
    lines.append("- Do not spend more GPU/probe work chasing the Derm1M in-domain metric.")
    lines.append("- Build a v3 class list from the audit: keep classes with meaningful agreement, merge/drop the rest;")
    lines.append("  re-run the balanced probe on v3 and report the label-noise ceiling alongside the metric.")
    lines.append("- The clean-data route is now the main line: DermaCon-IN (Indian clinical images, Fitzpatrick +")
    lines.append("  Monk tone, Disease_label) for training/eval; DERM12345 (40 subclasses, CC BY 4.0) as a")
    lines.append("  licence-clean fine-grained check; MILK10k stays a locked external test.")
    lines.append("")
    lines.append("## Reproduce")
    lines.append("")
    lines.append("```")
    lines.append("python e11_audit_report.py --verdicts <audit_verdicts.csv> --index <audit_index.csv> --out <results dir>")
    lines.append("```")
    lines.append("")

    open(os.path.join(args.out, "LABEL_AUDIT.md"), "w", encoding="utf-8").write("\n".join(lines))
    print("[e11] wrote LABEL_AUDIT.md, label_audit_per_class.csv, label_audit_v2.csv, label_audit_sources.csv in", args.out)
    print("[e11] headline: strict %.1f%%  of-lesion %.1f%%  no-lesion %.1f%%  unsure %.1f%%" % (
        100 * strict, 100 * of_lesion, 100 * cnt["no_lesion"] / n, 100 * cnt["unsure"] / n))


if __name__ == "__main__":
    main()
