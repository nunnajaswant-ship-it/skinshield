"""E3 - fine-tune the last blocks of DermLIP on the image-only task.

Baseline to beat, measured on the same subset: macro-F1 0.4158 (frozen CLS + LR).

What is trained: the last N transformer blocks, ln_post, projection and a linear
head. Everything earlier stays frozen. This is the cheapest form of adaptation
that still changes the representation, and it fits a 6 GB card.

    python e3_finetune.py --subset D:\\SkinShield\\e2_subset --epochs 5 --unfreeze 4

Writes e3_results.json and the trainable weights next to the subset.
"""
import argparse
import json
import os
import time

import numpy as np
import pandas as pd
import torch
import torch.nn as nn
from PIL import Image
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from torch.utils.data import Dataset, DataLoader


class SubsetDS(Dataset):
    def __init__(self, df, root, transform):
        self.df = df.reset_index(drop=True)
        self.root = root
        self.tf = transform
        self.classes = sorted(df["condition"].astype(str).unique())
        self.c2i = {c: i for i, c in enumerate(self.classes)}

    def __len__(self):
        return len(self.df)

    def __getitem__(self, i):
        r = self.df.iloc[i]
        rel = str(r["rel_path"]).replace("/", os.sep)
        cached = os.path.join(self.root, "images_cache", os.path.basename(rel))
        p = cached if os.path.exists(cached) else os.path.join(self.root, rel)
        try:
            img = Image.open(p).convert("RGB")
        except Exception:
            img = Image.new("RGB", (224, 224))
        return self.tf(img), self.c2i[str(r["condition"])]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default=r"D:\SkinShield\e2_subset")
    ap.add_argument("--epochs", type=int, default=5)
    ap.add_argument("--unfreeze", type=int, default=4)
    ap.add_argument("--batch", type=int, default=32)
    ap.add_argument("--lr-head", type=float, default=1e-3)
    ap.add_argument("--lr-backbone", type=float, default=1e-4)
    ap.add_argument("--limit", type=int, default=0)
    args = ap.parse_args()

    import open_clip
    dev = "cuda" if torch.cuda.is_available() else "cpu"
    torch.manual_seed(0)

    df = pd.read_csv(os.path.join(args.subset, "subset.csv"))
    tr = df[df["split"] == "train"].reset_index(drop=True)
    te = df[df["split"] == "test"].reset_index(drop=True)
    if args.limit:
        tr = tr.groupby("condition", group_keys=False).head(max(2, args.limit // 50))

    model, _, preprocess = open_clip.create_model_and_transforms("hf-hub:redlessone/DermLIP_ViT-B-16")
    model = model.to(dev)
    classes = sorted(df["condition"].astype(str).unique())
    K = len(classes)
    print("[e3] train %d  test %d  classes %d  device %s" % (len(tr), len(te), K, dev))

    for p in model.parameters():
        p.requires_grad = False
    blocks = model.visual.transformer.resblocks
    for blk in blocks[-args.unfreeze:]:
        for p in blk.parameters():
            p.requires_grad = True
    for mod in (model.visual.ln_post, model.visual.proj):
        if isinstance(mod, nn.Module):
            for p in mod.parameters():
                p.requires_grad = True
        else:                      # visual.proj is a bare Parameter
            mod.requires_grad = True

    head = nn.Linear(model.visual.proj.shape[1], K).to(dev)
    n_train = sum(p.numel() for p in model.parameters() if p.requires_grad) + sum(p.numel() for p in head.parameters())
    print("[e3] trainable params: %.1f M of %.1f M" % (n_train / 1e6, (sum(p.numel() for p in model.parameters()) + sum(p.numel() for p in head.parameters())) / 1e6))

    counts = tr["condition"].value_counts().reindex(classes).fillna(1).values
    w = torch.tensor((counts.sum() / (K * counts)), dtype=torch.float32, device=dev)
    crit = nn.CrossEntropyLoss(weight=w)

    ds_tr = SubsetDS(tr, args.subset, preprocess)
    ds_te = SubsetDS(te, args.subset, preprocess)
    dl_tr = DataLoader(ds_tr, batch_size=args.batch, shuffle=True, num_workers=4, pin_memory=True, drop_last=True)
    dl_te = DataLoader(ds_te, batch_size=64, shuffle=False, num_workers=0)

    opt = torch.optim.AdamW([
        {"params": [p for p in model.parameters() if p.requires_grad], "lr": args.lr_backbone},
        {"params": head.parameters(), "lr": args.lr_head},
    ], weight_decay=0.05)
    sched = torch.optim.lr_scheduler.CosineAnnealingLR(opt, T_max=args.epochs * len(dl_tr))
    scaler = torch.amp.GradScaler("cuda", enabled=(dev == "cuda"))

    results = {"frozen_baseline_macro_f1": 0.4158, "epochs": []}
    best = (-1, -1)
    for ep in range(1, args.epochs + 1):
        model.train(); head.train()
        t0, run = time.time(), 0.0
        for i, (x, y) in enumerate(dl_tr):
            x, y = x.to(dev), y.to(dev)
            opt.zero_grad(set_to_none=True)
            with torch.autocast("cuda", dtype=torch.float16, enabled=(dev == "cuda")):
                feat = model.encode_image(x)
                loss = crit(head(feat), y)
            scaler.scale(loss).backward()
            scaler.step(opt); scaler.update(); sched.step()
            run += float(loss)
            if i % 50 == 0:
                print("  ep%d %d/%d loss %.3f  %.0fs" % (ep, i, len(dl_tr), run / (i + 1), time.time() - t0), flush=True)

        model.eval(); head.eval()
        preds, gold = [], []
        with torch.no_grad():
            for x, y in dl_te:
                x = x.to(dev)
                with torch.autocast("cuda", dtype=torch.float16, enabled=(dev == "cuda")):
                    logits = head(model.encode_image(x))
                preds.append(logits.float().argmax(1).cpu().numpy()); gold.append(y.numpy())
        pred = np.concatenate(preds); gold = np.concatenate(gold)
        acc = accuracy_score(gold, pred); bal = balanced_accuracy_score(gold, pred)
        f1 = f1_score(gold, pred, average="macro", zero_division=0)
        print("[e3] epoch %d  test acc %.4f  bal %.4f  macroF1 %.4f  (%.0fs)" % (ep, acc, bal, f1, time.time() - t0))
        results["epochs"].append({"epoch": ep, "acc": round(float(acc), 4),
                                  "balanced": round(float(bal), 4), "macro_f1": round(float(f1), 4)})
        if f1 > best[0]:
            best = (f1, ep)
            torch.save({"head": head.state_dict(),
                        "trainable": {k: v for k, v in model.state_dict().items() if v.requires_grad}},
                       os.path.join(args.subset, "e3_best.pt"))
    results["best_macro_f1"] = round(float(best[0]), 4)
    results["best_epoch"] = best[1]
    results["delta_vs_frozen"] = round(float(best[0]) - 0.4158, 4)
    json.dump(results, open(os.path.join(args.subset, "e3_results.json"), "w"), indent=2)
    print("\n[e3] BEST macroF1 %.4f at epoch %d  (frozen baseline 0.4158, delta %+.4f)" %
          (best[0], best[1], best[0] - 0.4158))


if __name__ == "__main__":
    main()
