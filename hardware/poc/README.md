# SkinShield POC v1 - bench proof of concept on the Jetson Nano (parts in hand)

Date: 2026-12-29. Proof-of-concept build that wires the parts on the bench end to end:
**Jetson Nano** + **DHT11** + **MAX30100** + **DS18B20** + breadboard, jumpers, resistors and
capacitors, with the **college PC monitor** as the screen and the **Jetson's own 5 V 4 A
adapter** as the only power input. Every connection is in the 3D circuit
(`3d_circuit/index.html`), in the BOM (`BOM/SkinShield_POC_Build_of_Materials.xlsx`) and in
the Simulink models (`simulink/`).

STATUS 2026-12-29: **MATLAB R2026a verification PASSED - run_all_poc 35/35 checks** on
DESKTOP-CKOCKQL (3 .slx rebuilt, results + schematic PNG regenerated). 3D circuit validated
with Playwright (16 parts, 33 wires, 0 errors, no UI overlaps at 1366x768 / 1600x1000 /
1920x1080, 18 screenshots).

## 1. What the POC proves

| Reading (SkinShield list) | POC part in hand | Jetson Nano 40-pin pin | Measured (Simulink) |
|---|---|---|---|
| Room temperature + room humidity | DHT11 module (VCC col 6, DATA col 7, GND col 8) | pin 7 = GPIO9 (tegra-gpio line 216) | VDD 3.2994 V, 2.50 mA; DATA idle 3.2995 V |
| Skin temperature - lesion, perilesional, contralateral | DS18B20 (GND col 39, DQ col 40, VDD col 41) - one contact probe moved over the 3 spots | pin 11 = GPIO (tegra-gpio line 50) | VDD 3.2995 V, 1.50 mA; DQ idle 3.2995 V |
| Heart rate + SpO2 | MAX30100 module (VIN 25, GND 26, SCL 27, SDA 28; INT 29 nc) | pin 3 = I2C1 SDA, pin 5 = I2C1 SCL (`/dev/i2c-1`, addr 0x57) | VIN 3.2993 V, 5.00 mA avg; SDA/SCL idle 2.558 V; I2C rise 0.596 us |
| Body temperature | manual entry (your own thermometer) - no device part | - | data-path channel, valid from t = 1 s |
| UI display | college PC monitor (HDMI; own mains power) | HDMI port | 31 packets, 1 Hz, all in tolerance |
| Power | Jetson 5 V 4 A adapter -> DC barrel jack (J48 fitted) | pin 1 = 3V3 out, pin 6 = GND | 3V3 rail 3.2995 V at 9.31 mA |

Not in this POC (they stay in the full v5 handheld design): skin surface pH (EZO-pH board +
flat electrode), lesion image (IMX219 camera on CSI), dedicated 7-inch display. The parts
for those are not on the bench.

## 2. Parts (18 BOM items - see BOM/SkinShield_POC_Build_of_Materials.xlsx)

Jetson Nano Dev Kit (JETSON) · 5 V 4 A adapter (PS5V) · college PC monitor (MON) · mains
socket (SOCKET, reference) · breadboard 830 (BB) · DHT11 module · MAX30100 module · DS18B20
· R_DHT 10 k · R_SDA 4.7 k · R_SCL 4.7 k · R_DQ 4.7 k (1/2 W OK) · C1 100 uF electrolytic ·
C2, C3, C4 47 uF electrolytic (as built; 100 nF nominal, 4.7-47 uF electrolytic or
10 nF-1 uF ceramic are equivalent) · HDMI cable (W_HDMI) · jumper wires, M-M, 30 pieces
(W_JUMPERS).

### 2.1 Substitutions - if you don't have the exact part (wiring does NOT change)

