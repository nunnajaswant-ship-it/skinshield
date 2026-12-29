#!/bin/bash
# SkinShield POC v1 - auto-detect the sensors, start the live dashboard and show it
# on the HDMI monitor (college PC monitor).
#   sudo bash start_poc.sh            hardware mode: auto-detect sensors, port 8080
#   bash start_poc.sh --demo          simulated sensors (no hardware, no sudo)
#   sudo bash start_poc.sh --detect-only   scan the sensors and exit
cd "$(dirname "$0")" || exit 1
DEMO=0
for a in "$@"; do
  if [ "$a" = "--demo" ]; then
    DEMO=1
  fi
done
if [ "$(id -u)" -ne 0 ] && [ "$DEMO" -eq 0 ]; then
  exec sudo bash "$0" "$@"
fi
for a in "$@"; do
  if [ "$a" = "--detect-only" ]; then
    exec python3 autopilot.py "$@"
  fi
done
PORT=8080
python3 autopilot.py --port "$PORT" "$@" &
APP=$!
URL="http://127.0.0.1:$PORT"
READY=0
for _ in $(seq 1 160); do
  if ! kill -0 "$APP" 2>/dev/null; then
    break
  fi
  if (echo > /dev/tcp/127.0.0.1/"$PORT") >/dev/null 2>&1; then
    READY=1
    break
  fi
  sleep 0.5
done
if [ "$READY" -ne 1 ]; then
  echo "STATUS: dashboard did not start - read the messages above."
  wait "$APP"
  exit 1
fi
if [ "$(id -u)" -eq 0 ]; then
  # running as root: launch Chromium as the desktop user so it can use the display
  USER_NAME="${SUDO_USER:-$(logname 2>/dev/null || echo '')}"
  if [ -n "$USER_NAME" ] && command -v chromium-browser >/dev/null 2>&1; then
    sudo -u "$USER_NAME" DISPLAY="${DISPLAY:-:0}" chromium-browser --kiosk --noerrdialogs --disable-infobars "$URL" >/dev/null 2>&1 &
  else
    echo "Open $URL in Chromium on the Jetson desktop"
  fi
elif command -v chromium-browser >/dev/null 2>&1; then
  chromium-browser --kiosk --noerrdialogs --disable-infobars "$URL" >/dev/null 2>&1 &
else
  echo "Open $URL in a browser on the Jetson desktop"
fi
wait "$APP"
