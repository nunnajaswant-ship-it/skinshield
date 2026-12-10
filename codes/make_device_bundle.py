"""Build the replay bundle that proves the model runs on the Jetson Nano.

The board cannot tokenise text or preprocess images without open_clip, so we do
that here, on the PC, and ship the exact tensors plus the PyTorch reference
outputs. The device then only has to load TensorRT engines and compare:

    device output vs PC reference  ->  the port is correct, or it is not

Writes into --out:
    input_image.npy    float32 [1,3,H,W]   normalised image tensor
    input_tokens.npy   int64   [1,77]      token ids of the sample caption
    expected.npz       img_feat, txt_feat, fused, logits  (PyTorch, float32)
    manifest.json      shapes, class names, source image, caption

Usage:
    python make_device_bundle.py \
        --image "../data/curated/images/test/atopic_dermatitis/05atopic0123066.jpg" \
        --caption "itchy red scaly patches on both forearms, worse in winter" \
        --head ../data/test_out/probe_head.pt --out ../device_transfer/bundle
"""
import argparse
import json
import os
import sys

import numpy as np
import torch

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from train_dermlip import CLASS_NAMES, MLPHead, fused_features, load_model


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--image", required=True)
    ap.add_argument("--caption", default="itchy red scaly patches on the forearm, worse in winter")
    ap.add_argument("--model", default="redlessone/DermLIP_ViT-B-16")
    ap.add_argument("--head", required=True)
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--out", default="../device_transfer/bundle")
    args = ap.parse_args()

    os.makedirs(args.out, exist_ok=True)

    from PIL import Image

    model, transform, tokenizer, device = load_model(args.model)

    img = Image.open(args.image).convert("RGB")
    image = transform(img).unsqueeze(0).to(device)
    tokens = tokenizer([args.caption]).to(device)

    head = MLPHead(2048, n_classes=len(CLASS_NAMES))
    head.load_state_dict(torch.load(args.head, map_location="cpu"))
    head = head.float().to(device).eval()

    with torch.no_grad():
        img_feat = model.encode_image(image)
        txt_feat = model.encode_text(tokens)
        fused = fused_features(img_feat, txt_feat)
        logits = head(fused)

    np.save(os.path.join(args.out, "input_image.npy"), image.cpu().numpy().astype(np.float32))
    np.save(os.path.join(args.out, "input_tokens.npy"), tokens.cpu().numpy().astype(np.int64))
    np.savez(
        os.path.join(args.out, "expected.npz"),
        img_feat=img_feat.cpu().numpy().astype(np.float32),
        txt_feat=txt_feat.cpu().numpy().astype(np.float32),
        fused=fused.cpu().numpy().astype(np.float32),
        logits=logits.cpu().numpy().astype(np.float32),
    )

    names = list(CLASS_NAMES.values())
    probs = torch.softmax(logits, dim=-1)[0].cpu().numpy()
    order = probs.argsort()[::-1][:3]

    manifest = {
        "model": args.model,
        "img_size": args.img_size,
        "image_source": os.path.basename(args.image),
        "caption": args.caption,
        "image_shape": list(image.shape),
        "token_shape": list(tokens.shape),
        "fused_dim": int(fused.shape[-1]),
        "classes": names,
        "pc_top3": [{"class": names[i], "p": float(probs[i])} for i in order],
    }
    with open(os.path.join(args.out, "manifest.json"), "w") as f:
        json.dump(manifest, f, indent=2)

    print("bundle written to", os.path.abspath(args.out))
    for k, v in manifest.items():
        if k in ("classes", "pc_top3"):
            continue
        print("  %-14s %s" % (k, v))
    print("  classes        %d" % len(names))
    print("  pc top-3       " + ", ".join("%s %.3f" % (d["class"], d["p"]) for d in manifest["pc_top3"]))
    return 0


if __name__ == "__main__":
    sys.exit(main())
