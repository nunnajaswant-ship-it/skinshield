# Final 37-class SkinShield on Jetson Nano 4 GB - runbook

Target hardware: **Jetson Nano Developer Kit 4 GB (Maxwell, JetPack 4.6.x, L4T 32.7.x,
Python 3.6, TensorRT 8.2.1, CUDA 10.2)**.

This is the runbook for the **current final audited model**:

> 37-class image-only final model: frozen DermLIP ViT-B-16 `cls12_proj` 512-d features
> -> balanced logistic regression C=3, offsets DF -2.0 / melanoma +1.0, SK text-margin
> boost lambda 0.5. The structured triage form is collected by the app and shown as
> clinical context; there is no 37-class text head yet, so the form does not change the
> 37-class score. PAD-5 and DermaCon-19 fusion are separate research evidence, not a
> unified 37-class model.

Do **not** use the old `device_transfer` / `deploy/run_day_one.sh` 12-class smoke head
or 50-class Stage-2 head as the final model. The old package is still useful for
JetPack/TensorRT smoke testing and for the `image_branch.onnx` graph (same DermLIP
encoder), but its `head.onnx` and `text_branch.onnx` are not the final 37-class model.

---

## 0. On the board: confirm the environment

Power from the **5 V / 4 A barrel jack**, not micro-USB.

```bash
cd ~/deploy
chmod +x jetson_bringup.sh
./jetson_bringup.sh | tee ~/jetson_bringup.txt
```

Check:
- `TensorRT present: /usr/lib/aarch64-linux-gnu/libnvinfer.so.8`
- free RAM roughly 3000 MB or more
- free disk 5 GB or more
- camera device if using a camera
- `python3 --version` is 3.6.x

Set 10 W mode and pin clocks for engine build/inference:

```bash
sudo nvpmodel -m 0
sudo jetson_clocks
```

If the engine build dies from memory, add swap once:

```bash
sudo fallocate -l 4G /swapfile
sudo chmod 600 /swapfile
sudo mkswap /swapfile
sudo swapon /swapfile
```

---

## 1. On the college PC: build the final 37-class deployment folder

The final image branch is the same DermLIP `encode_image` graph already validated for
TensorRT 8.2. The missing piece for the final model is the **37-class linear head +
offsets + SK boost constants** (`head37.npz`).

Run on the college PC (the script uses the E:\\SkinShield caches from E28/E29):

```bat
cd /d C:\Users\admin
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@3c1d5b5/codes/export_final37_deploy.py
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@3c1d5b5/codes/export_onnx.py
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@3c1d5b5/codes/onnx_fold.py
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@3c1d5b5/codes/train_dermlip.py
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@3c1d5b5/codes/labels_v3.py
curl -O https://cdn.jsdelivr.net/gh/nunnajaswant-ship-it/skinshield@3c1d5b5/codes/labels_v2.py
python -W ignore export_final37_deploy.py --out E:\SkinShield\deploy_final37
```

The commit containing `codes/export_final37_deploy.py` and
`deploy/final37_infer.py` is `3c1d5b5`.

It writes:

| File | Purpose |
|---|---|
| `deploy_final37/head37.npz` | 37-class `W`, `b`, class list, offsets, `T37`, SK mean/sd/lambda |
| `deploy_final37/image_branch.onnx` | DermLIP `encode_image` ONNX opset 13, input `[1,3,224,224]`, output `[1,512]` |
| `deploy_final37/preprocess.json` | exact resize/crop/mean/std transformation |
| `deploy_final37/class_names.json` | ordered 37 classes |
| `deploy_final37/sample_input.npy`, `sample_img_feat.npy` | one-image PC reference for device parity |

Sanity line to check: in-domain top-1 should print about **0.4188** (reference E29 full
config) and 37 classes should be present. If you already have a known-good
`image_branch.onnx` from the old export, you can pass
`--existing-onnx E:\SkinShield\export_nano\image_branch.onnx` instead of re-exporting.

If the script errors on `fold_mod`/`onnx`, copy `codes/onnx_fold.py` and
`codes/export_onnx.py` beside it (they are already in the repo).

---

## 2. Copy the bundle to the Jetson

USB stick (simplest, no network):

```bash
# on board, after plugging the stick
cp -r /media/$USER/<STICK>/deploy_final37 ~/deploy_final37
cp /media/$USER/<STICK>/deploy/final37_infer.py ~/deploy/
cp /media/$USER/<STICK>/deploy/build_engines.sh ~/deploy/
```

Or over Ethernet/Wi-Fi with `scp`:

```bash
scp -r E:\SkinShield\deploy_final37 nano@<board-ip>:~/deploy_final37
scp deploy/final37_infer.py deploy/build_engines.sh nano@<board-ip>:~/deploy/
```

On the board:

```bash
mkdir -p ~/skinshield_engines
chmod +x ~/deploy/*.sh ~/deploy/final37_infer.py
```

---

## 3. Build the image TensorRT FP16 engine

