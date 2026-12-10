"""SkinShield - validate the exported ONNX graphs before they go to the Jetson.

Checks, in order:
  1. ONNX structural validity (onnx.checker)
  2. operator histogram - anything unusual shows up here
  3. parameter / file size per graph
  4. MAC count per graph (analytic, from inferred shapes)
  5. numeric agreement with PyTorch (cosine + max abs delta) when --model is given

Usage:
    python validate_onnx.py --dir export_nano --model redlessone/DermLIP_ViT-B-16 \
        --head data/test_out/probe_head.pt

Exit code is non-zero if any graph fails validity or the cosine check.
"""
import argparse
import json
import os
import sys
from collections import Counter

import numpy as np
import onnx
import onnxruntime as ort

# TensorRT 8.2 operator support, transcribed from onnx-tensorrt 8.2-GA
# (docs/operators.md). JetPack 4.6.x ships TRT 8.2, so anything in the
# UNSUPPORTED set fails to parse on the Jetson Nano, not at runtime.
TRT82_UNSUPPORTED = {
    "BitShift", "Compress", "ConcatFromSequence", "ConvInteger", "Det",
    "DynamicQuantizeLinear", "Hardmax", "IsInf", "MatMulInteger", "MaxRoiPool",
    "MaxUnpool", "MeanVarianceNormalization", "Mod", "Multinomial",
    "NegativeLogLikelihoodLoss", "NonZero", "OneHot", "QLinearConv",
    "QLinearMatMul", "Reciprocal", "RoiAlign", "SequenceAt",
    "SequenceConstruct", "SequenceEmpty", "SequenceErase", "SequenceInsert",
    "SequenceLength", "Shrink", "SoftmaxCrossEntropyLoss", "SplitToSequence",
    "StringNormalizer", "TfIdfVectorizer", "Unique", "Xor",
}


def op_histogram(model):
    return Counter(n.op_type for n in model.graph.node)


def macs(model):
    """Analytic multiply-accumulate count using inferred static shapes."""
    inferred = onnx.shape_inference.infer_shapes(model)
    shapes = {}
    for vi in list(inferred.graph.input) + list(inferred.graph.value_info) + list(inferred.graph.output):
        dims = [d.dim_value for d in vi.type.tensor_type.shape.dim]
        if all(isinstance(d, int) and d > 0 for d in dims):
            shapes[vi.name] = dims
    init = {i.name: list(i.dims) for i in model.graph.initializer}

    total = 0
    for n in model.graph.node:
        try:
            if n.op_type == "Conv":
                out = shapes[n.output[0]]
                w = init.get(n.input[1]) or shapes.get(n.input[1])
                if not w:
                    continue
                group = 1
                for a in n.attribute:
                    if a.name == "group":
                        group = a.i
                out_elems = int(np.prod(out))
                total += out_elems * (w[1] * w[2] * w[3])
            elif n.op_type == "Gemm":
                a = shapes.get(n.input[0])
                b = init.get(n.input[1]) or shapes.get(n.input[1])
                if a and b:
                    total += a[0] * b[-1] * a[-1]
            elif n.op_type == "MatMul":
                a = shapes.get(n.input[0])
                b = init.get(n.input[1]) or shapes.get(n.input[1])
                if a and b:
                    total += int(np.prod(a)) * b[-1]
        except Exception:
            continue
    return total


def ort_run(path, feeds):
    sess = ort.InferenceSession(path, providers=["CPUExecutionProvider"])
    return sess.run(None, feeds)


def torch_features(model_id, img_size, token_ids, image):
    import torch
    import open_clip

    model, _, _ = open_clip.create_model_and_transforms("hf-hub:" + model_id)
    model = model.eval()
    with torch.no_grad():
        img = model.encode_image(image)
        txt = model.encode_text(token_ids)
    return img.cpu().numpy(), txt.cpu().numpy()


