#!/usr/bin/env bash
# SkinShield - build TensorRT engines on the Jetson Nano (JetPack 4.6.x, TRT 8.2)
#
# Copy the exported ONNX folder to the device first:
#   scp -r export_nano/ nano@<ip>:~/skinshield_onnx/
#
# Then, on the device:
#   chmod +x build_engines.sh
#   ./build_engines.sh ~/skinshield_onnx ~/skinshield_engines
#
# WHY THE FLAGS BELOW:
#   --fp16                  Nano (Maxwell, compute 5.3) has fast FP16 but no
#                           Tensor Cores; FP16 is still the right precision.
#   --workspace=1024        TRT 8.x takes MiB. 1024 is safe on a 4 GB Nano.
#   --timingCacheFile       Engine builds on the Nano are slow (tens of minutes
#                           for a ViT). The timing cache makes rebuilds minutes.
#   --minShapes/opt/maxShapes are NOT used: the exported graphs are static
#                           batch-1, which is what the device runs.
#
# INT8: skipped deliberately. Maxwell sm_53 has no DP4A, so INT8 calibration
# buys little on this board and risks accuracy. FP16 is the target.

set -eu

ONNX_DIR="${1:-$HOME/skinshield_onnx}"
ENG_DIR="${2:-$HOME/skinshield_engines}"
TRTEXEC="${TRTEXEC:-/usr/src/tensorrt/bin/trtexec}"

if [ ! -x "$TRTEXEC" ]; then
  TRTEXEC="$(command -v trtexec || true)"
fi
if [ -z "$TRTEXEC" ] || [ ! -x "$TRTEXEC" ]; then
  echo "trtexec not found. On JetPack it is usually /usr/src/tensorrt/bin/trtexec"
  echo "Install with: sudo apt install -y tensorrt"
  exit 1
fi

mkdir -p "$ENG_DIR"
CACHE="$ENG_DIR/timing.cache"

echo "trtexec:  $TRTEXEC"
echo "onnx dir: $ONNX_DIR"
echo "eng dir:  $ENG_DIR"
echo

for name in image_branch text_branch head; do
  src="$ONNX_DIR/$name.onnx"
  out="$ENG_DIR/$name.fp16.engine"
  if [ ! -f "$src" ]; then
    echo "SKIP $name (missing $src)"
    continue
  fi
  echo "============================================================"
  echo "BUILD $name -> $(basename "$out")   $(date)"
  echo "  (the image branch can take 20-40 min on a 4 GB Nano; let it run)"
  echo "============================================================"
  "$TRTEXEC" \
    --onnx="$src" \
    --saveEngine="$out" \
    --fp16 \
    --workspace=1024 \
    --timingCacheFile="$CACHE" \
    --verbose 2>&1 | tail -n 40
  echo
done

echo "=== engines ==="
ls -lh "$ENG_DIR"/*.engine 2>/dev/null || echo "no engines produced"
echo
echo "Next: ./bench_engines.sh $ENG_DIR"