Only `image_branch.onnx` is needed for the final model. `build_engines.sh` skips missing
text/head graphs automatically:

```bash
cd ~/deploy
./build_engines.sh ~/deploy_final37 ~/skinshield_engines
```

Or run `trtexec` directly:

```bash
/usr/src/tensorrt/bin/trtexec \
  --onnx=$HOME/deploy_final37/image_branch.onnx \
  --saveEngine=$HOME/skinshield_engines/image_branch.fp16.engine \
  --fp16 --workspace=1024 \
  --timingCacheFile=$HOME/skinshield_engines/timing.cache
```

The image branch can take **20-40 minutes** on a 4 GB Nano. Do not interrupt it. Later
rebuilds use the timing cache and are much faster.

Expected engine: `~/skinshield_engines/image_branch.fp16.engine`.

---

## 4. Device parity check

The engine output must match the PC sample feature:

```bash
python3 ~/deploy/final37_infer.py \
  --check-bundle ~/deploy_final37 \
  --engine ~/skinshield_engines/image_branch.fp16.engine \
  --head ~/deploy_final37/head37.npz \
  --preprocess ~/deploy_final37/preprocess.json
```

Expected: `PC-vs-engine image feature cosine 0.999... (min 0.999) -> PASS`.
Exit code 0 only if the cosine passes.

---

## 5. Run one image through the final 37-class model

```bash
python3 ~/deploy/final37_infer.py \
  --image ~/test.jpg \
  --engine ~/skinshield_engines/image_branch.fp16.engine \
  --head ~/deploy_final37/head37.npz \
  --preprocess ~/deploy_final37/preprocess.json \
  --topk 5 \
  --json ~/result.json
```

It prints top-1 through top-5 classes and probabilities. The image is preprocessed with
the same open_clip resize-shortest / center-crop / normalize rule saved in
`preprocess.json`; the feature is L2-normalized in the runtime, then the final W/b,
offsets and SK boost are applied in NumPy. No PyTorch or open_clip is needed on the board.

---

## 6. Benchmark what the board actually does

```bash
cd ~/deploy
./bench_engines.sh ~/skinshield_engines
```

Run twice if you want the 5 W vs 10 W comparison. Quote the measured median/p99
latency from the report; never quote a laptop-estimated number as the board latency.
For the end-to-end app, measure image capture + preprocessing + engine + top-k display.

---

## 7. App layer: camera + structured triage form

Once Steps 4-6 pass, wire the board app around `final37_infer.py`:

```text
camera frame -> preprocess -> image_branch.engine -> head37.npz -> top-1/3/5
structured form (6 flags + age/sex/site + optional descriptors) -> local SQLite
```

Important:
- The final audited 37-class model is **image-only**. The form is collected for the
  triage record and future Indian 37-class text training; it is **not** fused into the
  37-class output yet.
- PAD-5 and DermaCon-19 fusion need separate bed-specific heads and are research
  demos, not part of the 37-class image runtime.
- Camera: Pi Camera v2 (IMX219) or a USB UVC camera works on JetPack 4.6; Pi Camera v3
  (IMX708) does not enumerate on L4T 32.x.
- Run as a single process on `0.0.0.0:5000` (Flask) and later add a systemd unit for
  boot/offline operation. Keep a local session log (SQLite) for the pilot audit trail.
- IoT/sensor inputs are not part of current metrics; keep them as a separate displayed
  panel or planned branch until a sensor-only model is collected/trained.

A simple USB-camera/Flask wrapper can be added after the CLI and parity gates pass;
do not put UI wiring ahead of verifying the image engine.

---

## 8. Troubleshooting

| Symptom | Fix |
|---|---|
| `tensorrt missing` | `sudo apt install -y python3-libnvinfer` (ships with JetPack; check L4T/TRT in bringup) |
| `pycuda missing` | `sudo apt install -y python3-pycuda` or compile `pip3 install pycuda` |
| engine deserialization fails | ensure 10 W mode + `jetson_clocks`; rebuild with `/usr/src/tensorrt/bin/trtexec` |
| build OOM | add 4 GB swap; close desktop; do not run a second process |
| `Unsupported operator Mod` | use the folded `image_branch.onnx` produced by `export_final37_deploy.py` / old export; rerun `onnx_fold` |
| top-1 mismatch vs PC | check `preprocess.json`; ensure resize-shortest + center crop 224 + L2 normalization; compare feature cosine first |
| no `/dev/video0` | check camera model (IMX219/USB UVC; not IMX708); `v4l2-ctl --list-devices` |

---

## 9. What is safe to claim after this run

Once Steps 4-6 pass, you can claim:
- the final 37-class image model runs on the Jetson Nano via TensorRT FP16;
- PC-to-device feature parity (cosine >= 0.999);
- measured latency from `bench_engines.sh` on the actual board.

Do not claim:
- 37-class text fusion (not trained yet);
- PAD-5 / DermaCon-19 fusion as one 37-class model;
- sensor fusion or autonomous diagnosis;
- accuracy numbers that were not measured on the deployed board / cohort.