- **Resistors are 1/2 W instead of 1/4 W: use them as they are.** Only the resistance value
  matters (4.7 k and 10 k); wattage does not. The worst case here is 3.3 V across 4.7 k =
  **2.3 mW**, i.e. about 0.5 % of a 0.5 W rating. The 1/2 W body is a little bigger
  (about 9-10 mm long): bend the leads so leg 1 goes into the signal column (row D) and
  leg 2 into the + rail hole as in section 3 - same columns, same rows.
- **No 100 nF capacitors (C2, C3, C4)? - as built with 47 uF electrolytics.** They are only
  rail decoupling, so the value is not critical - any ONE of these is a direct substitute
  (same two holes, across the rails):
  - any non-polarised capacitor from **10 nF to 1 uF** (ceramic disc / MLCC), voltage rating
    6.3 V or more (common 16-50 V parts are fine). Read the 3-digit code: 103 = 10 nF,
    223 = 22 nF, 473 = 47 nF, **104 = 100 nF**, 224 = 220 nF, 474 = 470 nF, 105 = 1 uF;
  - or a small electrolytic **1 uF to 47 uF, 6.3 V or more** (polarity: + to the + rail,
    - to the - rail);
  - or simply **omit C2-C4**: they are optional decoupling - the MAX30100 module, the DHT11
    module and the Jetson 3V3 rail already have their own capacitors, and on short breadboard
    jumpers the POC works without them (measured rail droop for the 50 mA LED pulse is
    5 mV even with no bulk cap at all).
- **No 100 uF for C1?** Any electrolytic **47 uF to 470 uF, 6.3 V or more** works (+ leg to
  the + rail, striped - leg to the - rail). Or omit it: the 3V3 rail droop during a 50 mA
  MAX30100 LED pulse is 5 mV from the 0.05 + 0.05 ohm source/return path alone, so the
  POC still passes its checks - fit a cap if you see noisy MAX30100 readings.
- **Bench stock (as built): 47 uF, 100 uF, 470 uF, 1000 uF, 10 mF, 4.7 mF electrolytics -
  there is NO 10 uF and no ceramic parts.** Pick: **C1 = 100 uF** (col 50); **C2 = 47 uF**
  (col 34); **C3 = 47 uF** (col 10); **C4 = 47 uF** (col 45). The 470 uF can is a spare for
  C1; the 1000 uF, 10 mF and 4.7 mF cans stay in the box (unnecessary bulk). 47 uF is the
  top of the 4.7-47 uF electrolytic range that works at C2-C4. All electrolytics are
  polarised: **+ leg (longer lead, side opposite the stripe) to the + rail (3V3)**,
  striped / shorter leg to the - rail (GND). The rails are 2.54 mm apart, so bend the legs
  to fit.
- **If a resistor value is missing**: R_DHT (DHT11 DATA) anything 4.7 k - 47 k (many DHT11
  modules already carry a 10 k on board); R_SDA / R_SCL (I2C, 100 kHz) 2.2 k - 5.6 k;
  R_DQ (1-Wire) 1 k - 10 k. 4.7 k nominal for all four is fine too - a 4.7 k for R_DHT in
  parallel with a 10 k on the module gives 3.2 k, still valid.

## 3. Wiring guide (follow in this order)

Safety first: the Jetson 40-pin header is **3.3 V logic and NOT 5 V tolerant** - never feed
5 V into pins 3, 5, 7 or 11. The sensors are powered from pin 1 (3.3 V), not from 5 V.
Make all jumper connections with the Jetson **powered off and unplugged**. The monitor
keeps its own mains cord; unplug the college PC video cable from the monitor first.

Header orientation: pin 1 is the 3.3 V pin at the corner of the 40-pin header marked with a
white dot / square pad on the carrier board; odd pins (1, 3, 5, ...) run along one row and
even pins (2, 4, 6, ...) along the other. Count from pin 1 - do not guess.

### 3.0 The 4 pull-up resistors - one rule for all four

![resistor placement](resistor_placement.png)

*(picture: `resistor_placement.png` - breadboard anatomy, a worked example with R_DHT, and
the table below)*

