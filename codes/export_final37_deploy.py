"""Export the final audited 37-class image model for Jetson Nano deployment.

This is the CURRENT final model, not the older 12-class smoke deployment:
  - frozen DermLIP ViT-B-16 `cls12_proj` image features (512-d, L2-normalized)
  - balanced logistic C=3 trained on Derm1M sealed train + DermaCon train x5
    + DERM12345 7-class train x1
  - offsets: dermatofibroma -2.0, melanoma +1.0
  - SK text-margin boost lambda 0.5 (DermLIP text prototypes, MILK z stats)

Writes into --out:
  image_branch.onnx   opset 13, input `image` [1,3,224,224], output `img_feat` [1,512]
  head37.npz          W,b,classes,offsets,T37,sk_idx,sk_mean,sk_sd,sk_lambda
  preprocess.json     size, mean, std and captured transform operation list
  class_names.json    ordered 37 class list
  sample_input.npy / sample_img_feat.npy / sample_image.txt  (for device parity)

Run this ON THE COLLEGE PC (where E:\\SkinShield caches live):

    python codes/export_final37_deploy.py --out E:\\SkinShield\\deploy_final37

Then copy deploy_final37/ to the Jetson and run deploy/final37_infer.py.
"""
import argparse
import json
import os
import shutil
import sys

import numpy as np
import pandas as pd
import torch
from sklearn.linear_model import LogisticRegression

TEMPLATES = ["{}", "a photo of {}", "a clinical photo of {}",
             "a close-up photo of {}", "a dermatology photo of {}",
             "a skin image of {}"]


def l2(x):
    return x / (np.linalg.norm(x, axis=1, keepdims=True) + 1e-8)


def export_image_onnx(model, out_path, opset=13, img_size=224):
    """Export ONLY the DermLIP image encoder; folds TRT-8.2-unsafe ops."""
    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    from export_onnx import ImageEncoder, patch_sdpa_for_opset13
    from onnx_fold import fold_mod, cast_int_argmax

    patch_sdpa_for_opset13()
    enc = ImageEncoder(model.float().eval().cpu()).eval()
    dummy = torch.randn(1, 3, img_size, img_size)
    torch.onnx.export(
        enc, (dummy,), out_path,
        input_names=["image"], output_names=["img_feat"],
        opset_version=opset, dynamo=False,
    )
    import onnx
    m = onnx.load(out_path)
    n = fold_mod(m, verbose=False)
    c = cast_int_argmax(m, verbose=False)
    if n or c:
        onnx.save(m, out_path)
        print("[export] folded %d Mod, cast %d int ArgMax" % (n, c))
    else:
        print("[export] graph already TRT-8.2 clean")


