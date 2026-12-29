@echo off
cd /d "%~dp0"
start "SkinShield POC 3D viewer" /min cmd /c "python -m http.server 8124 --bind 127.0.0.1"
timeout /t 1 /nobreak >nul
start "" "http://127.0.0.1:8124/index.html"
