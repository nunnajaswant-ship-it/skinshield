"""Fold `Mod` nodes in an exported ONNX graph into constants.

Why this exists: TensorRT 8.2 (JetPack 4.6.x, the last release for the Jetson
Nano) does **not** implement ONNX `Mod` - it is listed as unsupported (N) in the
onnx-tensorrt 8.2-GA operator table. Every open_clip attention block emits one
`Mod` node built from two constants, so an otherwise valid graph fails to parse
on the device.

Because both operands are compile-time constants (the input shapes are static),
the correct fix is to evaluate them once here rather than delete or emulate them
in the model. Numerically this is exact: it is integer arithmetic on constants.

Usage:
    python onnx_fold.py --in export_nano/image_branch.onnx
    python onnx_fold.py --in a.onnx --in b.onnx --out-dir export_nano

Exits non-zero if any `Mod` survives, because that graph will not build on the
device.
"""
import argparse
import os
import sys

import numpy as np
import onnx
from onnx import helper, numpy_helper, TensorProto

ONNX_TO_NP = {
    TensorProto.FLOAT: np.float32,
    TensorProto.FLOAT16: np.float16,
    TensorProto.DOUBLE: np.float64,
    TensorProto.INT64: np.int64,
    TensorProto.INT32: np.int32,
    TensorProto.INT16: np.int16,
    TensorProto.INT8: np.int8,
    TensorProto.UINT8: np.uint8,
    TensorProto.BOOL: np.bool_,
}


def constant_values(graph):
    """Map output name -> numpy array for every Constant node in the graph."""
    vals = {}
    for node in graph.node:
        if node.op_type != "Constant":
            continue
        for attr in node.attribute:
            if attr.name == "value":
                vals[node.output[0]] = numpy_helper.to_array(attr.t)
            elif attr.name == "value_float":
                vals[node.output[0]] = np.array(attr.f, dtype=np.float32)
            elif attr.name == "value_int":
                vals[node.output[0]] = np.array(attr.i, dtype=np.int64)
            elif attr.name == "value_ints":
                vals[node.output[0]] = np.array(list(attr.ints), dtype=np.int64)
    for init in graph.initializer:
        vals[init.name] = numpy_helper.to_array(init)
    return vals


def fold_mod(model, verbose=True):
    """Replace every Mod(node) whose operands are constant with a Constant node.

    Cascades: folding one Mod can make another constant, so the pass repeats
    until the graph stops changing.
    """
    g = model.graph
    total = 0
    for _ in range(10):
        vals = constant_values(g)
        folded = 0
        new_nodes = []
        for node in g.node:
            if node.op_type != "Mod" or len(node.input) != 2:
                new_nodes.append(node)
                continue
            a, b = node.input
            if a not in vals or b not in vals:
                new_nodes.append(node)
                continue
            fmod = 0
            for attr in node.attribute:
                if attr.name == "fmod":
                    fmod = attr.i
            av, bv = vals[a], vals[b]
            with np.errstate(divide="ignore", invalid="ignore"):
                # ONNX default (fmod=0) matches numpy.mod: sign follows divisor.
                res = np.fmod(av, bv) if fmod else np.mod(av, bv)
            res = np.asarray(res, dtype=av.dtype if hasattr(av, "dtype") else np.int64)
            tensor = numpy_helper.from_array(res, name=node.output[0])
            new_nodes.append(helper.make_node("Constant", [], [node.output[0]],
                                              value=tensor, name=node.name + "_folded"))
            folded += 1
            if verbose:
                print("  folded Mod %s  (%s, shape %s)" % (node.output[0][:60], res.dtype, res.shape))
        if not folded:
            break
        g.ClearField("node")
        g.node.extend(new_nodes)
        total += folded
    return total


def count_mod(model):
    return sum(1 for n in model.graph.node if n.op_type == "Mod")


INT_TYPES = (TensorProto.INT64, TensorProto.INT32, TensorProto.INT16,
             TensorProto.INT8, TensorProto.UINT8)


def cast_int_argmax(model, verbose=True):
    """Insert a Cast to FLOAT in front of any ArgMax/ArgMin over an integer input.

    CLIP's text tower finds the end-of-text token with `text.argmax(dim=-1)` on
    the raw int64 token ids. TensorRT 8.2 rejects that outright:

        ERROR: onnx2trt_utils.cpp argMinMaxHelper: This version of TensorRT does
        not support INT32 ArgMin/ArgMax input data.

    ArgMax on FLOAT is supported, and the cast is numerically exact: token ids
    top out at 49407, well inside float32's exact-integer range of 2^24.
    """
    inferred = onnx.shape_inference.infer_shapes(model)
    types = {}
    for vi in list(inferred.graph.input) + list(inferred.graph.value_info):
        try:
            types[vi.name] = vi.type.tensor_type.elem_type
        except Exception:
            continue

    inserted = {}
    new_nodes = []
    for node in model.graph.node:
        if node.op_type in ("ArgMax", "ArgMin") and len(node.input) == 1:
            src = node.input[0]
            if types.get(src) in INT_TYPES:
                if src not in inserted:
                    cast_out = src + "__as_float"
                    cast = helper.make_node("Cast", [src], [cast_out],
                                            to=TensorProto.FLOAT,
                                            name=(node.name or node.op_type) + "_cast")
                    new_nodes.append(cast)
                    inserted[src] = cast_out
                    if verbose:
                        print("  cast inserted before %s (%s -> float)"
                              % (node.op_type, src[:60]))
                node.input[0] = inserted[src]
        new_nodes.append(node)

    if inserted:
        model.graph.ClearField("node")
        model.graph.node.extend(new_nodes)
    return len(inserted)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--in", dest="inputs", action="append", required=True,
                    help="ONNX file to fold (repeatable)")
    ap.add_argument("--out-dir", default="",
                    help="write results here instead of overwriting in place")
    args = ap.parse_args()

    rc = 0
    for path in args.inputs:
        model = onnx.load(path)
        before = count_mod(model)
        size_before = os.path.getsize(path) / 1e6
        print("%s:" % os.path.basename(path))
        n = fold_mod(model)
        c = cast_int_argmax(model)
        after = count_mod(model)

        if args.out_dir:
            os.makedirs(args.out_dir, exist_ok=True)
            out = os.path.join(args.out_dir, os.path.basename(path))
        else:
            out = path
        onnx.save(model, out)
        size_after = os.path.getsize(out) / 1e6

        print("%-22s Mod %d -> %d   folded %d   %.1f MB -> %.1f MB"
              % (os.path.basename(out), before, after, n, size_before, size_after))
        if after:
            print("  WARNING: %d Mod node(s) remain - this graph will fail on TensorRT 8.2" % after)
            rc = 1
    return rc


if __name__ == "__main__":
    sys.exit(main())
