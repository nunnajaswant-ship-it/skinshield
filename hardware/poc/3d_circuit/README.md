# SkinShield POC v1 - interactive 3D reference circuit (bench POC on the Jetson Nano)

Three.js visualisation of the POC wiring with the parts in hand - same netlist as
`../simulink/data/port_map.csv`, the BOM `../BOM/SkinShield_POC_Build_of_Materials.xlsx`
and `../README.md`. 16 parts, 33 wires. Every board, module, resistor, capacitor and wire
is a clickable 3D object.

## Run

```bat
cd D:\desktop\skin\IOT_SENSOR_SIMULATION\POC\3d_circuit
python -m http.server 8124 --bind 127.0.0.1
```
Then open <http://127.0.0.1:8124/index.html> in a browser, or double-click
`start_3d_viewer.bat`.

`three.js` r170 is vendored in `vendor/` - no internet connection is needed.
(ES modules require http://; opening index.html via file:// will not work.)

## Controls

- **Drag**: orbit  ·  **Scroll**: zoom  ·  **Right-drag**: pan  ·  **Click**: inspect
- Click a **part**: yellow outline + side panel with type badge, description, key specs and
  a pin table (pin -> net -> connects to). Connected wires stay bright, others dim.
- Click a **wire**: the wire and both endpoint parts are highlighted, animated dots flow
  from FROM -> TO, and the panel shows FROM / TO, net, measured value and wire type.
- **Esc** or the X clears the selection.
- Toolbar views: Overview, Power, DHT11, I²C MAX30100, DS18B20, **Pull-ups**, Jetson,
  Display; Labels toggle; **Measured values** opens the measured-values card (MATLAB run).
  The **Pull-ups** view frames all four pull-up resistors; click each resistor to see its
  "Legs" line (e.g. `col 7 row D -> + rail col 9`) and pin table.
- Labels: major parts always labelled; resistors/caps labelled when zoomed in or on
  hover/selection. Overlapping labels are auto-hidden.

## What is in the scene (16 parts, 33 wires)

| Part | What | Where on the breadboard |
|---|---|---|
| **JETSON** | Jetson Nano Dev Kit (carrier + module, 40-pin header J41, DC jack, HDMI, J48 jumper) | right of the breadboard |
| **PS5V** | 5 V 4 A adapter (barrel plug) | behind the Jetson |
| **MON** | college PC monitor (HDMI, own mains power) | right |
| **SOCKET** | mains socket for the monitor (230 V reference) | right front |
| **BB** | breadboard 830 (top + rail = 3V3, top - rail = GND; rail pins P## / N##) | centre |
| **DHT11** | room T/RH module: VCC col 6, DATA col 7, GND col 8 (row E) | cols 6-8 |
| **MAX30100** | HR + SpO2 module: VIN 25, GND 26, SCL 27, SDA 28, INT 29 (nc) (row E) | cols 25-29 |
| **DS18B20** | 1-Wire skin temperature: GND 39, DQ 40, VDD 41 (row E) | cols 39-41 |
| **R_DHT** | 10 k pull-up: col 7 row D -> + rail col 9 | cols 7-9 |
| **R_SDA** | 4.7 k pull-up: col 28 row D -> + rail col 30 | cols 28-30 |
| **R_SCL** | 4.7 k pull-up: col 27 row D -> + rail col 32 | cols 27-32 |
| **R_DQ** | 4.7 k pull-up: col 40 row D -> + rail col 43 | cols 40-43 |
| **C1** | 100 µF 10 V electrolytic across the rails, col 50 (+ to + rail, - to - rail) | col 50 |
| **C2** | 47 µF electrolytic (as built; 100 nF nominal) at MAX30100 VIN, col 34 | col 34 |
| **C3** | 47 µF electrolytic (as built) at DHT11 VCC, col 10 | col 10 |
| **C4** | 47 µF electrolytic (as built) at DS18B20 VDD, col 45 | col 45 |

Wires: 3 cable links (5 V adapter cord, HDMI cable, monitor mains cord) + 2 rail bridges
(cols 31-33) + 28 jumpers = **33**:
- 3V3 rail (red): pin 1 -> + rail col 3; DHT11 VCC -> col 6; MAX30100 VIN -> col 25;
  DS18B20 VDD -> col 41; R_DHT, R_SDA, R_SCL, R_DQ leg 2; C1/C2/C3/C4 + legs.
- GND rail (grey): pin 6 -> - rail col 3; DHT11 GND -> col 8; MAX30100 GND -> col 26;
  DS18B20 GND -> col 39; C1/C2/C3/C4 - legs.
- SDA (blue): pin 3 -> MAX30100 SDA (col 28) + R_SDA leg 1.
- SCL (green): pin 5 -> MAX30100 SCL (col 27) + R_SCL leg 1.
- DHT_DATA (cyan): pin 7 -> DHT11 DATA (col 7) + R_DHT leg 1.
- DQ (yellow): pin 11 -> DS18B20 DQ (col 40) + R_DQ leg 1.

## Measured values card (MATLAB R2026a, 35/35 checks, 2026-12-29 10:46)

3V3 rail 3.2995 V / 9.31 mA; DHT11 3.2994 V / 2.50 mA; MAX30100 3.2993 V / 5.00 mA avg;
DS18B20 3.2995 V / 1.50 mA; SDA/SCL idle 2.558 V (>= 2.31 V VIH); DHT_DATA/DQ idle
3.2995 V; GND rail shift 0.47 mV; 50 mA LED pulse droop 5.0 mV; I2C pull-up sink 0.70 mA;
I2C rise 0.596 µs (4.7 k, 150 pF); 1 s cycle 777 ms; I2C load 3.78 %; data path 31 packets
all in tolerance.

## Validation (Playwright, headless Chromium)

Test script (outside the deliverable): loads the page, waits for `__APP_READY`, checks
**16 parts / 33 wires**, 0 console errors / 0 page errors, opens part panels for BB, DHT11,
MAX30100, DS18B20, R_DHT, R_SDA, R_SCL, R_DQ, C1-C4, JETSON, PS5V, MON, SOCKET and wire
panels for W_PS5V_DC, W_HDMI, W_MON_MAINS, W_JET_3V3, W_JET_GND, W_RAIL_3V3, W_JET_DHT,
W_RDHT_D, W_RDHT_P, W_JET_SDA, W_JET_SCL, W_RSDA_1, W_RSDA_2, W_MAX_VIN, W_DS_VDD, W_JET_DS,
W_RDQ_1, W_RDQ_2, W_C1_P, W_C3_N; Labels toggle and views work; header/toolbar,
hint/status and legend/hint/status no overlap at 1366x768, 1600x1000 and 1920x1080;
verify card does not overlap the legend. 18 screenshots captured.

## Files

```
index.html            page, UI, CSS, import map
start_3d_viewer.bat   one-click local server + browser
src/main.js           three.js scene: geometry, pins, wires, labels, picking, panels
vendor/               three.module.js (r170) + OrbitControls.js
screenshots/          23 Playwright captures: overview, power, dht, i2c, ds, pullups, jetson,
                      media, max_selected, dht_selected, ds_selected, jetson_selected,
                      bb_selected, wire_3v3, wire_sda, wire_dq, wire_hdmi, wire_ps5v,
                      verify, r_dht, r_sda, r_scl, r_dq (resistor close-ups with panels)
```

## Limits

- Approximate, to-scale (1 unit = 1 cm) visual reference, not a manufacturing CAD model.
  Breadboard column numbers (1-63) are our mapping for the top rows/rails; row letters A-E
  are the top half (row E = the row nearest the centre channel where the module legs sit).
- The 3D shows the logical wiring; on the real breadboard a resistor leg, a jumper and a
  module leg that share a column strip (rows A-E) are connected through the strip - the
  wire panel states which column/strip each wire lands in.
- If the wiring changes, update `../simulink/data/port_map.csv`, `../BOM/` and
  `src/main.js` together.
