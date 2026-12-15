"""E1d - distil the de-leaked text teacher into the image-only model.

The picture: image features alone give 0.420 macro-F1 on the sealed test; the
text branch gives 0.613. Text is not available at inference (the device reads a
photo, not a caption), but it IS available at training time. So we train the
image model to imitate the text teacher's probability distribution.

Everything runs on cached features, CPU, ~1-2 minutes.

    python e1_distill.py --feat E:\\SkinShield\\e1 --split E:\\SkinShield\\e0\\split_3way.csv \
        --manifest E:\\SkinShield\\manifest.csv
"""
import argparse
import json
import os

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
import torch.nn.functional as F
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def metrics(pred, y):
    return (round(float(accuracy_score(y, pred)), 4),
            round(float(balanced_accuracy_score(y, pred)), 4),
            round(float(f1_score(y, pred, average="macro", zero_division=0)), 4))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_3way.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--epochs", type=int, default=40)
    args = ap.parse_args()

    torch.manual_seed(args.seed)
    np.random.seed(args.seed)

    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    spl = pd.read_csv(args.split)
    m = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(m).values
    if pd.isna(split).any():
        raise SystemExit("some rows are not in the split file")

    man = pd.read_csv(args.manifest, low_memory=False)
    cls_col = "condition" if "condition" in man.columns else "disease_label"
    meta = man[["filename", cls_col]].drop_duplicates("filename")
    meta = idx[["filename"]].merge(meta, on="filename", how="left")
    classes = sorted(meta[cls_col].astype(str).unique())
    c2i = {c: i for i, c in enumerate(classes)}
    y = np.array([c2i[c] for c in meta[cls_col].astype(str).values])
    K = len(classes)

    img = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    txt = l2(np.load(os.path.join(args.feat, "txt.npy")).astype(np.float32)[:n])

    tr, va, te = split == "train", split == "val", split == "test"
    print("[kd] train %d  val %d  test %d  classes %d" % (tr.sum(), va.sum(), te.sum(), K))

    # ---- teacher: logistic regression on de-leaked text
    teacher = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    teacher.fit(txt[tr], y[tr])
    t_acc, t_bal, t_f1 = metrics(teacher.predict(txt[te]), y[te])
    print("[kd] teacher (text, de-leaked)       test acc %.4f  bal %.4f  macro-F1 %.4f" % (t_acc, t_bal, t_f1))
    soft = torch.tensor(teacher.predict_proba(txt[tr]), dtype=torch.float32)   # (n_tr, K)

    # ---- baseline student: logistic regression on image features only
    base = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    base.fit(img[tr], y[tr])
    b = metrics(base.predict(img[te]), y[te])
    print("[kd] student, CE only (baseline)     test acc %.4f  bal %.4f  macro-F1 %.4f" % b)

    Xtr = torch.tensor(img[tr]); ytr = torch.tensor(y[tr], dtype=torch.long)
    Xva = torch.tensor(img[va]); yva = y[va]
    Xte = torch.tensor(img[te]); yte = y[te]

    def train_student(hidden, alpha, T, epochs, seed):
        torch.manual_seed(seed)
        if hidden:
            head = nn.Sequential(nn.Linear(512, hidden), nn.ReLU(), nn.Dropout(0.1), nn.Linear(hidden, K))
        else:
            head = nn.Linear(512, K)
        opt = torch.optim.Adam(head.parameters(), lr=1e-3, weight_decay=1e-4)
        best = (-1, None)
        bs = 1024
        for ep in range(epochs):
            perm = torch.randperm(Xtr.shape[0])
            for i in range(0, Xtr.shape[0], bs):
                j = perm[i:i + bs]
                logits = head(Xtr[j])
                loss = F.cross_entropy(logits, ytr[j])
                if alpha > 0 and soft is not None:
                    Ts = soft[j]
                    logp = F.log_softmax(logits / T, dim=1)
                    kl = F.kl_div(logp, Ts, reduction="batchmean") * (T * T)
                    loss = loss + alpha * kl
                opt.zero_grad(); loss.backward(); opt.step()
            head.eval()
            with torch.no_grad():
                pv = head(Xva).argmax(1).numpy()
            f1 = f1_score(yva, pv, average="macro", zero_division=0)
            head.train()
            if f1 > best[0]:
                best = (f1, {k: v.clone() for k, v in head.state_dict().items()})
        best[1] and head.load_state_dict(best[1])
        head.eval()
        with torch.no_grad():
            pt = head(Xte).argmax(1).numpy()
        return metrics(pt, yte), best[0], head

    print()
    results = {}
    for hidden in (0, 256):
        for alpha in (0.0, 0.5, 1.0):
            (acc, bal, f1), vf1, _ = train_student(hidden, alpha, T=2.0, epochs=args.epochs, seed=args.seed)
            tag = "hidden=%s alpha=%.1f" % (hidden or "lin", alpha)
            print("[kd] %-22s valF1 %.4f -> test acc %.4f  bal %.4f  macro-F1 %.4f" % (tag, vf1, acc, bal, f1))
            results[tag] = {"acc": acc, "balanced": bal, "macro_f1": f1, "val_f1": round(float(vf1), 4)}

    best_tag = max(results, key=lambda k: results[k]["val_f1"])
    print("\n[kd] best by validation:", best_tag, results[best_tag])
    print("[kd] baseline CE-only     : acc %.4f  bal %.4f  macro-F1 %.4f" % b)
    json.dump({"teacher": {"acc": t_acc, "balanced": t_bal, "macro_f1": t_f1},
               "baseline_ce": {"acc": b[0], "balanced": b[1], "macro_f1": b[2]},
               "variants": results, "best_by_val": best_tag},
              open(os.path.join(args.feat, "distill_results.json"), "w"), indent=2)
    print("[kd] wrote distill_results.json")


if __name__ == "__main__":
    main()