def describe_preprocess(transform, img_size):
    """Capture the exact resize/crop/normalize constants for PIL runtime."""
    info = {"image_size": int(img_size), "resize_mode": "shortest", "crop": "center",
            "interpolation": "bicubic", "mean": None, "std": None, "ops": []}
    try:
        ops = list(transform.transforms)
    except Exception:
        ops = []
    for t in ops:
        nm = type(t).__name__
        d = {"type": nm}
        if hasattr(t, "size"):
            s = t.size
            d["size"] = list(s) if isinstance(s, (tuple, list)) else int(s)
            if isinstance(s, int):
                info["image_size"] = int(s)
        if hasattr(t, "mean"):
            d["mean"] = [float(x) for x in t.mean]
            info["mean"] = d["mean"]
        if hasattr(t, "std"):
            d["std"] = [float(x) for x in t.std]
            info["std"] = d["std"]
        if hasattr(t, "interpolation"):
            d["interpolation"] = str(t.interpolation)
        info["ops"].append(d)
    if info["mean"] is None:
        info["mean"] = [0.48145466, 0.4578275, 0.40821073]
    if info["std"] is None:
        info["std"] = [0.26862954, 0.26130258, 0.27577711]
    return info


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--feat", default=r"E:\SkinShield\e1")
    ap.add_argument("--split", default=r"E:\SkinShield\e0\split_sealed.csv")
    ap.add_argument("--manifest", default=r"E:\SkinShield\manifest.csv")
    ap.add_argument("--out", default=r"E:\SkinShield\deploy_final37")
    ap.add_argument("--milk", default=r"E:\SkinShield\e6")
    ap.add_argument("--derm", default=r"E:\SkinShield\derm12345")
    ap.add_argument("--dermacon", default=r"E:\SkinShield\dermacon")
    ap.add_argument("--min-n", type=int, default=15)
    ap.add_argument("--opset", type=int, default=13)
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--existing-onnx", default="",
                    help="optional already-exported image_branch.onnx to copy instead of re-exporting")
    ap.add_argument("--no-onnx", action="store_true",
                    help="skip image ONNX export (head + preprocess only)")
    ap.add_argument("--sample-image", default="")
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)

    sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
    import labels_v3 as LV3
    from train_dermlip import load_model
    import open_clip

    # ---------------- final 37-class training rows ----------------
    idx = pd.read_csv(os.path.join(args.feat, "index.csv"))
    n = len(idx)
    X = l2(np.load(os.path.join(args.feat, "cls12_proj.npy")).astype(np.float32)[:n])
    spl = pd.read_csv(args.split)
    smap = dict(zip(spl["filename"].astype(str), spl["split"].astype(str)))
    split = idx["filename"].astype(str).map(smap).values
    man = pd.read_csv(args.manifest, low_memory=False)
    meta = idx[["filename"]].merge(man[["filename", "condition"]].drop_duplicates("filename"),
                                   on="filename", how="left")
    lab = [LV3.map_label(c) for c in meta["condition"].astype(str)]
    keep = np.array([x is not None for x in lab])
    y3 = np.array([x if x is not None else "" for x in lab], dtype=object)
    tr = (split == "train") & keep
    te = (split == "test") & keep
    classes = sorted(set(y3[tr]))
    c2i = {c: i for i, c in enumerate(classes)}
    ytr = np.array([c2i[c] for c in y3[tr]])
    yte = np.array([c2i[c] for c in y3[te]])
    df_i, mel_i, sk_i = c2i["dermatofibroma"], c2i["melanoma"], c2i["seborrheic keratosis"]
    assert len(classes) == 37, len(classes)

    # ---------------- DermaCon official train x5 ----------------
    od = pd.read_csv(os.path.join(args.dermacon, "dermacon_order.csv"))
    Fd = l2(np.load(os.path.join(args.dermacon, "dermacon_cls12.npy")).astype(np.float32))
    mp = pd.read_csv(os.path.join(args.dermacon, "dermacon_v2.csv"), low_memory=False)
    d = od.merge(mp[["Image_name", "split"]].drop_duplicates("Image_name"),
                 on="Image_name", how="left")
    d["v3"] = d["v2"].astype(str).map(lambda c: LV3.V3_MERGE.get(c, c))
    dm = d["v3"].isin(classes).values
    d = d[dm].reset_index(drop=True)
    Fd = Fd[dm]
    dc_tr = d["split"].astype(str).eq("train").values
    Xd = Fd[dc_tr]
    yd = np.array([c2i[c] for c in d.loc[dc_tr, "v3"]])

    # ---------------- DERM12345 7-class official train x1 ----------------
    do = pd.read_csv(os.path.join(args.derm, "derm12345_order.csv"))
    Fde = l2(np.load(os.path.join(args.derm, "derm12345_cls12.npy")).astype(np.float32))
    mde = (do["split"].astype(str) == "train").values & do["v2"].isin(classes).values
    Xde = Fde[mde]
    yde = np.array([c2i[c] for c in do.loc[mde, "v2"]])

    Xc = np.vstack([X[tr], Xd, Xde])
    yc = np.concatenate([ytr, yd, yde])
    sw = np.concatenate([np.ones(int(tr.sum())), np.full(len(yd), 5.0), np.ones(len(yde))])
    print("[export] fitting final 37-class LR on %d rows ..." % len(yc), flush=True)
    clf = LogisticRegression(max_iter=3000, C=3.0, class_weight="balanced")
    clf.fit(Xc, yc, sample_weight=sw)
    W = clf.coef_.astype(np.float32)
    b = clf.intercept_.astype(np.float32)
    assert W.shape == (37, 512), W.shape

    # ---------------- DermLIP text prototypes + MILK SK margin stats ----------------
    model, transform, tokenizer, device = load_model("redlessone/DermLIP_ViT-B-16")
    model.eval()
    T37 = []
    with torch.no_grad():
        for c in classes:
            toks = tokenizer([t.format(c) for t in TEMPLATES]).to(device)
            e = model.encode_text(toks).float()
            e = e / e.norm(dim=-1, keepdim=True)
            e = e.mean(0)
            e = e / e.norm()
            T37.append(e.cpu().numpy())
    T37 = np.stack(T37).astype(np.float32)

    mo = pd.read_csv(os.path.join(args.milk, "milk_order.csv"))
    Fm = l2(np.load(os.path.join(args.milk, "milk_cls12.npy")).astype(np.float32))
    tx = Fm @ T37.T
    margin = tx[:, sk_i] - np.delete(tx, sk_i, axis=1).max(1)
    sk_mean, sk_sd = float(margin.mean()), float(margin.std() + 1e-8)
    off = np.zeros(37, dtype=np.float32)
    off[df_i] = -2.0
    off[mel_i] = 1.0
    print("[export] SK text margin on MILK: mean %.6f sd %.6f" % (sk_mean, sk_sd))

    # ---------------- save compact deployment head ----------------
    np.savez_compressed(
        os.path.join(args.out, "head37.npz"),
        W=W, b=b, offsets=off, classes=np.array(classes),
        T37=T37, sk_idx=np.array(sk_i, dtype=np.int32),
        sk_mean=np.array(sk_mean, dtype=np.float32),
        sk_sd=np.array(sk_sd, dtype=np.float32),
        sk_lambda=np.array(0.5, dtype=np.float32),
    )
    with open(os.path.join(args.out, "class_names.json"), "w") as f:
        json.dump(classes, f, indent=2)
    pre = describe_preprocess(transform, args.img_size)
    with open(os.path.join(args.out, "preprocess.json"), "w") as f:
        json.dump(pre, f, indent=2)
    print("[export] wrote head37.npz, class_names.json, preprocess.json")

    # ---------------- optional sanity: in-domain top-1 ----------------
    S_te = np.log(np.clip(clf.predict_proba(X[te]), 1e-12, 1.0)).astype(np.float32) + off
    txte = X[te] @ T37.T
    mgte = txte[:, sk_i] - np.delete(txte, sk_i, axis=1).max(1)
    S_te[:, sk_i] += 0.5 * (mgte - sk_mean) / sk_sd
    acc = float((S_te.argmax(1) == yte).mean())
    print("[export] in-domain sanity top-1 %.4f (reference E29 full 0.4188)" % acc)

    # ---------------- ONNX image branch ----------------
    onnx_path = os.path.join(args.out, "image_branch.onnx")
    if args.existing_onnx:
        if os.path.abspath(args.existing_onnx) != os.path.abspath(onnx_path):
            shutil.copyfile(args.existing_onnx, onnx_path)
            print("[export] copied", args.existing_onnx, "->", onnx_path)
        else:
            print("[export] existing ONNX is already at", onnx_path)
    elif not args.no_onnx:
        export_image_onnx(model, onnx_path, opset=args.opset, img_size=args.img_size)
        print("[export] wrote", onnx_path)
    else:
        print("[export] skipped image_branch.onnx")

    # ---------------- one-image parity bundle ----------------
    sample_path = args.sample_image
    if not sample_path and "path" in idx.columns:
        try:
            test_pos = np.where(te)[0]
            for pos in test_pos[:50]:
                cand = str(idx.iloc[int(pos)].get("path", ""))
                if cand and os.path.exists(cand):
                    sample_path = cand
                    break
        except Exception:
            pass
    if sample_path and os.path.exists(sample_path):
        from PIL import Image
        img = transform(Image.open(sample_path).convert("RGB")).unsqueeze(0).to(device)
        with torch.no_grad():
            feat = model.encode_image(img).float().cpu().numpy()
        np.save(os.path.join(args.out, "sample_input.npy"), img.float().cpu().numpy().astype(np.float32))
        np.save(os.path.join(args.out, "sample_img_feat.npy"), feat.astype(np.float32))
        with open(os.path.join(args.out, "sample_image.txt"), "w") as f:
            f.write(sample_path + "\n")
        print("[export] sample parity tensors from", sample_path)
    else:
        print("[export] no sample image found; skip sample parity tensors")


if __name__ == "__main__":
    main()