def cosine(a, b):
    a = np.asarray(a, np.float64).ravel()
    b = np.asarray(b, np.float64).ravel()
    return float(np.dot(a, b) / (np.linalg.norm(a) * np.linalg.norm(b) + 1e-12))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--dir", default="export_nano")
    ap.add_argument("--model", default="", help="open_clip id; enables the PyTorch comparison")
    ap.add_argument("--head", default="", help="probe_head.pt; enables the head comparison")
    ap.add_argument("--img-size", type=int, default=224)
    args = ap.parse_args()

    ok = True
    report = {}
    for name in ("image_branch", "text_branch", "head"):
        path = os.path.join(args.dir, name + ".onnx")
        if not os.path.exists(path):
            print(f"[{name}] MISSING")
            ok = False
            continue
        model = onnx.load(path)
        onnx.checker.check_model(model)
        hist = op_histogram(model)
        n_macs = macs(model)
        size_mb = os.path.getsize(path) / 1e6
        n_params = sum(int(np.prod(i.dims)) for i in model.graph.initializer)
        print(f"[{name}] valid  size={size_mb:7.1f} MB  params={n_params/1e6:7.2f} M  "
              f"MACs={n_macs/1e6:9.1f} M ({n_macs/1e9:.2f} GMACs)")
        print(f"          opset={model.opset_import[0].version}  "
              f"ops={dict(sorted(hist.items(), key=lambda kv: -kv[1]))}")

        blocked = sorted(set(hist) & TRT82_UNSUPPORTED)
        if blocked:
            print(f"          TRT 8.2 INCOMPATIBLE: {blocked} - the Jetson build will fail")
            ok = False
        else:
            print("          TRT 8.2 operator audit: no unsupported operators")

        report[name] = {"size_mb": round(size_mb, 1), "params_m": round(n_params / 1e6, 2),
                        "gmacs": round(n_macs / 1e9, 2),
                        "opset": model.opset_import[0].version, "ops": dict(hist),
                        "trt82_unsupported": blocked}

    if args.model:
        print("\n-- PyTorch comparison --")
        import torch

        rng = np.random.default_rng(42)
        image = torch.from_numpy(
            rng.standard_normal((1, 3, args.img_size, args.img_size)).astype("float32"))
        tokens = torch.from_numpy(rng.integers(0, 49408, size=(1, 77)))

        img_ref, txt_ref = torch_features(args.model, args.img_size, tokens, image)

        img_out = ort_run(os.path.join(args.dir, "image_branch.onnx"),
                          {"image": image.numpy()})[0]
        txt_out = ort_run(os.path.join(args.dir, "text_branch.onnx"),
                          {"tokens": tokens.numpy().astype(np.int64)})[0]

        for label, ref, got in (("image", img_ref, img_out), ("text", txt_ref, txt_out)):
            cos = cosine(ref, got)
            dmax = float(np.abs(ref - got).max())
            verdict = "PASS" if cos >= 0.99999 else "FAIL"
            print(f"  {label}_branch  cosine={cos:.8f}  max|delta|={dmax:.3e}  {verdict}")
            report[label + "_cosine"] = cos
            if cos < 0.99999:
                ok = False

        if args.head:
            import torch.nn as nn
            sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
            from train_dermlip import MLPHead, fused_features, CLASS_NAMES

            head = MLPHead(2048, n_classes=len(CLASS_NAMES))
            head.load_state_dict(torch.load(args.head, map_location="cpu"))
            head.eval()

            fused = fused_features(torch.from_numpy(img_ref), torch.from_numpy(txt_ref))
            with torch.no_grad():
                ref = head(fused).numpy()
            got = ort_run(os.path.join(args.dir, "head.onnx"), {"fused": fused.numpy()})[0]
            cos = cosine(ref, got)
            verdict = "PASS" if cos >= 0.99999 else "FAIL"
            print(f"  head          cosine={cos:.8f}  max|delta|={float(np.abs(ref-got).max()):.3e}  {verdict}")
            print(f"  fused shape {tuple(fused.shape)} -> logits {tuple(ref.shape)}")
            report["head_cosine"] = cos
            if cos < 0.99999:
                ok = False

    with open(os.path.join(args.dir, "validation.json"), "w") as f:
        json.dump(report, f, indent=2)
    print("\nwritten:", os.path.join(args.dir, "validation.json"))
    print("VERDICT:", "PASS" if ok else "FAIL")
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
