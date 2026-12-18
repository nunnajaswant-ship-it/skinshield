# Deployment on the Jetson Nano (4 GB)

> **Final-model note (18 Dec 2026):** this folder was written for the earlier 12-class
> smoke / tri-modal path. For the current final audited **37-class image model**, use
> `deploy/FINAL37_JETSON_RUNBOOK.md`, `codes/export_final37_deploy.py` and
> `deploy/final37_infer.py`. The old `run_day_one.sh` / `smoke_device.py` package is
> still useful for JetPack/TensorRT smoke testing and the `image_branch.onnx` graph.

The device is a **Jetson Nano Developer Kit (4 GB, Maxwell)** - not an Orin Nano. That single fact
changes the software stack, the latency target and the sensor wiring. This folder is the runbook for
the port.

Everything here is written for the board we actually have.

---

## 0. How code gets onto the board

A Jetson Nano is not an Arduino. There is no upload button and no serial flash:
the micro-USB port only carries a serial console (115200 baud) and a reduced
5 W power feed. Three ways to move code, in order of effort:

| Route | Needs | Use when |
|---|---|---|
| **USB stick** | nothing | first day, no network configured |
| **Ethernet, direct cable** | static IPs on both ends, then `scp`/`ssh` | iterating over several days |
| **Serial console** | PuTTY on the micro-USB port at 115200 | no monitor at all (still needs a stick for files) |

For the TensorRT build specifically, power the board from the **5 V / 4 A barrel
jack**. Micro-USB power caps it at 5 W, the GPU clocks drop, and a build that
takes 30 minutes starts taking hours.

---

## 1. What the board actually is

| Property | Jetson Nano 4 GB | Consequence for SkinShield |
|---|---|---|
| SoC | Tegra X1, 4x Cortex-A57 | CPU-side preprocessing is not free |
| GPU | 128-core Maxwell, compute **5.3** | no Tensor Cores, **no DLA**, no DP4A |
| Peak FP16 | ~0.47 TFLOPS | a ViT-B/16 at 224 px is a few hundred ms, not tens |
| RAM | 4 GB LPDDR4, shared with GPU | one process, batch 1, no parallel model copies |
| Max JetPack | **4.6.6** (L4T 32.7.6, EOL Nov 2024) | Ubuntu 18.04, kernel 4.9 |
| CUDA | 10.2 | no modern PyTorch wheels |
| TensorRT | **8.2.1** | ONNX parser wants **opset <= 13** |
| cuDNN | 8.2 | - |
| Python | 3.6.9 | `open_clip` and current `torch` do not install |
| ADC | **none** | analog sensors need an external ADC |
| Wi-Fi | **none** on the dev kit | USB dongle or Ethernet |

Two of those rows decide the whole plan:

1. **Python 3.6 + CUDA 10.2** means the training stack does not run on the board. Do not try.
2. **TensorRT 8.2** means an opset-17 export is rejected. Export at opset 13.

---

## 2. The architecture decision

```
PC / laptop (RTX 3050, torch 2.14+cu126)          Jetson Nano (JetPack 4.6.6)
----------------------------------------          ---------------------------
PyTorch + open_clip + DermLIP                      TensorRT runtime only
export 3 ONNX graphs (opset 13, batch 1)  ---->    build 3 FP16 engines, once
validate numerics vs PyTorch                       run engines + Flask app
                                                   no PyTorch, no open_clip
```

The board never sees PyTorch. It only ever loads `.engine` files. This is not a downgrade - it is how
Jetson deployment is supposed to work, and it removes the Python 3.6 problem entirely.

The three graphs are the ones the training pipeline already uses:

| Graph | Input | Output |
|---|---|---|
| `image_branch.onnx` | `image` `[1,3,H,W]` | `img_feat` `[1,512]` |
| `text_branch.onnx` | `tokens` `[1,77]` int64 | `txt_feat` `[1,512]` |
| `head.onnx` | `fused` `[1,2048]` | `logits` `[1,C]` |

`fused = concat([img, txt, img*txt, |img-txt|])`, identical to `train_dermlip.fused_features`.

---

## 3. Plan of action

### P0 - Inventory (30 min, do this first)