A pull-up resistor connects a **signal column** to the **+ rail (3V3)**. Every one of the
four resistors follows the same rule:

> **Leg 1** -> any free hole in the **same column strip as the sensor's data leg** (rows
> A-E of that column; the guide uses **row D**, the sensor leg is in row E of the same
> column). **Leg 2** -> any free hole of the **+ rail** (the red-line strip; the column in
> the table is just a tidy spot next to the resistor). A resistor has **no polarity** -
> either leg can go either way. **No wire from the resistor to the sensor is needed**: the
> 5 holes of a column strip are already joined inside the breadboard, and the whole rail
> strip is one net.

| Resistor | Value (colour bands) | Sensor data leg it pulls up (row E) | **Leg 1 -> same column strip (use row D)** | **Leg 2 -> + rail hole** |
|---|---|---|---|---|
| **R_DHT** | 10 kΩ (brown-black-orange-gold) | DHT11 **DATA** - col 7 (row E) | **col 7, row D** | **+ rail col 9** |
| **R_SDA** | 4.7 kΩ (yellow-violet-red-gold) | MAX30100 **SDA** - col 28 (row E) | **col 28, row D** | **+ rail col 30** |
| **R_SCL** | 4.7 kΩ (yellow-violet-red-gold) | MAX30100 **SCL** - col 27 (row E) | **col 27, row D** | **+ rail col 32** |
| **R_DQ** | 4.7 kΩ (yellow-violet-red-gold) | DS18B20 **DQ** - col 40 (row E) | **col 40, row D** | **+ rail col 43** |

- Columns count 1 ... 63 from the **left end** of the breadboard (same numbering as the 3D
  scene: click the breadboard or any resistor there, or press the **Pull-ups** view).
- 1/2 W resistors: body is about 9-10 mm long - bend the long legs down; the body sits
  above the board. Do **not** put both legs in the same column strip (that shorts the
  resistor), leg 2 into a column strip (must be the + rail), or leg 1 into the - rail.
