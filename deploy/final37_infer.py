#!/usr/bin/env python3
"""Run the final audited 37-class SkinShield image model on Jetson Nano.

Inputs:
  - image_branch.fp16.engine : TensorRT engine exported from image_branch.onnx (opset 13)
  - head37.npz               : final 37-class LR head + offsets + SK text boost constants
  - preprocess.json          : open_clip resize/crop/normalize constants
  - a skin image (jpg/png)

Example on Jetson:
  python3 final37_infer.py --image test.jpg \
      --engine ~/skinshield_engines/image_branch.fp16.engine \
      --head ~/deploy_final37/head37.npz \
      --preprocess ~/deploy_final37/preprocess.json

Optional parity check against the PC sample bundle:
  python3 final37_infer.py --check-bundle ~/deploy_final37
"""
import argparse
import json
import os
import sys

import numpy as np
from PIL import Image

try:
    import tensorrt as trt
except ImportError:
    sys.exit("tensorrt missing. On JetPack: sudo apt install -y python3-libnvinfer")

try:
    import pycuda.autoinit  # noqa: F401
    import pycuda.driver as cuda
except ImportError:
    sys.exit("pycuda missing. Install: sudo apt install -y python3-pycuda")

TRT_LOGGER = trt.Logger(trt.Logger.WARNING)
NP_TYPE = {trt.float32: np.float32, trt.float16: np.float16,
           trt.int32: np.int32, trt.int8: np.int8}
if hasattr(trt, "bool"):
    NP_TYPE[trt.bool] = np.bool_


class Engine:
    """Small TensorRT 8.2 batch-1 runner (same style as deploy/smoke_device.py)."""
    def __init__(self, path):
        with open(path, "rb") as f:
            runtime = trt.Runtime(TRT_LOGGER)
            self.engine = runtime.deserialize_cuda_engine(f.read())
        if self.engine is None:
            raise RuntimeError("cannot deserialize " + path)
        self.ctx = self.engine.create_execution_context()
        self.stream = cuda.Stream()
        self.io = []
        for i in range(self.engine.num_bindings):
            name = self.engine.get_binding_name(i)
            shape = tuple(self.engine.get_binding_shape(i))
            dtype = NP_TYPE[self.engine.get_binding_dtype(i)]
            host = np.zeros(shape, dtype=dtype)
            dev = cuda.mem_alloc(host.nbytes)
            self.io.append({"i": i, "name": name, "shape": shape, "dtype": dtype,
                            "host": host, "dev": dev,
                            "input": self.engine.binding_is_input(i)})

    def __call__(self, **feeds):
        bindings = [0] * self.engine.num_bindings
        out = {}
        for b in self.io:
            if b["input"]:
                arr = np.ascontiguousarray(np.asarray(feeds[b["name"]], dtype=b["dtype"]))
                if arr.shape != b["shape"]:
                    raise ValueError("%s: got %s expected %s"
                                     % (b["name"], arr.shape, b["shape"]))
                cuda.memcpy_htod_async(b["dev"], arr, self.stream)
            bindings[b["i"]] = int(b["dev"])
        self.ctx.execute_async_v2(bindings=bindings, stream_handle=self.stream.handle)
        for b in self.io:
            if not b["input"]:
                cuda.memcpy_dtoh_async(b["host"], b["dev"], self.stream)
                out[b["name"]] = b["host"].copy()
        self.stream.synchronize()
        return out


def load_preprocess(path):
    with open(path) as f:
        return json.load(f)


def preprocess(src, pre, img_size=None):
    # src may be a path or an already-opened PIL image
    im = src.convert("RGB") if hasattr(src, "convert") else Image.open(src).convert("RGB")
    size = int(img_size or pre.get("image_size", 224))
    w, h = im.size
    # torchvision Resize(int) keeps aspect; shortest edge becomes size.
    if w <= h:
        new_w = size
        new_h = int(size * h / w)
    else:
        new_h = size
        new_w = int(size * w / h)
    im = im.resize((new_w, new_h), Image.BICUBIC)
    top = int(round((new_h - size) / 2.0))
    left = int(round((new_w - size) / 2.0))
    im = im.crop((left, top, left + size, top + size))
    arr = np.asarray(im, dtype=np.float32) / 255.0
    mean = np.asarray(pre.get("mean", [0.48145466, 0.4578275, 0.40821073]), dtype=np.float32)
    std = np.asarray(pre.get("std", [0.26862954, 0.26130258, 0.27577711]), dtype=np.float32)
    arr = (arr - mean) / std
    arr = arr.transpose(2, 0, 1)[None, :, :, :]
    return np.ascontiguousarray(arr.astype(np.float32))


