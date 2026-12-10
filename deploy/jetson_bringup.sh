#!/usr/bin/env bash
# SkinShield - Jetson Nano bring-up inventory
#
# Run this ON the Jetson Nano, first thing, before installing anything.
# It only reads state; it never installs, flashes or configures.
#
#   chmod +x jetson_bringup.sh
#   ./jetson_bringup.sh
#
# The output is the ground truth we plan from: exact L4T/JetPack, TensorRT
# version, power mode, clocks, camera present, I2C devices present, memory,
# storage and thermals. Copy the whole output back into the project notes.

set -u

hr() { printf '\n%s\n' "------------------------------------------------------------"; }
section() { hr; printf '%s\n' "$1"; hr; }

section "1. Board and L4T / JetPack"
if [ -f /etc/nv_tegra_release ]; then
  cat /etc/nv_tegra_release
else
  echo "MISSING /etc/nv_tegra_release - this may not be a Jetson, or L4T is broken"
fi
echo
if [ -f /etc/nv_boot_control.conf ]; then cat /etc/nv_boot_control.conf; fi
echo "model:      $(tr -d '\0' < /proc/device-tree/model 2>/dev/null)"
echo "compatible: $(tr -d '\0' < /proc/device-tree/compatible 2>/dev/null)"
echo "kernel:     $(uname -a)"
echo "ubuntu:     $(lsb_release -ds 2>/dev/null)"
echo "python3:    $(python3 --version 2>&1)"

section "2. Compute stack versions"
echo "CUDA:      $( (nvcc --version 2>/dev/null | grep -i release) || echo 'nvcc not on PATH')"
dpkg -l 2>/dev/null | grep -E 'tensorrt|libnvinfer|cudnn' | awk '{printf "  %-42s %s\n", $2, $3}' || true
dpkg -l 2>/dev/null | grep -E '^ii +nvidia-jetpack' | awk '{printf "  %-42s %s\n", $2, $3}' || true
python3 - <<'PY' 2>/dev/null || echo "  (tensorrt python bindings not importable)"
try:
    import tensorrt as trt
    print("  tensorrt python:", trt.__version__)
except Exception as e:
    print("  tensorrt python: unavailable ->", e)
PY

section "3. Power mode and clocks (decides half of your latency)"
echo "nvpmodel:"
nvpmodel -q 2>/dev/null || echo "  nvpmodel not found"
echo
echo "clocks:"
if command -v jetson_clocks >/dev/null 2>&1; then
  jetson_clocks --show 2>/dev/null || echo "  run with sudo to show clocks"
else
  echo "  jetson_clocks not found (expected at /usr/bin/jetson_clocks)"
fi
echo
echo "GPU rail:"
cat /sys/devices/gpu.0/devfreq/57000000.gpu/cur_freq 2>/dev/null || true
cat /sys/devices/gpu.0/devfreq/57000000.gpu/max_freq 2>/dev/null || true

section "4. Memory, storage and swap"
free -h
echo
df -h / | tail -n 1
echo
echo "zram / swap:"
swapon --show 2>/dev/null || echo "  no swap - a 4 GB Nano will OOM on a 224 px ViT build without it"

section "5. Thermals (throttling check)"
for z in /sys/devices/virtual/thermal/thermal_zone*/; do
  name=$(cat "$z/type" 2>/dev/null)
  temp=$(cat "$z/temp" 2>/dev/null)
  [ -n "$name" ] && printf '  %-24s %s\n' "$name" "$((temp/1000))C"
done

section "6. Camera - this is the usual surprise"
echo "video devices:"
ls -l /dev/video* 2>/dev/null || echo "  NO /dev/video* - no camera detected"
echo
if command -v v4l2-ctl >/dev/null 2>&1; then
  for d in /dev/video*; do
    [ -e "$d" ] || continue
    echo "  $d:"
    v4l2-ctl -d "$d" --list-formats-ext 2>/dev/null | head -n 12
  done
else
  echo "  v4l2-ctl not installed: sudo apt install -y v4l-utils"
fi
echo
echo "CAMERA NOTE: L4T 32.x (JetPack 4.6.x) has drivers for IMX219 (Pi Camera v2)"
echo "and IMX477. A Pi Camera Module 3 (IMX708) will NOT enumerate here."
echo "If /dev/video0 is missing, use a USB UVC camera instead."

section "7. I2C / SPI - what the sensors actually are"
echo "i2c buses:"
ls /dev/i2c-* 2>/dev/null || echo "  none"
for bus in /dev/i2c-*; do
  [ -e "$bus" ] || continue
  n=$(basename "$bus" | sed 's/i2c-//')
  echo "  bus $n:"
  i2cdetect -y -r "$n" 2>/dev/null || echo "    (need sudo: sudo i2cdetect -y -r $n)"
done
echo
echo "Expected addresses: BH1750 light 0x23/0x5C, TCS34725 colour 0x29,"
echo "ADS1115 ADC 0x48. Anything else on the bus is unidentified."

section "8. USB devices (microphone, camera, wifi dongle)"
lsusb 2>/dev/null || echo "  lsusb not available"
echo
echo "audio capture devices:"
arecord -l 2>/dev/null || echo "  arecord not available (alsa-utils not installed)"

section "9. Network"
ip -brief addr 2>/dev/null || ifconfig -a 2>/dev/null | head -n 30
echo
echo "hostname: $(hostname)   mdns: $(hostname).local"

section "10. Quick verdict"
printf '%-28s %s\n' "TensorRT present:" "$(ls /usr/lib/aarch64-linux-gnu/libnvinfer.so* 2>/dev/null | head -n1 || echo NO)"
printf '%-28s %s\n' "camera device:" "$(ls /dev/video0 2>/dev/null || echo NO)"
printf '%-28s %s\n' "i2c bus 1:" "$(ls /dev/i2c-1 2>/dev/null || echo NO)"
printf '%-28s %s\n' "free RAM (MB):" "$(free -m | awk '/Mem:/{print $7}')"
printf '%-28s %s\n' "free disk (GB):" "$(df -BG / | awk 'NR==2{gsub("G","",$4); print $4}')"

hr
echo "Done. Paste this output into .opencode/company/ledger.md or the project notes."
