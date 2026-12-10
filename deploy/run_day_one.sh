#!/usr/bin/env bash
# SkinShield - day one on the Jetson Nano.
#
# Does the whole port in one run: check the toolchain, build the three FP16
# engines in the right order, then prove the model matches the PC reference.
#
#   ./run_day_one.sh ~/skinshield_onnx ~/skinshield_bundle
#
# Order matters: the head and text graphs build in under a minute, so a broken
# toolchain shows up immediately instead of 30 minutes into the image branch.
#
# Everything it writes goes into ~/skinshield_engines and ~/skinshield_report.txt.

set -u

ONNX_DIR="${1:-$HOME/skinshield_onnx}"
BUNDLE_DIR="${2:-$HOME/skinshield_bundle}"
ENG_DIR="$HOME/skinshield_engines"
REPORT="$HOME/skinshield_report.txt"
SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"

say() { printf '\n=== %s ===\n' "$1"; }
fail() { printf 'FAIL: %s\n' "$1" | tee -a "$REPORT"; exit 1; }

: > "$REPORT"
exec > >(tee -a "$REPORT") 2>&1

say "0. environment"
date -Is
echo "host:     $(hostname)"
echo "l4t:      $(tr '\n' ' ' < /etc/nv_tegra_release 2>/dev/null)"
echo "kernel:   $(uname -r)"
echo "python3:  $(python3 --version 2>&1)"
echo "ram free: $(free -m | awk '/Mem:/{print $7}') MB"
echo "disk free:$(df -BG / | awk 'NR==2{gsub("G","",$4); print $4}') GB"

python3 - <<'PY'
import sys
ok = True
for mod in ("numpy", "tensorrt"):
    try:
        m = __import__(mod)
        print("  %-10s %s" % (mod, getattr(m, "__version__", "present")))
    except Exception as e:
        print("  %-10s MISSING (%s)" % (mod, e))
        ok = False
try:
    import pycuda.autoinit  # noqa
    print("  %-10s present" % "pycuda")
except Exception as e:
    print("  %-10s MISSING (%s)" % ("pycuda", e))
    ok = False
sys.exit(0 if ok else 3)
PY
[ $? -eq 3 ] && fail "python deps missing: install python3-libnvinfer (ships with JetPack) and pycuda"

TRTEXEC="${TRTEXEC:-/usr/src/tensorrt/bin/trtexec}"
[ -x "$TRTEXEC" ] || TRTEXEC="$(command -v trtexec || true)"
[ -n "$TRTEXEC" ] && [ -x "$TRTEXEC" ] || fail "trtexec not found (expected /usr/src/tensorrt/bin/trtexec)"
echo "trtexec:  $TRTEXEC"

say "1. inputs"
for f in image_branch.onnx text_branch.onnx head.onnx; do
  [ -f "$ONNX_DIR/$f" ] || fail "missing $ONNX_DIR/$f (copy the export_nano folder across)"
  echo "  $f  $(du -h "$ONNX_DIR/$f" | cut -f1)"
done
for f in input_image.npy input_tokens.npy expected.npz manifest.json; do
  [ -f "$BUNDLE_DIR/$f" ] || fail "missing $BUNDLE_DIR/$f (copy the bundle across)"
done
echo "  bundle OK"

# Power mode: 10 W + max clocks is worth a large fraction of the runtime here.
say "2. power mode"
sudo -n nvpmodel -m 0 2>/dev/null && echo "  nvpmodel -> MAXN (10 W)" || echo "  nvpmodel needs sudo; run: sudo nvpmodel -m 0"
sudo -n jetson_clocks 2>/dev/null && echo "  clocks pinned" || echo "  jetson_clocks skipped (needs sudo)"

mkdir -p "$ENG_DIR"
say "3. build engines (FP16)"

build_one() {
  local name="$1"
  if [ -f "$ENG_DIR/$name.fp16.engine" ]; then
    echo "  $name: engine already exists, skipping"
    return 0
  fi
  echo "--- $name  $(date +%H:%M:%S)"
  "$TRTEXEC" --onnx="$ONNX_DIR/$name.onnx" --saveEngine="$ENG_DIR/$name.fp16.engine" \
      --fp16 --workspace=1024 --timingCacheFile="$ENG_DIR/timing.cache" \
      2>&1 | grep -E "Engine deserialization|PASSED|FAILED|error|Error|Latency|Throughput|Total Host|^&&" | tail -n 12
  [ -f "$ENG_DIR/$name.fp16.engine" ] || return 1
  echo "  $name: $(du -h "$ENG_DIR/$name.fp16.engine" | cut -f1)"
}

build_one head        || fail "head engine failed to build (parser error above)"
build_one text_branch || fail "text_branch engine failed to build"
echo
echo "the image branch can take 20-40 minutes on this board - let it run"
build_one image_branch || fail "image_branch engine failed to build"

say "4. device vs PC reference"
python3 "$SCRIPT_DIR/smoke_device.py" --bundle "$BUNDLE_DIR" --engines "$ENG_DIR" --precision fp16
SMOKE=$?

say "5. latency"
"$SCRIPT_DIR/bench_engines.sh" "$ENG_DIR"

say "summary"
echo "smoke test exit: $SMOKE  (0 = TensorRT matches PyTorch)"
echo "report: $REPORT"
exit 0
