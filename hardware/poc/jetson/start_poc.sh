#!/bin/bash
# SkinShield POC v1 - start the live dashboard and show it on the HDMI monitor
# (college PC monitor).
#   sudo bash start_poc.sh            hardware mode (Jetson sensors), port 8080
#   bash start_poc.sh --demo          simulated sensors (no hardware, no sudo)
cd "$(dirname "$0")" || exit 1
python3 poc_app.py --port 8080 "$@" &
APP=$!
sleep 2
URL="http://127.0.0.1:8080"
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
wait $APP
