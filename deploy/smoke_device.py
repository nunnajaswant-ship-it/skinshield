#!/usr/bin/env python3
"""SkinShield - run the three TensorRT engines on the device and compare
against the PC reference.

This is the acceptance test for the whole port: if the numbers here match the
bundle generated on the PC, the model genuinely runs on the Jetson Nano.

    python3 smoke_device.py --bundle ~/skinshield_bundle --engines ~/skinshield_engines

Reads from --bundle:  input_image.npy, input_tokens.npy, expected.npz, manifest.json
Reads from --engines: image_branch.fp16.engine, text_branch.fp16.engine, head.fp16.engine

Prints per stage: cosine and max abs delta vs PyTorch, plus the device top-3.
Exit code 0 only if every stage passes cosine >= 0.999.
"""
import argparse
import json
import os
import sys

import numpy as np

try:
    import tensorrt as trt
except ImportError:
    sys.exit("tensorrt python bindings missing. On JetPack: sudo apt install -y python3-libnvinfer")

try:
    import pycuda.autoinit  # noqa: F401
    import pycuda.driver as cuda
except ImportError:
    sys.exit("pycuda missing. Install with: sudo apt install -y python3-pycuda\n"
             "or: pip3 install pycuda  (needs nvcc from the CUDA toolkit)")

TRT_LOGGER = trt.Logger(trt.Logger.WARNING)
NP_TYPE = {trt.float32: np.float32, trt.float16: np.float16,
           trt.int32: np.int32, trt.int8: np.int8}
if hasattr(trt, "bool"):
    NP_TYPE[trt.bool] = np.bool_


class Engine:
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


def cosine(a, b):
    a = np.asarray(a, np.float64).ravel()
    b = np.asarray(b, np.float64).ravel()
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", default=os.path.expanduser("~/skinshield_bundle"))
    ap.add_argument("--engines", default=os.path.expanduser("~/skinshield_engines"))
    ap.add_argument("--precision", default="fp16", help="engine suffix: fp16 or fp32")
    ap.add_argument("--min-cosine", type=float, default=0.999)
    args = ap.parse_args()

    print("TensorRT", trt.__version__)
    print("bundle  ", args.bundle)
    print("engines ", args.engines, "(%s)" % args.precision)
    print()

    with open(os.path.join(args.bundle, "manifest.json")) as f:
        manifest = json.load(f)
    image = np.load(os.path.join(args.bundle, "input_image.npy"))
    tokens = np.load(os.path.join(args.bundle, "input_tokens.npy"))
    ref = np.load(os.path.join(args.bundle, "expected.npz"))

    print("input image ", image.shape, image.dtype)
    print("input tokens", tokens.shape, tokens.dtype)
    print("caption     ", manifest.get("caption", ""))
    print()

    img_eng = Engine(os.path.join(args.engines, "image_branch.%s.engine" % args.precision))
    txt_eng = Engine(os.path.join(args.engines, "text_branch.%s.engine" % args.precision))
    head_eng = Engine(os.path.join(args.engines, "head.%s.engine" % args.precision))

    results = []
    img_out = img_eng(image=image)["img_feat"]
    results.append(("image_branch", ref["img_feat"], img_out))

    txt_out = txt_eng(tokens=tokens)["txt_feat"]
    results.append(("text_branch", ref["txt_feat"], txt_out))

    fused = np.concatenate([img_out, txt_out, img_out * txt_out,
                            np.abs(img_out - txt_out)], axis=1).astype(np.float32)
    logits = head_eng(fused=fused)["logits"]
    results.append(("head (logits)", ref["logits"], logits))
    results.append(("fused vector", ref["fused"], fused))

    ok = True
    for name, expected, got in results:
        exp = np.asarray(expected)
        cos = cosine(exp, got)
        dmax = float(np.abs(exp - got).max())
        passed = cos >= args.min_cosine
        ok = ok and passed
        print("  %-14s shape %-14s cosine %.6f  max|d| %.3e  %s"
              % (name, str(got.shape), cos, dmax, "PASS" if passed else "FAIL"))

    names = manifest["classes"]
    probs = np.exp(logits[0] - logits[0].max())
    probs = probs / probs.sum()
    order = probs.argsort()[::-1][:3]
    print()
    print("device top-3:")
    for i in order:
        print("  %-34s %.4f" % (names[i], probs[i]))
    if manifest.get("pc_top3"):
        print("PC top-3:     " + ", ".join("%s %.4f" % (d["class"], d["p"])
                                           for d in manifest["pc_top3"]))
        agree = names[order[0]] == manifest["pc_top3"][0]["class"]
        print("top-1 agreement: %s" % ("YES" if agree else "NO"))

    print()
    print("VERDICT:", "PASS - TensorRT matches PyTorch on the device" if ok
          else "FAIL - see the cosine values above")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
