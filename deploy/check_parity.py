#!/usr/bin/env python3
"""SkinShield - FP16 vs FP32 parity check on the Jetson Nano.

TensorRT FP16 is not bit-exact. Before any number from this device is quoted,
we check how much the precision change actually moved the outputs.

    python3 check_parity.py --dir ~/skinshield_engines --n 200

Expects, in --dir:
    image_branch.fp16.engine   image_branch.fp32.engine
    text_branch.fp16.engine    text_branch.fp32.engine
    head.fp16.engine           head.fp32.engine      (head is tiny; optional)

Build the fp32 set once with:
    trtexec --onnx=image_branch.onnx --saveEngine=image_branch.fp32.engine --workspace=1024

Reports, per branch:
    max |delta|           largest absolute difference in outputs
    mean |delta|          average absolute difference
    cosine similarity     should be >= 0.999 for a usable engine

Runs on the device with the TensorRT Python bindings that ship with JetPack
(tensorrt + pycuda). No PyTorch, no open_clip.
"""
import argparse
import glob
import os
import sys

import numpy as np

try:
    import tensorrt as trt
except ImportError:
    sys.exit("tensorrt python bindings missing. On JetPack: sudo apt install -y python3-libnvinfer")

import pycuda.autoinit  # noqa: F401  (creates the CUDA context)
import pycuda.driver as cuda

TRT_LOGGER = trt.Logger(trt.Logger.WARNING)


def load_engine(path):
    with open(path, "rb") as f:
        runtime = trt.Runtime(TRT_LOGGER)
        engine = runtime.deserialize_cuda_engine(f.read())
    if engine is None:
        raise RuntimeError("failed to deserialize " + path)
    return engine


NP_TYPE = {
    trt.float32: np.float32,
    trt.float16: np.float16,
    trt.int32: np.int32,
    trt.int8: np.int8,
}
if hasattr(trt, "bool"):
    NP_TYPE[trt.bool] = np.bool_


class Runner:
    """Minimal single-input, single-output TensorRT runner."""

    def __init__(self, engine):
        self.engine = engine
        self.context = engine.create_execution_context()
        self.stream = cuda.Stream()
        self.inputs = []
        self.outputs = []
        for i in range(engine.num_bindings):
            name = engine.get_binding_name(i)
            shape = tuple(engine.get_binding_shape(i))
            dtype = NP_TYPE[engine.get_binding_dtype(i)]
            size = int(np.prod(shape))
            host = np.zeros(shape, dtype=dtype)
            device = cuda.mem_alloc(host.nbytes)
            binding = {"name": name, "shape": shape, "dtype": dtype,
                       "host": host, "device": device, "bytes": host.nbytes}
            if engine.binding_is_input(i):
                self.inputs.append(binding)
            else:
                self.outputs.append(binding)

    def run(self, feed):
        bindings = [0] * self.engine.num_bindings
        for b in self.inputs:
            data = np.ascontiguousarray(feed[b["name"]].astype(b["dtype"]))
            cuda.memcpy_htod_async(b["device"], data, self.stream)
            bindings[self.engine.get_binding_index(b["name"])] = int(b["device"])
        for b in self.outputs:
            bindings[self.engine.get_binding_index(b["name"])] = int(b["device"])
        self.context.execute_async_v2(bindings=bindings, stream_handle=self.stream.handle)
        for b in self.outputs:
            cuda.memcpy_dtoh_async(b["host"], b["device"], self.stream)
        self.stream.synchronize()
        return {b["name"]: b["host"].copy() for b in self.outputs}


def compare(a, b):
    a = np.asarray(a, dtype=np.float64).ravel()
    b = np.asarray(b, dtype=np.float64).ravel()
    delta = np.abs(a - b)
    denom = (np.linalg.norm(a) * np.linalg.norm(b))
    cos = float(np.dot(a, b) / denom) if denom else 1.0
    return delta.max(), delta.mean(), cos


def check_branch(eng_dir, name, feed_factory, n, rng):
    fp16 = os.path.join(eng_dir, name + ".fp16.engine")
    fp32 = os.path.join(eng_dir, name + ".fp32.engine")
    if not (os.path.exists(fp16) and os.path.exists(fp32)):
        print("  SKIP %-13s (need both %s.fp16.engine and .fp32.engine)" % (name, name))
        return None

    r16 = Runner(load_engine(fp16))
    r32 = Runner(load_engine(fp32))
    out16 = r16.outputs[0]["name"]
    out32 = r32.outputs[0]["name"]

    worst_delta = 0.0
    deltas = []
    cosines = []
    disagree = 0

    for _ in range(n):
        feed = feed_factory(rng)
        o16 = r16.run(feed)[out16]
        o32 = r32.run(feed)[out32]
        d_max, d_mean, cos = compare(o16, o32)
        worst_delta = max(worst_delta, d_max)
        deltas.append(d_mean)
        cosines.append(cos)
        if o16.shape == o32.shape and np.argmax(o16) != np.argmax(o32):
            disagree += 1

    print("  %-13s n=%d  max|d|=%.3e  mean|d|=%.3e  cos_min=%.6f  argmax_disagree=%d"
          % (name, n, worst_delta, float(np.mean(deltas)), min(cosines), disagree))
    return {"name": name, "max_delta": worst_delta,
            "min_cosine": min(cosines), "disagree": disagree, "n": n}


def main():
    ap = argparse.ArgumentParser(description="FP16 vs FP32 TensorRT parity on device")
    ap.add_argument("--dir", default=os.path.expanduser("~/skinshield_engines"))
    ap.add_argument("--n", type=int, default=200)
    ap.add_argument("--img-size", type=int, default=224)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    if not os.path.isdir(args.dir):
        sys.exit("no such dir: " + args.dir)

    print("TensorRT:", trt.__version__)
    print("engines: ", sorted(os.path.basename(p) for p in glob.glob(os.path.join(args.dir, "*.engine"))))
    print()

    rng = np.random.default_rng(args.seed)
    results = []

    def img_feed(r):
        return {"image": r.random((1, 3, args.img_size, args.img_size), dtype=np.float32)}

    def txt_feed(r):
        return {"tokens": r.integers(0, 49408, size=(1, 77)).astype(np.int32)}

    def fused_feed(r):
        return {"fused": r.standard_normal((1, 2048), dtype=np.float32)}

    for name, factory in (("image_branch", img_feed),
                          ("text_branch", txt_feed),
                          ("head", fused_feed)):
        res = check_branch(args.dir, name, factory, args.n, rng)
        if res:
            results.append(res)

    if not results:
        sys.exit("\nNo branch could be compared. Build the fp32 engines first "
                 "(drop --fp16 from build_engines.sh).")

    print()
    ok = all(r["min_cosine"] >= 0.999 for r in results)
    print("VERDICT:", "PASS - FP16 is safe to ship" if ok else "INVESTIGATE - cosine below 0.999")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
