# Device export - Jetson Nano (TensorRT 8.2, opset 13)

Verified record of the ONNX export produced for the Jetson Nano port.
Everything below was measured, not estimated, except the latency column marked
as *predicted*, which is replaced by a measured number once the engine
benchmark runs on the board.

Date: 2026-12-10
Export host: laptop, RTX 3050 6 GB, torch 2.14.0+cu126, open_clip 3.3.0
Target: Jetson Nano 4 GB Developer Kit, JetPack 4.6.6, L4T 32.7.6, TensorRT 8.2.1, CUDA 10.2

---

## 1. Two problems found and fixed before export

**Problem 1 - opset.** `codes/export_onnx.py` exported at opset 17. The TensorRT
8.2 ONNX parser that ships with JetPack 4.6 tops out at **opset 13**
(`onnx/onnx-tensorrt` 8.2-GA operator table). An opset-17 graph is rejected on
the device, so the export would have failed at the very last step of the port.

Fixed: `--opset` flag, default **13**.

**Problem 2 - the attention operator.** At opset 13 the export aborted:

```
torch.onnx.errors.UnsupportedOperatorError: Exporting the operator
'aten::scaled_dot_product_attention' to ONNX opset version 13 is not supported.
Support for this operator was added in version 14
```

open_clip's transformer reaches `F.scaled_dot_product_attention` through
`nn.MultiheadAttention`. That operator only exports from opset 14 onwards, and
TensorRT 8.2 has no fused attention operator anyway.

Fixed: `patch_sdpa_for_opset13()` replaces it with the explicit math form
`softmax(q * k^T / sqrt(d)) @ v` before tracing. The exported graph now contains
plain `MatMul` + `Softmax`, which is exactly the shape TensorRT wants to fuse.

---

## 2. Exported graphs

| Graph | Input | Output | Opset | Params | MACs | File (fp32) |
|---|---|---|---|---|---|---|
| `image_branch.onnx` | `image [1,3,224,224]` | `img_feat [1,512]` | 13 | 86.19 M | **17.56 G** | 329 MB |
| `text_branch.onnx` | `tokens [1,77]` int64 | `txt_feat [1,512]` | 13 | 63.43 M | **2.98 G** | 242 MB |
| `head.onnx` | `fused [1,2048]` | `logits [1,12]` | 13 | 1.06 M | 0.0045 G | 4 MB |

Total backbone: 149.6 M parameters, matching `DermLIP ViT-B-16`.

`fused = concat([img, txt, img*txt, |img-txt|])`, so `[1,2048]` is four 512-d blocks.

---

## 3. Numeric agreement with PyTorch

`codes/validate_onnx.py` runs the same fixed input through PyTorch and through
ONNX Runtime, then compares.

| Branch | Cosine | max abs delta | Verdict |
|---|---|---|---|
| image | **1.00000000** | 3.10e-06 | PASS |
| text | **1.00000000** | 3.46e-06 | PASS |
| head | **1.00000000** | 2.38e-07 | PASS |

So the export is faithful. Any accuracy movement on the device after this point
comes from TensorRT FP16, not from the export itself.

---

## 4. Operator set the TensorRT 8.2 parser has to accept

```
image_branch: Conv 1 | MatMul 61 | Gemm 12 | Softmax 12 | Erf 12 |
              ReduceMean 52 | Pow 26 | Sqrt 26 | Div 38 | Sub 26 | Mul 63 |
              Add 137 | Reshape 133 | Transpose 97 | Gather 37 | Cast 27 |
              Slice 24 | Concat 13 | Unsqueeze 12 | Squeeze 12 | Mod 12 |
              Shape 12 | Constant 323 | ConstantOfShape 1 | Equal 1 |
              Where 1 | Expand 1
text_branch:  same shape, plus ArgMax 1 | Flatten 1
head:         Gemm 2 | Relu 1
```

All of these are in the TensorRT 8.2 support matrix. The `Mod` / `ConstantOfShape` /
`Where` / `Equal` group comes from the patch-extraction and positional-embedding
slicing at the front of the ViT; if the 8.2 parser complains about any node, that
pre-processing moves to CPU NumPy - it is the cheapest possible fallback and it is
the only place those ops appear.

---

## 5. Predicted latency, and why it is only a prediction

The board has 128 Maxwell cores at ~0.92 GHz: **~0.47 TFLOPS FP16 peak**, no
Tensor Cores, no DLA, no INT8 DP4A.

| Stage | FLOPs | At 100% of peak | Realistic (30-40% of peak) |
|---|---|---|---|
| image branch (224) | 35.1 G | 75 ms | **190-250 ms** |
| text branch | 5.96 G | 13 ms | **30-60 ms** |
| head | 0.009 G | < 1 ms | < 1 ms |
| **end to end** | - | - | **220-310 ms** |

That is the honest arithmetic. It is **not** the sub-100 ms figure that earlier
planning documents assumed for an Orin Nano, and those documents have been
corrected. The number that goes into any pitch or paper is the one
`deploy/bench_engines.sh` prints on the board.

If the measured median lands above budget, the ladder in `deploy/README.md`
applies: re-export at 192 px (0.73x compute), then 160 px (0.51x), then distil.

---

## 6. Known limitation of this export run

The head used here is `data/test_out/probe_head.pt`, the **12-class smoke-test
head** (melanoma, BCC, SCC, atopic dermatitis, psoriasis, hidradenitis
suppurativa, cutaneous lupus, pemphigus vulgaris, bullous pemphigoid,
epidermolysis bullosa, ichthyosis, CTCL). It exists to prove the pipeline, which
it does.

The production heads - the 2-class **Stage 1 contagion gate** and the 50-class
**Stage 2 identifier** - live with the training outputs on the college PC
(`E:\SkinShield`). Re-run the same export there with:

```bash
python codes/export_onnx.py --head <production probe_head.pt> --out export_nano_prod --opset 13
```

Nothing else changes: same graphs, same opset, same validation.

---

## 7. Reproduce

```bash
# export (PC)
python codes/export_onnx.py --data data --head data/test_out/probe_head.pt \
    --out export_nano --opset 13 --img-size 224

# validate (PC) - prints the tables above and writes validation.json
python codes/validate_onnx.py --dir export_nano \
    --model redlessone/DermLIP_ViT-B-16 --head data/test_out/probe_head.pt

# build + benchmark (device)
scp -r export_nano/ nano@<ip>:~/skinshield_onnx/
scp deploy/*.sh deploy/check_parity.py nano@<ip>:~/
ssh nano@<ip> 'chmod +x *.sh && ./build_engines.sh && ./bench_engines.sh'
```

Expected engine sizes once built FP16: image ~172 MB, text ~127 MB, head ~2 MB.
