"""E2 - encoder bake-off on the same subset, same probe, same split.

For each encoder: extract image features on the subset, fit the same balanced
logistic probe (C chosen on a slice of TRAIN only), score on the subset TEST.
Then: concatenate the top-2 encoders' L2-normalised features and score the fusion.

    python e2_bakeoff.py --subset D:\\SkinShield\\e2_subset

Each encoder is independent: if one fails to load (licence gate, missing package,
network), it is skipped and the rest continue. Features are cached to
<subset>\\feat\\<name>.npy so a rerun does not recompute.
"""
import argparse
import json
import os
import sys
import time

import numpy as np
import pandas as pd
import torch
from PIL import Image
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import accuracy_score, balanced_accuracy_score, f1_score
from sklearn.model_selection import train_test_split


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


OPEN_CLIP_MODELS = [
    ("dermlip_vitb16", "hf-hub:redlessone/DermLIP_ViT-B-16", None),
    ("clip_vitb16", "ViT-B-16", "openai"),
    ("biomedclip", "hf-hub:microsoft/BiomedCLIP-PubMedBERT_256-vit_base_patch16_224", None),
]

TIMM_MODELS = [
    ("dinov3_vitb16", "vit_base_patch16_dinov3"),
]


def extract_open_clip(name, model_id, pretrained, paths, device, batch=32):
    import open_clip
    if pretrained is None:
        model, _, preprocess = open_clip.create_model_and_transforms(model_id)
    else:
        model, _, preprocess = open_clip.create_model_and_transforms(model_id, pretrained=pretrained)
    model = model.eval().to(device)
    feats = []
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            imgs = []
            for p in paths[i:i + batch]:
                try:
                    imgs.append(preprocess(Image.open(p).convert("RGB")))
                except Exception:
                    imgs.append(torch.zeros(3, 224, 224))
            x = torch.stack(imgs).to(device)
            f = model.encode_image(x).float().cpu().numpy()
            feats.append(f)
            if (i // batch) % 20 == 0:
                print("    %s %d/%d" % (name, min(i + batch, len(paths)), len(paths)), flush=True)
    return np.concatenate(feats)


def extract_timm(name, model_name, paths, device, batch=32):
    import timm
    from timm.data import resolve_data_config
    from timm.data.transforms_factory import create_transform
    model = timm.create_model(model_name, pretrained=True, num_classes=0).eval().to(device)
    cfg = resolve_data_config({}, model=model)
    transform = create_transform(**cfg)
    feats = []
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            imgs = []
            for p in paths[i:i + batch]:
                try:
                    imgs.append(transform(Image.open(p).convert("RGB")))
                except Exception:
                    imgs.append(torch.zeros(3, 224, 224))
            x = torch.stack(imgs).to(device)
            feats.append(model(x).float().cpu().numpy())
            if (i // batch) % 20 == 0:
                print("    %s %d/%d" % (name, min(i + batch, len(paths)), len(paths)), flush=True)
    return np.concatenate(feats)


def extract_hf_vision(name, model_id, paths, device, batch=32):
    from transformers import AutoImageProcessor, AutoModel
    proc = AutoImageProcessor.from_pretrained(model_id)
    model = AutoModel.from_pretrained(model_id).eval().to(device)
    feats = []
    with torch.no_grad():
        for i in range(0, len(paths), batch):
            imgs = []
            for p in paths[i:i + batch]:
                try:
                    imgs.append(Image.open(p).convert("RGB"))
                except Exception:
                    imgs.append(Image.new("RGB", (224, 224)))
            x = proc(images=imgs, return_tensors="pt").to(device)
            out = model(**x)
            h = getattr(out, "last_hidden_state", None)
            if h is not None:
                f = h[:, 0, :].float().cpu().numpy()          # CLS token
            else:
                f = out.pooler_output.float().cpu().numpy()
            feats.append(f)
            if (i // batch) % 20 == 0:
                print("    %s %d/%d" % (name, min(i + batch, len(paths)), len(paths)), flush=True)
    return np.concatenate(feats)


def fit_probe(Xtr, ytr, Xte, yte, seed=0):
    sub_tr, sub_va = train_test_split(np.arange(len(ytr)), test_size=0.15,
                                      stratify=ytr, random_state=seed)
    best = None
    for C in (0.3, 1.0, 3.0, 10.0):
        clf = LogisticRegression(max_iter=3000, C=C, class_weight="balanced", n_jobs=-1)
        clf.fit(Xtr[sub_tr], ytr[sub_tr])
        f1 = f1_score(ytr[sub_va], clf.predict(Xtr[sub_va]), average="macro", zero_division=0)
        if best is None or f1 > best[0]:
            best = (f1, C, clf)
    _, C, clf = best
    pred = clf.predict(Xte)
    return {"acc": round(float(accuracy_score(yte, pred)), 4),
            "balanced": round(float(balanced_accuracy_score(yte, pred)), 4),
            "macro_f1": round(float(f1_score(yte, pred, average="macro", zero_division=0)), 4),
            "C": C}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--subset", default=r"D:\SkinShield\e2_subset")
    ap.add_argument("--batch", type=int, default=32)
    args = ap.parse_args()

    sub = pd.read_csv(os.path.join(args.subset, "subset.csv"))
    sub["full"] = sub["rel_path"].map(lambda r: os.path.join(args.subset, str(r).replace("/", os.sep)))
    paths = sub["full"].tolist()
    classes = sorted(sub["condition"].astype(str).unique())
    c2i = {c: i for i, c in enumerate(classes)}
    y = sub["condition"].astype(str).map(c2i).values
    tr, te = (sub["split"] == "train").values, (sub["split"] == "test").values
    print("[e2] subset rows %d  train %d  test %d  classes %d" % (len(sub), tr.sum(), te.sum(), len(classes)))

    device = "cuda" if torch.cuda.is_available() else "cpu"
    print("[e2] device", device, torch.cuda.get_device_name(0) if device == "cuda" else "")
    feat_dir = os.path.join(args.subset, "feat")
    os.makedirs(feat_dir, exist_ok=True)

    results = {}
    for name, model_id, pretrained in OPEN_CLIP_MODELS:
        out = os.path.join(feat_dir, name + ".npy")
        try:
            if os.path.exists(out):
                F = np.load(out)
                print("[e2] %-16s cached %s" % (name, F.shape))
            else:
                t0 = time.time()
                torch.cuda.empty_cache()
                b = 8 if name == "biomedclip" else args.batch
                F = extract_open_clip(name, model_id, pretrained, paths, device, b)
                np.save(out, F.astype(np.float16))
                print("[e2] %-16s extracted %s in %.0fs" % (name, F.shape, time.time() - t0))
            X = l2(F.astype(np.float32))
            results[name] = fit_probe(X[tr], y[tr], X[te], y[te])
            print("[e2] %-16s acc %.4f bal %.4f macroF1 %.4f (C=%.1f)" %
                  (name, results[name]["acc"], results[name]["balanced"], results[name]["macro_f1"], results[name]["C"]))
        except Exception as e:
            print("[e2] %-16s FAILED: %s" % (name, str(e)[:200]))
        sys.stdout.flush()

    for name, model_id in TIMM_MODELS:
        out = os.path.join(feat_dir, name + ".npy")
        torch.cuda.empty_cache()
        try:
            if os.path.exists(out):
                F = np.load(out)
            else:
                t0 = time.time()
                F = extract_timm(name, model_id, paths, device, args.batch)
                np.save(out, F.astype(np.float16))
                print("[e2] %-16s extracted %s in %.0fs" % (name, F.shape, time.time() - t0))
            X = l2(F.astype(np.float32))
            results[name] = fit_probe(X[tr], y[tr], X[te], y[te])
            print("[e2] %-16s acc %.4f bal %.4f macroF1 %.4f (C=%.1f)" %
                  (name, results[name]["acc"], results[name]["balanced"], results[name]["macro_f1"], results[name]["C"]))
        except Exception as e:
            print("[e2] %-16s FAILED: %s" % (name, str(e)[:200]))
        sys.stdout.flush()

    # fusion of the best two encoders that produced features
    try:
        have = [k for k in results if os.path.exists(os.path.join(feat_dir, k + ".npy"))]
        ranked = sorted(have, key=lambda k: -results[k]["macro_f1"])
        if len(ranked) >= 2:
            a, b = ranked[0], ranked[1]
            Xa = l2(np.load(os.path.join(feat_dir, a + ".npy")).astype(np.float32))
            Xb = l2(np.load(os.path.join(feat_dir, b + ".npy")).astype(np.float32))
            Xf = l2(np.hstack([Xa, Xb]))
            results["fusion_%s+%s" % (a, b)] = fit_probe(Xf[tr], y[tr], Xf[te], y[te])
            r = results["fusion_%s+%s" % (a, b)]
            print("[e2] fusion %s + %s: acc %.4f bal %.4f macroF1 %.4f" %
                  (a, b, r["acc"], r["balanced"], r["macro_f1"]))
    except Exception as e:
        print("[e2] fusion failed: %s" % e)

    json.dump(results, open(os.path.join(args.subset, "bakeoff_results.json"), "w"), indent=2)
    print("\n[e2] wrote bakeoff_results.json")
    print("\n%-34s %8s %10s %10s" % ("model", "acc", "balanced", "macroF1"))
    for k, v in sorted(results.items(), key=lambda kv: -kv[1]["macro_f1"]):
        print("%-34s %8.4f %10.4f %10.4f" % (k, v["acc"], v["balanced"], v["macro_f1"]))


if __name__ == "__main__":
    main()
