# SkinShield Sensor Interface Board - interactive 3D reference circuit (v5 handheld, single 19 V input)

Three.js visualisation of the FINAL handheld hardware circuit (same netlist as
`../simulink/data/port_map.csv`, the BOM `../BOM/SkinShield_Build_of_Materials.xlsx`
and the design spec `../simulink/docs/MODEL_SPEC.md`). Every board, chip, connector,
sensor and wire is a clickable 3D object.

## Run

```bat
cd D:\desktop\skin\IOT_SENSOR_SIMULATION\3d_circuit
python -m http.server 8123 --bind 127.0.0.1
```
Then open <http://127.0.0.1:8123/index.html> in a browser, or double-click
`start_3d_viewer.bat` (does both).

`three.js` r170 is vendored in `vendor/` - no internet connection is needed.
(ES modules require http://; opening index.html via file:// will not work.)

## Controls

- **Drag**: orbit  ·  **Scroll**: zoom  ·  **Right-drag**: pan  ·  **Click**: inspect
- Click a **part**: yellow outline + side panel with type badge, description, key
  specs and a pin table (pin -> net -> connected to). Connected wires stay bright,
  all other wires are dimmed.
- Click a **wire**: the wire and both endpoint parts are highlighted, animated dots
  flow from FROM -> TO, and the panel shows FROM / TO, net, measured value and wire type.
- **Esc** or the X clears the selection.
- Toolbar views: Overview, Power, I2C bus, Sensors, Jetson, **Camera/Display**;
  Labels toggle; **Measured values** opens the v5 measured values (MATLAB R2026a run
  2026-12-28, 49/49 checks).
- Labels: major parts always labelled; small passives are labelled when zoomed in
  (camera distance < 24) or on hover/selection. Overlapping labels are auto-hidden.

## Handheld v5 - ONE 19 V input, four small I2C sensors on the SIB

| Reading (SkinShield table) | Device component | Interface / connector | Power |
|---|---|---|---|
| Room temperature + room humidity | **SHT85** breakout (I2C 0x44) | J3 -> U2 TXS0108E -> Jetson I2C1 | V3V3_SENS (U1 LDO) 3.2999 V |
| Lesion / perilesional / contralateral skin temperature | **MLX90614 3 V medical** (I2C 0x5A), one non-contact sensor repositioned | J4 -> U2 -> Jetson I2C1 | V3V3_SENS 3.2999 V |
| Skin surface pH - lesion and normal skin | **EZO-pH** board (I2C 0x63, 16 x 28 mm) + **flat-surface pH electrode** (BNC, pen-size) | J5 -> U2 -> Jetson I2C1 | V3V3_SENS 3.2998 V, 5 mA |
| Heart rate + SpO2 | **MAX30102** breakout (I2C 0x57), fingertip/forehead on the optical window | J6 -> U2 -> Jetson I2C1 | V3V3_SENS 3.2993 V, 15 mA avg |
| Image (lesion photo) | **Raspberry Pi Camera v2** (IMX219, 8 MP) | 15->22-pin CSI ribbon -> Jetson J20 CAM0 | Jetson J20 3.3 V, 149.7 mA (0.26 A budget) |
| Body temperature | **manual entry** (user's own thermometer) - no device component, no wire | - | - |
| UI display | **7-inch 1024x600 HDMI monitor** (0.75x diagram scale) | Jetson J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter | SIB J8, DISP_5V 4.896 V @ 1.469 A measured |

Removed from v4: hydration (optional, by request), Corneometer CM 825 + MPA 2,
SevenExcellence bench pH meter + InLab electrode, USB-RS232 adapter, Nonin
WristOx2 3150 + BLE dongle, TMP117, MAX30205, Exergen 740, and the 12 V buck U4/J9.
The device is now all small boards: SIB + Jetson + 4 sensor boards + camera + display.

## Power: ONE 19 V input feeds the whole device (46 parts, 103 wires)

```
PS1 19 V 3.42 A (65 W) -> J1 19 V jack -> SW1 switch -> F1 PTC 3 A -> 19 V bus
   |-- D1 TVS SMBJ18A, C1 100 uF/35 V, C2 100 nF
   |-- J7 -> 19 V cable -> Jetson J16 DC jack     JET_19V  18.751 V @ 0.7895 A (15.2 W model)
   +-- U3 19 V -> 5 V buck 2.5 A (D24V22F5) -> V5_SYS 4.955 V @ 1.506 A
          |-- J8 -> 5 V lead -> display            DISP_5V  4.896 V @ 1.469 A (1.5 A model)
          |-- U1 AMS1117-3.3 LDO -> V3V3_SENS 3.3000 V @ 23.51 mA (worst 24.91 mA)
          |       +-- J3 SHT85 (1.5 mA) · J4 MLX90614 (2.0 mA) · J5 EZO-pH (5 mA) · J6 MAX30102 (15 mA)
          +-- R_LED 330 ohm + LED1
Jetson 40-pin: pin 1 3.3 V -> V3V3_JET (U2 VCCA logic reference only, 3.6 uA); pin 3 SDA1; pin 5 SCL1; pin 6 GND. Pin 2 5 V NOT used.
```

Measured values (MATLAB R2026a Update 3 run of run_all + snap_model on DESKTOP-CKOCKQL,
2026-12-28 10:04; 49/49 checks passed; see ../simulink/results/summary.md):
19 V single input 18.938 V @ 1.232 A (23.34 W); V19_BUS 18.790 V; Jetson J16 18.751 V @
0.7895 A; V5_SYS 4.9548 V @ 1.5062 A; display 4.8961 V @ 1.4688 A; V3V3_SENS 3.3000 V
(rail 23.51 mA, worst 24.91 mA); sensor pins 3.2999 / 3.2999 / 3.2998 / 3.2993 V; U1
dissipation 63.45 mW (38.90 pass + 24.55 quiescent); I2C idle 3.2992 V; rise 0.788 us;
CAM_3V3 3.2925 V @ 149.66 mA; U1 input 28.46 mA; LED 8.95 mA.

## What is in the scene (46 parts, 103 wires)

- **PS1** 19 V 65 W adapter (the single input) -> pink lead -> **J1**.
- **Jetson Orin Nano Dev Kit**: J16 DC jack, 40-pin header (pins 1/3/5/6 wired, pin 2
  not used), J8 DisplayPort 1.2 (DP++), USB-C (data only), RJ45, microSD, 4x USB-A
  (all free), J20 CAM0 / J21 CAM1 CSI.
- **CAM** IMX219 camera: cyan CSI ribbon -> J20 CAM0 (15-to-22-pin adapter) + orange
  CAM_3V3 feed; **DISP** 7 in HDMI monitor (violet DP->HDMI cable, 5 V from SIB J8).
- **SIB**: J1, SW1, F1, D1, C1, C2, U3 5 V buck + C3-C6, U1 3.3 V LDO + C7-C9,
  R_LED + LED1, U2 TXS0108E + C10/C11, Rpu_SDA_A/SCL_A/SDA_B/SCL_B (4.7 k),
  Rs_SDA/Rs_SCL (33 ohm), D2/D3 ESD, J2 4-pin harness header, J3-J6 sensor
  connectors, J7 (19 V out) + J8 (5 V out), GND star point.
- **Sensor boards** (each a small 4-pin breakout on J3-J6): SHT85, MLX90614, EZO-pH
  (with BNC socket) + **PH_PROBE** flat-surface pH electrode (white pen, pink coax
  lead to the EZO-pH BNC), MAX30102 (red/IR optical window).
- **Wires**: 103 - 19 V chain and bus, 5 V rail, display leads, V3V3_SENS fan-out,
  I2C bus, 26 GND returns, 4 harness wires, camera ribbon/3V3, DP cable, pH coax,
  16 sensor cable wires.

## Wiring checklist for the real device (build order)

1. **SIB power**: PS1 barrel into **J1**; SW1 OFF; **J7** -> 19 V cable -> Jetson
   **J16**; **J8** -> 5 V lead -> display power input.
2. **J2 harness** (4 wires): `3V3` -> Jetson **pin 1** (logic reference only); `SDA1` ->
   **pin 3**; `SCL1` -> **pin 5**; `GND` -> **pin 6**. Do NOT wire pin 2 5 V.
3. **Sensors** (4-pin: VDD, SDA, SCL, GND): J3 -> SHT85; J4 -> MLX90614 3 V medical;
   J5 -> EZO-pH board (plug the flat-surface electrode into its BNC); J6 -> MAX30102.
   I2C addresses 0x44 / 0x5A / 0x63 / 0x57 - no conflict.
4. **Camera**: 15-pin FFC -> 15-to-22-pin CSI adapter ribbon -> Jetson **J20 CAM0**
   (J21 free); enable CAM0 with `jetson-io.py` if it does not probe.
5. **Display video**: Jetson **J8 DisplayPort** -> DP-to-HDMI adapter cable -> monitor HDMI.
6. **Use**: pH electrode flat face on lesion, then on normal skin (rinse in between);
   fingertip (or forehead) on the MAX30102 window for HR/SpO2; body temperature
   entered manually; switch **SW1 ON** (LED1 = 5 V rail up).

## Files

```
index.html            page, UI, CSS, import map
start_3d_viewer.bat   one-click local server + browser
src/main.js           three.js scene: geometry, pins, wires, labels, picking, panels
vendor/               three.module.js (r170) + OrbitControls.js
screenshots/          17 Playwright captures: overview, power, i2c_bus, sensors, jetson,
                      camera_display, u2_selected, wire_selected, cam_selected, disp_selected,
                      ph_selected, spo2_selected, probe_selected, wire_19v, wire_dp, wire_ph, verify
```

## Validation (Playwright, headless Chromium)

Test script (outside the deliverable): loads the page, waits for `__APP_READY`, checks
**46 parts / 103 wires**, 0 console errors, no missing-pin warnings, opens part panels
for PH, SPO2, PH_PROBE, SHT85, MLX90614, U3, U1, J5, J6, J2, J7, J8, DISP, CAM, JETSON,
PS1 and wire panels for W_PS1_J1, W_J1_SW1, W_SW1_F1, W_F1_U3, W_J7_JET_DC, W_U3_J8,
W_J8_DISP_5V, W_U1_J5_VDD, W_PH_BNC, W_CABLE_PH_VDD, W_CABLE_SPO2_SDA, W_HARNESS_3V3,
W_DP_HDMI, W_RS_SDA_D2; Labels toggle and views work; header/toolbar no overlap at
1366x768 and 1920x1080.

## Limits

- Approximate, to-scale (1 unit = 1 cm) visual reference, not a manufacturing CAD model.
  Diagram scales: 7 in display 0.75x, electrodes/probes roughly 1:1.
- MAX30102 is a raw optical front end (red/IR PPG): the Jetson computes HR and SpO2; it
  is a prototype/research sensor, not a certified medical oximeter.
- EZO-pH + flat-surface electrode: one electrode is used sequentially for lesion and
  normal skin; calibration with pH 4.01 / 7.00 buffers; temperature compensation from
  the MLX90614 skin temperature.
- C1-C11 decoupling capacitors, D1/D2/D3 leakage and F1 cold resistance are documented
  but not in the DC operating-point model.
- If the wiring changes, update `../simulink/data/port_map.csv`, `../BOM/` and `src/main.js` together.