def load_head(path):
    d = np.load(path, allow_pickle=False)
    return {
        "W": d["W"].astype(np.float32),
        "b": d["b"].astype(np.float32),
        "offsets": d["offsets"].astype(np.float32),
        "classes": [str(x) for x in d["classes"]],
        "T37": d["T37"].astype(np.float32),
        "sk_idx": int(d["sk_idx"]),
        "sk_mean": float(d["sk_mean"]),
        "sk_sd": float(d["sk_sd"]),
        "sk_lambda": float(d["sk_lambda"]),
    }


def scores_from_feat(feat, head):
    """feat = raw encode_image output [512]; returns class scores (pre-softmax)."""
    v = np.asarray(feat, dtype=np.float32).reshape(-1)
    v = v / (np.linalg.norm(v) + 1e-8)
    s = head["W"].dot(v) + head["b"] + head["offsets"]
    tx = head["T37"].dot(v)
    sk = head["sk_idx"]
    margin = tx[sk] - np.delete(tx, sk).max()
    s[sk] += head["sk_lambda"] * (margin - head["sk_mean"]) / head["sk_sd"]
    return s


def softmax(s):
    s = np.asarray(s, dtype=np.float64)
    s = s - s.max()
    p = np.exp(s)
    return p / p.sum()


def cosine(a, b):
    a = np.asarray(a, np.float64).ravel()
    b = np.asarray(b, np.float64).ravel()
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def main():
    ap = argparse.ArgumentParser()
    home = os.path.expanduser("~")
    ap.add_argument("--image", default="", help="skin image path")
    ap.add_argument("--engine", default=os.path.join(home, "skinshield_engines", "image_branch.fp16.engine"))
    ap.add_argument("--head", default=os.path.join(home, "deploy_final37", "head37.npz"))
    ap.add_argument("--preprocess", default=os.path.join(home, "deploy_final37", "preprocess.json"))
    ap.add_argument("--topk", type=int, default=5)
    ap.add_argument("--json", default="", help="optional JSON output path")
    ap.add_argument("--check-bundle", default="",
                    help="dir with sample_input.npy + sample_img_feat.npy; compare engine output to PC")
    ap.add_argument("--min-cosine", type=float, default=0.999)
    args = ap.parse_args()

    if not os.path.exists(args.engine):
        sys.exit("missing engine: " + args.engine)
    if not os.path.exists(args.head):
        sys.exit("missing head: " + args.head)

    eng = Engine(args.engine)
    head = load_head(args.head)
    pre = load_preprocess(args.preprocess)

    # optional parity check against PC-generated sample
    if args.check_bundle:
        xpath = os.path.join(args.check_bundle, "sample_input.npy")
        fpath = os.path.join(args.check_bundle, "sample_img_feat.npy")
        if os.path.exists(xpath) and os.path.exists(fpath):
            x = np.load(xpath).astype(np.float32)
            if x.ndim == 3:
                x = x[None, :, :, :]
            got = np.asarray(eng(image=x)["img_feat"], dtype=np.float32)[0]
            ref = np.load(fpath).astype(np.float32)
            c = cosine(ref, got)
            print("PC-vs-engine image feature cosine %.6f  (min %.3f) -> %s"
                  % (c, args.min_cosine, "PASS" if c >= args.min_cosine else "FAIL"))
            if c < args.min_cosine:
                return 2

    if not args.image:
        if args.check_bundle:
            return 0
        sys.exit("no --image given (use --check-bundle for parity only)")

    x = preprocess(args.image, pre)
    out = eng(image=x)["img_feat"]
    feat = np.asarray(out, dtype=np.float32)[0]
    s = scores_from_feat(feat, head)
    p = softmax(s)
    order = np.argsort(-s)[:max(1, args.topk)]
    rows = []
    print("image:", args.image)
    print("top-%d:" % max(1, args.topk))
    for rank, i in enumerate(order, 1):
        rows.append({"rank": rank, "class": head["classes"][i], "p": float(p[i])})
        print("  %d. %-34s %.4f" % (rank, head["classes"][i], p[i]))
    if args.json:
        with open(args.json, "w") as f:
            json.dump({"image": args.image, "topk": rows}, f, indent=2)
    return 0


if __name__ == "__main__":
    sys.exit(main())