- In the 3D, click a resistor: the panel's **Legs** line reads e.g. `col 7 row D → + rail
  col 9` and the pin table shows `1 DHT_DATA → DHT11.DATA` and `2 V3V3 → BB.P9`.

### 3.1 Breadboard rails (top of the board)

- Breadboard top **+ rail** (red line) = 3V3. Top **- rail** (blue line) = GND.
- Jumper: Jetson **pin 1 (3V3)** -> **+ rail hole column 3** (red wire).
- Jumper: Jetson **pin 6 (GND)** -> **- rail hole column 3** (black/grey wire).
- Rail bridge jumpers: **+ rail col 31 -> col 33** and **- rail col 31 -> col 33** (needed on
  boards whose rails are split in the middle; harmless on continuous rails).

### 3.2 DHT11 module (columns 6, 7, 8 - row E)

Legs (row E): **VCC -> col 6**, **DATA -> col 7**, **GND -> col 8**.
- Jumper: VCC (col 6 strip, row A) -> **+ rail col 6**.
- Jumper: GND (col 8 strip) -> **- rail col 8**.
- Jumper: Jetson **pin 7** -> **col 7 row A** (DHT11 DATA strip).
- **R_DHT 10 k** (1/2 W is fine): leg 1 -> **col 7 row D**; leg 2 -> **+ rail col 9**.
- **C3 47 uF electrolytic** (4.7-47 uF electrolytic / 10 nF-1 uF ceramic are equivalent):
  + leg (longer lead) -> **+ rail col 10**; - leg (striped side) -> **- rail col 10**.

### 3.3 MAX30100 module (columns 25-29 - row E)

Legs (row E): **VIN -> col 25**, **GND -> col 26**, **SCL -> col 27**, **SDA -> col 28**,
**INT -> col 29 (leave unconnected)**.
- Jumper: VIN (col 25 strip) -> **+ rail col 25**.
- Jumper: GND (col 26 strip) -> **- rail col 26**.
- Jumper: Jetson **pin 3 (I2C1 SDA)** -> **col 28 row A** (MAX30100 SDA strip).
- Jumper: Jetson **pin 5 (I2C1 SCL)** -> **col 27 row A** (MAX30100 SCL strip).
- MAX30100 extra pins: **INT, IRD, RD -> leave all three unconnected** (INT = interrupt
  output, not used - the app polls the FIFO; IRD / RD = IR / red LED driver pins - the
  on-board LEDs are already wired; some silkscreens print them so small they read like
  "IRO" / "AO"). Do not connect them to 3V3 or GND.
- **R_SDA 4.7 k** (1/2 W is fine): leg 1 -> **col 28 row D**; leg 2 -> **+ rail col 30**.
- **R_SCL 4.7 k** (1/2 W is fine): leg 1 -> **col 27 row D**; leg 2 -> **+ rail col 32**.
- **C2 47 uF electrolytic** (4.7-47 uF electrolytic / 10 nF-1 uF ceramic are equivalent):
  + leg (longer lead) -> **+ rail col 34**; - leg (striped side) -> **- rail col 34**.

### 3.4 DS18B20 (columns 39, 40, 41 - row E)

Legs (row E, TO-92 flat side facing you, legs down: 1 GND, 2 DQ, 3 VDD - or the waterproof
probe: black GND, yellow DQ, red VDD): **GND -> col 39**, **DQ -> col 40**, **VDD -> col 41**.
- Jumper: GND (col 39 strip) -> **- rail col 39**.
- Jumper: VDD (col 41 strip) -> **+ rail col 41**.
- Jumper: Jetson **pin 11** -> **col 40 row A** (DS18B20 DQ strip).
- **R_DQ 4.7 k** (1/2 W is fine): leg 1 -> **col 40 row D**; leg 2 -> **+ rail col 43**.
- **C4 47 uF electrolytic** (4.7-47 uF electrolytic / 10 nF-1 uF ceramic are equivalent):
  + leg (longer lead) -> **+ rail col 45**; - leg (striped side) -> **- rail col 45**.

### 3.5 Bulk capacitor and power

- **C1 100 uF / 10 V** (or any 47-470 uF electrolytic): **+ leg -> + rail col 50**,
  **- leg (striped side) -> - rail col 50**; optional - see 2.1.
- 5 V 4 A adapter barrel plug -> Jetson **DC barrel jack**, with the **J48 jumper fitted**
  (barrel jack selected; do not also connect micro-USB power).

### 3.6 Display

- HDMI cable: Jetson **HDMI** -> college PC monitor HDMI input. Monitor mains cord stays in
  the wall socket.

All 33 wires with exact from/to pin names: BOM sheet **Wire List** and
`simulink/data/port_map.csv`.

## 4. Bring-up checks (after wiring, power off first)

1. Visual: + rail to GND must NOT be a short. C1 polarity: striped leg to the - rail.
2. Power on the Jetson (adapter). Measure with a multimeter if available: **3V3 rail ~3.3 V**
   (pin 1), **SDA/SCL idle ~2.5-3.3 V**, **DHT_DATA and DQ idle ~3.3 V**.
3. I2C: `sudo i2cdetect -y -r 1` -> the MAX30100 answers at **0x57** (if `i2cdetect` is
   missing: `sudo apt install i2c-tools`).
4. DHT11: data on GPIO9 (Jetson pin 7) - sysfs gpio **216** / Jetson.GPIO BCM 4.
5. DS18B20: 1-Wire data on pin 11 (tegra-gpio line 50) - the software needs a real 1-Wire
   master on the Jetson Nano (see section 7 and `jetson/README.md` section 6: UART route
   via pins 8 + 10 with pydigitemp, or a kernel w1-gpio overlay).
6. Monitor: shows the Jetson desktop / POC UI on the college PC monitor. Then run the
   bring-up software (section 7).

If the MAX30100 does not answer: check SDA/SCL are not swapped (pin 3 = SDA, pin 5 = SCL),
VIN/GND on cols 25/26 and the module LED. On GY-MAX30100 boards the on-board SDA/SCL
pull-ups go to the module's 1.8 V rail; the external R_SDA / R_SCL 4.7 k to 3V3 in this
build keep the idle level at 2.56 V (>= 2.31 V Jetson VIH) - do not omit them.

## 5. Measured results (MATLAB R2026a Update 3, DESKTOP-CKOCKQL, 2026-12-29 10:46)

`matlab -batch "run_all_poc; snap_poc_model"` -> **RUN_ALL_POC_OK 35/35 checks passed**.

- 3V3 rail V3V3 (Jetson pin 1): **3.2995 V, 9.313 mA** total - design budget 50 mA.
  DHT11 VDD 3.2994 V / 2.500 mA; MAX30100 VIN 3.2993 V / 4.999 mA avg; DS18B20 VDD
  3.2995 V / 1.500 mA; pull-ups 0.316 mA (SDA 0.158 + SCL 0.158).
- Idle highs: SDA 2.558 V, SCL 2.558 V (>= 2.31 V Jetson VIH) - worst case with the
  GY-MAX30100 1.8 V internal pull-ups; DHT_DATA 3.2995 V; DQ 3.2995 V.
- GND rail shift (pin 6 return) 0.466 mV; 50 mA MAX30100 LED pulse droop 5.00 mV;
  I2C pull-up low sink 0.702 mA (<= 3 mA IOL).
- I2C rise time (4.7 k, 150 pF): **0.596 us** <= 1.0 us (100 kHz Standard-mode). 400 kHz
  Fast-mode (0.3 us) is NOT met -> run the bus at **100 kHz**.
- 1 s cycle: DS18B20 750 ms + DHT11 read 25 ms + FIFO read 2 ms = 777 ms; I2C load for
  MAX30100 FIFO streaming (100 sps, poll 10 Hz) 3.78 % of the 100 kHz bus.
- Data path: 31 packets (1 Hz, 30 s, baseline -> cellulitis); max errors roomT 1 C,
  RH 1 %, bodyT 0.1 C, skin T 0.14-0.18 C, dT 0.26-0.31 C, HR 2 bpm, SpO2 1 %;
  all packets valid (allOk=1) from t >= 2 s; delta fields exact.

## 6. Files

```
POC_SPEC.md                      design spec: pin map, wire list, breadboard placement, model
README.md                        this file (wiring guide + measured results)
resistor_placement.png           annotated diagram: how to plug the 4 pull-up resistors (rule + table)
BOM/SkinShield_POC_Build_of_Materials.xlsx   18 BOM items + Readings, Power Budget, Jetson 40-pin, Wire List, Circuit Map, Substitutions
3d_circuit/index.html            interactive 3D reference circuit (16 parts, 33 wires, measured-values card; "Pull-ups" view)
3d_circuit/src/main.js           three.js scene
3d_circuit/screenshots/          23 Playwright screenshots (incl. pullups.png and r_dht / r_sda / r_scl / r_dq close-ups)
simulink/scripts/                build_poc_circuit_model.m, build_poc_i2c_model.m, build_poc_datapath_model.m, run_all_poc.m, snap_poc_model.m
simulink/results/                results.json, summary.md, 4 figures, model_poc_circuit.png
simulink/data/                   port_map.csv, sensor_specs.csv
simulink/docs/MODEL_SPEC.md      POC model specification (architecture, values, measured results, limits)
simulink/SkinShield_POC_*.slx    the 3 models rebuilt by the run
jetson/README.md                 bring-up software guide (install, i2cdetect, selftest, autopilot, dashboard, DS18B20)
jetson/poc_app.py                live dashboard app (http://127.0.0.1:8080; --demo mode works anywhere; auto-retries sensors)
jetson/selftest.py               sensor selftest - scans all I2C buses for 0x57 and all GPIOs for the DHT11
jetson/autopilot.py              auto-detect the sensor bus/pin, then start the dashboard on them
jetson/diag.py                   diagnostic report (i2cdetect scan, PART_ID, pin levels, errors)
jetson/start_poc.sh              runs autopilot.py + Chromium kiosk on the HDMI monitor
jetson/skinlib/                  max30100.py, max30102.py (auto-selected by PART_ID), hr_spo2.py, dht11.py, ds18b20.py, sim.py
jetson/dashboard_demo.png        screenshot of the dashboard (demo mode)
```

## 7. Bring the POC to life (software on the Jetson Nano)

The bring-up software is in `jetson/` - full step-by-step in **`jetson/README.md`**.
Quick version (terminal on the Jetson):

1. Power the Jetson (5 V 4 A adapter, J48 fitted), HDMI cable to the college PC monitor ->
   the JetPack desktop appears on the monitor.
2. `sudo apt install -y i2c-tools python3-smbus` -> `sudo i2cdetect -y -r 1` must show
   **57** (the MAX30100).
3. Copy the `jetson/` folder to the Jetson; `cd jetson && sudo python3 selftest.py` ->
   MAX30100 PASS, DHT11 PASS (DS18B20: see the note below). The selftest scans every
   I2C bus for 0x57 and every 40-pin GPIO for the DHT11, so it also finds a sensor on a
   different bus/pin. If `i2cdetect -y -r 1` is all `--`, check the modules' own pin
   labels first: many GY-MAX30100 boards print `SDA` before `SCL` (swap the pin 3 / pin 5
   jumpers), and a DHT11 module printed `GND DATA VCC` is reverse-powered (DATA stuck low).
4. `sudo python3 autopilot.py` (or `sudo bash start_poc.sh` for the kiosk) auto-detects
   the bus/pin and opens the dashboard full-screen on the monitor:
   room T + humidity (DHT11), heart rate + SpO2 (MAX30100 - fingertip on the optical
   window for 10-15 s), skin temperature (DS18B20 + "Capture current skin T" buttons for
   lesion / perilesional / contralateral), manual body-temperature entry, live PPG wave.
   If a sensor is missing the app stays up and keeps re-trying every few seconds.
5. No hardware at hand? `python3 poc_app.py --demo` shows the same dashboard with
   simulated sensors on any PC.

**DS18B20 on the Jetson Nano**: the Nano needs a real 1-Wire master - user-space GPIO
bit-bang cannot meet 1-Wire timing and JetPack 4.6 has no active w1-gpio driver. Follow
route A in `jetson/README.md` section 6: move DS18B20 **DQ from pin 11 to pins 8 (TXD) +
10 (RXD) joined** (R_DQ stays), disable nvgetty, `sudo pip3 install pydigitemp` -> the app
picks it up automatically. (Route B: kernel w1-gpio device-tree overlay.) DHT11 +
MAX30100 + the dashboard work without it.

## 8. Notes and limits

- DHT11 is a hobby-grade sensor (+-2 C, +-5 %RH, 1 C / 1 %RH resolution, 1 Hz) - good enough
  to prove room temperature / humidity acquisition, not a reference instrument.
- MAX30100 + the Jetson algorithm is a prototype optical HR/SpO2 path, not a certified
  oximeter. The red/IR LEDs pulse at up to 50 mA; the 3V3 rail droop during a 50 mA pulse
  is 5 mV (C1 100 uF covers it at the breadboard).
- DS18B20 is a contact thermometer (skin contact, flat side / probe tip): it measures skin
  surface temperature where it touches, one spot at a time (move it lesion -> perilesional
  -> contralateral).
- The 3D scene and the Simulink model use the same net names, wire IDs and breadboard
  columns (see port_map.csv). If the wiring changes, update port_map.csv, the BOM and
  `3d_circuit/src/main.js` together.