```bash
chmod +x jetson_bringup.sh
./jetson_bringup.sh
```

Send the output back. It tells us the exact L4T build, TensorRT version, power mode, whether the GPU
clock is capped, whether a camera enumerates, which I2C addresses answer, and how much RAM is free.
Do not install anything before this. Half the surprises below are visible in that output.

**Gate G0:** we know the JetPack build, the camera situation and the I2C map.

### P1 - Export on the PC (done, repeatable)

```bash
python codes/export_onnx.py \
  --data  data \
  --head  data/test_out/probe_head.pt \
  --out   export_nano \
  --opset 13 --img-size 224
```

Produces the three graphs plus `class_names.json`. `--opset 13` is not optional on TRT 8.2.
`--img-size 160` is the fallback we use if 224 is too slow (see G3).

Two things the script now handles that the original version did not:

- **opset 13, not 17.** TensorRT 8.2 parses opset 13; an opset-17 graph is rejected on the board.
- **SDPA is decomposed.** torch cannot export `aten::scaled_dot_product_attention` below opset 14,
  so `patch_sdpa_for_opset13()` rewrites open_clip's attention as `matmul + softmax` before tracing.
  TensorRT 8.2 has no fused attention operator, so this is also the faster graph.

**Gate G1: PASSED on 2026-12-10.** Cosine vs PyTorch = 1.00000000 on all three branches
(max abs delta 3.1e-06 / 3.5e-06 / 2.4e-07). Verified numbers, sizes and the operator histogram are
in [`../results/DEVICE_EXPORT.md`](../results/DEVICE_EXPORT.md).

Note: the head exported in that run is the 12-class smoke head. The production 2-class gate and
50-class identifier heads are re-exported on the college PC with the same command - see section 7 of
the results file.

### P2 - Build engines on the device (1-2 h, mostly waiting)

```bash
scp -r export_nano/ nano@<ip>:~/skinshield_onnx/
scp deploy/build_engines.sh nano@<ip>:~/
ssh nano@<ip> 'chmod +x build_engines.sh && ./build_engines.sh ~/skinshield_onnx ~/skinshield_engines'
```

FP16, workspace 1024 MiB, timing cache on. The image branch can take 20-40 minutes on this board -
that is normal, not a hang. The timing cache makes every later rebuild minutes.

**Gate G2:** three `.engine` files exist and load without warnings.

### P3 - Benchmark and decide (30 min)

```bash
./bench_engines.sh ~/skinshield_engines        # as-is
sudo nvpmodel -m 0 && sudo jetson_clocks
./bench_engines.sh ~/skinshield_engines        # at full clocks
```

**Gate G3 - the latency ladder.** End-to-end budget is image + text + head + pre/post.

| Measured image-branch median (224, FP16) | Decision |
|---|---|
| <= 250 ms | keep 224. State "under 500 ms end-to-end" once measured |
| 250-400 ms | keep 224, record the real number, quote it instead of a target |
| 400-700 ms | re-export at **192** and rebuild; expect ~0.73x the compute |
| > 700 ms | re-export at **160** (~0.51x); if still over, distil a small student |

This ladder exists because the earlier plan assumed Orin Nano. On this board "under 100 ms" is not
reachable with a 149.6M-parameter ViT at 224 px, and we will not claim it. We measure, then we quote
the measurement.

### P4 - Camera and sensors (the real porting work)

**Camera.** L4T 32.x ships drivers for IMX219 (Pi Camera v2) and IMX477. A **Pi Camera Module 3
(IMX708) will not enumerate** on JetPack 4.6 - its driver is not in that kernel. Options, in order of
effort:

1. Pi Camera v2 (IMX219) on the Nano CSI connector - supported out of the box.
2. USB UVC camera - always works, costs ~1 USB port and ~2 W.
3. Keep the Pi as a camera node - most moving parts, least preferred.

**Sensors.** The Nano has **no ADC**. The rig we built on the Pi used one for the capacitive moisture
sensor and the analog MIC module. On the Nano:

| Signal | Path on the Nano |
|---|---|
| BH1750 light (I2C 0x23) | direct on I2C-1, pins 3/5 - no change |
| TCS34725 colour (I2C 0x29) | direct on I2C-1 - no change |
| Temperature (digital) | direct on I2C or 1-wire - no change |
| Capacitive moisture (analog) | **ADS1115** on I2C (0x48), A0 |
| MIC module (analog) | **ADS1115** A1, or a USB audio dongle (simpler, better) |

Budget ~600 for an ADS1115 breakout. A USB sound card avoids ADC channel sharing for the microphone
and is the lower-risk choice for the demo.

### P5 - Integrate the device app

Target flow, all offline, single process:

```
camera frame -> preprocess -> image engine ┐
symptom text -> tokenize   -> text engine  ├-> fuse -> head engine -> top-3 + gate
sensors      -> 8 features ---------------─┘                        -> referral text
```

Run the Flask dashboard on `0.0.0.0:5000`, wrap it in a systemd unit so it starts at boot with no
network, and keep a local SQLite log of session outputs for the pilot audit trail.

**Gate G5:** device boots with the network unplugged and completes a full inference.

### P6 - Field checks

- 30-minute soak with `tegrastats` - watch for thermal throttle at 5 W vs 10 W.
- Power: the dev kit needs the **5 V 4 A barrel jack** for 10 W mode; micro-USB gives 5 W and will
  throttle. A field unit needs a 10,000 mAh+ USB-C PD pack with a 5 V/4 A path.
- Cold boot to first inference, timed.
- Airplane-mode test: no hidden downloads at startup.

---

## 4. What must be re-measured (and what must not be re-claimed)

Unchanged, because they are dataset results computed on the PC: Stage 1 gate sensitivity 93.1%,
Stage 2 macro-F1 0.834 (50 conditions), the 53% caption-leakage finding, zero-shot 22% top-1 / 44%
top-5 over 150 conditions.

Must be produced on the device before anyone quotes it: **latency, power draw, memory footprint, and
cold-start time**. There is no legitimate way to estimate those from a laptop run.

Also new and unavoidable: **FP16 accuracy parity**. TensorRT FP16 is not bit-exact. We compare the
device's top-1 predictions against the PC's on a fixed 500-image sample and report agreement. If
agreement drops below 99%, we investigate before shipping.

---

## 5. Honest gap: how the IoT sensors enter the model

The trained tri-modal head (macro-F1 0.834) fuses image, text and *clinical metadata* from the
dataset - age band, sex, body site and similar. The on-device rig produces four environmental/skin
channels (temperature, moisture, light, RGB). Those are not the same vector.

Three ways to close it, in order of honesty:

1. **Now (pilot):** keep the sensor stream as a rule-based pre-screen and a displayed clinical
   context panel; the gate and the identifier run on image + text. Nothing is claimed that the model
   does not do.
2. **Next:** train a small sensor-only branch on collected device sessions (a few thousand) and fuse
   at the logit level.
3. **Later:** fold sensor features into the fused vector and retrain the head end-to-end.

Option 1 is what ships first. Options 2 and 3 are what the pilot data buys.

---

## 6. Scripts in this folder

| File | Runs on | Purpose |
|---|---|---|
| `run_day_one.sh` | device | one command: checks, then builds all three engines in the right order, then proves parity |
| `jetson_bringup.sh` | device | read-only inventory: L4T, TRT, clocks, camera, I2C, memory, thermals |
| `build_engines.sh` | device | ONNX -> FP16 TensorRT engines, with timing cache |
| `bench_engines.sh` | device | median/p99 latency, throughput, power sampling per engine |
| `smoke_device.py` | device | runs the engines on the replay bundle and compares against PyTorch |
| `check_parity.py` | device | FP16 vs FP32 agreement, if both engine sets are built |

All of them are read-only apart from writing engines and reports into the folder you name.

### Day one, end to end

```bash
# on the PC - build the transfer folder (ONNX graphs + replay bundle + scripts)
python codes/export_onnx.py --head <head.pt> --out export_nano --opset 13
python codes/make_device_bundle.py --image <one test image> --head <head.pt> --out bundle

# on the device - one command does the rest
cd ~/deploy && ./run_day_one.sh ~/skinshield_onnx ~/skinshield_bundle
```
