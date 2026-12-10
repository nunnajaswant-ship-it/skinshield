#!/usr/bin/env bash
# SkinShield - latency / throughput / power benchmark on the Jetson Nano.
#
#   chmod +x bench_engines.sh
#   ./bench_engines.sh ~/skinshield_engines
#
# Reports, per engine: median and 99th-percentile GPU compute time, throughput,
# and the power/thermal envelope sampled with tegrastats during the run.
#
# IMPORTANT: run this twice.
#   1. as-is                              -> 5 W-ish default behaviour
#   2. after: sudo nvpmodel -m 0 && sudo jetson_clocks
# and keep both reports. The difference is your field-deployment decision.

set -eu

ENG_DIR="${1:-$HOME/skinshield_engines}"
TRTEXEC="${TRTEXEC:-/usr/src/tensorrt/bin/trtexec}"
RUNS="${RUNS:-200}"
WARMUP="${WARMUP:-2000}"

if [ ! -x "$TRTEXEC" ]; then
  TRTEXEC="$(command -v trtexec || true)"
fi
[ -x "$TRTEXEC" ] || { echo "trtexec not found"; exit 1; }

OUT="$ENG_DIR/bench_$(date +%Y%m%d_%H%M).txt"
echo "report: $OUT"
echo

{
  echo "SkinShield Jetson Nano benchmark"
  echo "date:     $(date -Is)"
  echo "l4t:      $(cat /etc/nv_tegra_release 2>/dev/null | tr '\n' ' ')"
  echo "power:    $(nvpmodel -q 2>/dev/null | tr '\n' ' ')"
  echo "clocks:   $(cat /sys/devices/gpu.0/devfreq/57000000.gpu/cur_freq 2>/dev/null) Hz GPU"
  echo "runs:     $RUNS (warmup ${WARMUP} ms)"
  echo
} | tee -a "$OUT"

for eng in "$ENG_DIR"/*.engine; do
  [ -e "$eng" ] || { echo "no .engine files in $ENG_DIR"; exit 1; }
  name=$(basename "$eng")
  echo "============================================================" | tee -a "$OUT"
  echo "ENGINE $name  ($(du -h "$eng" | cut -f1))" | tee -a "$OUT"
  echo "============================================================" | tee -a "$OUT"

  # sample power/thermal in the background while the benchmark runs
  if command -v tegrastats >/dev/null 2>&1; then
    ( tegrastats --interval 500 > "$ENG_DIR/tegrastats_${name}.log" 2>/dev/null & echo $! > /tmp/tegrastats.pid )
  fi

  "$TRTEXEC" \
    --loadEngine="$eng" \
    --warmUp="$WARMUP" \
    --iterations="$RUNS" \
    --avgRuns=100 \
    --noDataTransfers 2>&1 | grep -E "Latency|Throughput|GPU Compute Time|Host to Device|Device to Host|total" | tee -a "$OUT"

  if [ -f /tmp/tegrastats.pid ]; then
    kill "$(cat /tmp/tegrastats.pid)" 2>/dev/null || true
    rm -f /tmp/tegrastats.pid
    echo "--- power/thermal during run (first and last sample) ---" | tee -a "$OUT"
    head -n 2 "$ENG_DIR/tegrastats_${name}.log" | tee -a "$OUT"
    tail -n 2 "$ENG_DIR/tegrastats_${name}.log" | tee -a "$OUT"
  fi
  echo | tee -a "$OUT"
done

echo "DONE. Send $OUT back for the decision gate."
