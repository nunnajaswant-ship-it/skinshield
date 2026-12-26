# SkinShield Sensor Interface Board - interactive 3D reference circuit (v4: single 19 V input, all readings)

Three.js visualisation of the FINAL hardware circuit (same netlist as
`../simulink/data/port_map.csv`, the BOM at `../BOM/SkinShield_Build_of_Materials.xlsx`
and the design spec `../simulink/docs/MODEL_SPEC.md`). Use it as the visual reference
when wiring the real device: every board, chip, connector, instrument and wire is a
clickable 3D object.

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
  specs and a pin table (pin -> net -> connected to). Its connected wires stay bright,
  all other wires are dimmed.
- Click a **wire**: the wire and both endpoint parts are highlighted, animated dots
  flow from FROM -> TO, and the panel shows FROM / TO, net, design value and wire type.
  The BLE wireless link is drawn as a translucent teal arc (no cable).
- **Esc** or the X clears the selection.
- Toolbar views: Overview, Power, I2C bus, Sensors, Jetson, **Camera/Display**, **USB**;
  Labels toggle; **Design values** opens the v4 design values and the pending Simulink note.
- Labels: major parts always labelled; small passives are labelled when zoomed in
  (camera distance < 24) or on hover/selection. Overlapping labels are auto-hidden.

## ONE 19 V input feeds everything

**PS1** (19 V 3.42 A, 65 W adapter) -> **J1** 19 V barrel jack -> **SW1** master switch ->
**F1** PTC 3 A -> 19 V bus (`V19_BUS`):

| Branch | Converter | Rail | Load (design) |
|---|---|---|---|
| **J7** -> 19 V cable -> Jetson **J16** DC jack | - | `JET_19V` 18.744 V @ 0.789 A | Jetson board load 0.8 A / 15.2 W (model); the Jetson then feeds camera J20, 4 USB-A ports |
| **U3** 19 V -> 5 V buck 2.5 A (Pololu D24V22F5) | `V5_SYS` 4.955 V @ 1.486 A | **J8** -> display `DISP_5V` 4.897 V @ 1.469 A; **U1** LDO -> `V3V3_SENS` | 7 in display 1.5 A model; SHT85 + MLX90614 3.504 mA; LED 9 mA |
| **U4** 19 V -> 12 V buck 2.3 A (Pololu D36V28F12) | `V12_SYS` 11.975 V @ 0.828 A | **J9** -> SevenExcellence 12 V IN `V12_PH` 11.917 V @ 0.828 A | pH meter 10 W (9.86 W) |

Total single-input current 1.804 A at 19 V = 34.3 W (65 W adapter, 53 %). Input chain:
J1 0.05 ohm, SW1 0.02 ohm, F1 0.05 ohm, D1 TVS SMBJ18A, C1 100 uF/35 V, C2 100 nF. Total
wires: 105.

## What is in the scene (53 parts, 105 wires)

### Compute, power source, camera, display
- **PS1** 19 V adapter (the single input) -> pink lead -> **J1**.
- **Jetson Orin Nano Dev Kit**: J16 DC jack, 40-pin header (only pin 1 3.3 V ref, pin 3
  SDA1, pin 5 SCL1, pin 6 GND are wired - pin 2 5 V is NOT used), J8 DisplayPort 1.2
  (DP++), USB-C (data only), RJ45, microSD, 4x USB-A 3.2 Gen2, J20 CAM0 / J21 CAM1 CSI.
- **CAM** Raspberry Pi Camera Module v2 (IMX219 8 MP): cyan CSI ribbon -> J20 CAM0
  (15-pin -> 22-pin adapter cable) + orange `CAM_3V3` (3.2925 V @ 149.7 mA, 0.26 A budget).
- **DISP** 7 in 1024x600 HDMI monitor (0.75x diagram scale): violet DisplayPort ->
  HDMI adapter cable from J8; powered from SIB J8 (`DISP_5V`, 5 V buck, 4.897 V @
  1.469 A) - no adapter of its own.

### Sensor Interface Board (SIB) - single input distribution + I2C
- **J1** 19 V jack, **SW1** switch, **F1** PTC 3 A, **D1** TVS SMBJ18A, **C1** 100 uF/35 V,
  **C2** 100 nF; **J7** 19 V out, **J8** 5 V out, **J9** 12 V out (2-pin each).
- **U3** 5 V buck + **C3** 10 uF/35 V, **C4** 100 nF (in), **C5** 22 uF/16 V, **C6** 100 nF (out);
  **U4** 12 V buck + **C7** 10 uF/35 V, **C8** 100 nF (in), **C9** 22 uF/16 V (out).
- **U1** AMS1117-3.3 LDO -> `V3V3_SENS` + **C10** 10 uF, **C11** 100 nF (in), **C12** 22 uF (out).
- **R_LED** 330 ohm + **LED1** green 5 V power LED.
- **J2** 4-pin harness header (3V3, SDA1, SCL1, GND) to Jetson 40-pin pins 1/3/5/6.
- **U2** TXS0108E I2C level translator / bus buffer + **C13**, **C14** 100 nF.
- **Rpu_SDA_A / Rpu_SCL_A**, **Rpu_SDA_B / Rpu_SCL_B** (4.7 k), **Rs_SDA / Rs_SCL** (33 ohm),
  **D2 / D3** ESD diodes.
- **J3** -> SHT85 connector, **J4** -> MLX90614 connector (4-pin, 0.05 ohm contacts),
  **GND** star point.
- **SHT85** (room temperature + humidity, I2C 0x44) and **MLX90614** 3 V medical
  (lesion / perilesional / contralateral skin temperature, I2C 0x5A) breakout boards.

### Instruments for the remaining readings
- **MPA2** Courage + Khazaka Multi Probe Adapter on **Jetson USB-A port 1** (stack A):
  USB-powered (4.9875 V, 249.4 mA design) base for the **CORNEOMETER** CM 825 skin
  hydration probe (capacitance, 0-120 a.u., optional/secondary; CM 825 plugs into the
  MPA2 socket; MPA CTplus software is Windows-only -> optional/manual channel on Linux).
- **PHMETER** Mettler Toledo SevenExcellence pH meter (0.55x diagram scale) powered from
  **SIB J9 12 V** (`V12_PH`, 11.917 V @ 0.828 A = 9.86 W) - no own wall adapter;
  **PH_ELECTRODE** InLab Surface Pro-ISM flat-surface ISM electrode on its input; RS232
  Data port -> **USBSERIAL** (USB-RS232 adapter) -> **Jetson USB-A port 2** (stack A,
  30 mA design). pH readings: lesion then normal reference skin.
- **WRISTOX** Nonin WristOx2 3150 BLE wrist pulse oximeter (HR + SpO2; 2x AAA, 8000SM-WO2
  sensor) -> teal translucent **BLE** arc -> **BLEDONGLE** on **Jetson USB-A port 3**
  (stack B, 30 mA design) via a short USB-A extension lead; port 4 spare.
- **Body temperature** is a manual entry (user's own thermometer) - no device component
  and no wire in this circuit, so it is deliberately not in the BOM.

## Reading -> device component

| Reading | Device component | Link |
|---|---|---|
| Room temperature + room humidity | SHT85 | J3 -> I2C1 (0x44) |
| Lesion / perilesional / contralateral skin temperature | MLX90614 3 V medical | J4 -> I2C1 (0x5A) |
| Body temperature | manual entry (no component) | - |
| Skin hydration (optional/secondary) | Corneometer CM 825 probe + MPA 2 | MPA 2 -> Jetson USB-A port 1 |
| Skin surface pH - lesion and normal skin | InLab Surface Pro-ISM + SevenExcellence | 12 V from SIB J9; RS232 -> USB-RS232 -> port 2 |
| Heart rate + SpO2 | Nonin WristOx2 3150 BLE + BLE dongle | BLE -> dongle -> port 3 |
| Image (lesion photo) | Raspberry Pi Camera Module v2 (IMX219) | CSI ribbon -> J20 CAM0 |
| UI display | 7 in 1024x600 HDMI monitor | J8 DP++ -> DP-to-HDMI; 5 V from SIB J8 |

## Wiring checklist for the real device (build order)

1. **SIB power chain**: PS1 barrel into **J1**; SW1 OFF; **F1** 3 A fitted; **J7** ->
   19 V cable -> Jetson **J16**; **J8** -> 5 V lead -> display power; **J9** -> 12 V lead ->
   SevenExcellence **12 V DC IN**.
2. **J2 harness** (4 wires): SIB `3V3` -> Jetson **pin 1** (logic reference only);
   `SDA1` -> **pin 3**; `SCL1` -> **pin 5**; `GND` -> **pin 6**. Do NOT wire pin 2 5 V.
3. **I2C sensors**: J3 -> SHT85, J4 -> MLX90614 3 V medical (4-wire: VDD, SDA, SCL, GND).
4. **Camera**: 15-pin FFC -> 15-to-22-pin CSI adapter ribbon -> Jetson **J20 CAM0**
   (J21 free). Enable CAM0 with `jetson-io.py` if it does not probe.
5. **Display video**: Jetson **J8 DisplayPort** -> DP-to-HDMI adapter cable -> monitor HDMI.
6. **USB instruments** (0.5 A per stacked connector):
   - Port 1 (stack A): MPA 2 (USB-B cable); plug the **Corneometer CM 825** into the MPA 2 socket.
   - Port 2 (stack A): USB-RS232 adapter; DB9 to SevenExcellence **RS232 Data** (9600 8E1);
     InLab Surface Pro-ISM electrode to the meter's ISM input.
   - Port 3 (stack B): USB extension lead -> **BLE dongle**; pair the **Nonin WristOx2 3150**.
   - Port 4: spare.
7. Switch **SW1 ON**: LED1 lights (= 5 V rail), the display powers, the Jetson boots from
   J16, the pH meter powers from J9. Check JET_19V ~18.74 V, V5_SYS ~4.96 V, V12_SYS ~11.98 V.

## Design values (nodal check of the v4 netlist; MATLAB run_all pending)

19 V single input 18.910 V @ 1.804 A (34.3 W); V19_BUS 18.784 V; Jetson J16 18.744 V @
0.789 A; V5_SYS 4.955 V @ 1.486 A; DISP_5V 4.897 V @ 1.469 A; V12_SYS 11.975 V @ 0.828 A;
V12_PH 11.917 V @ 0.828 A (9.86 W); V3V3_SENS 3.3000 V (3.504 mA load, 4.908 mA worst,
U1 5.8 mW); SHT85 VDD 3.2999 V; MLX90614 VDD 3.2999 V; I2C idle 3.299 V; rise time 0.788 us
(unchanged I2C bus model); CAM_3V3 3.2925 V @ 149.7 mA; USB-A port 1 4.9875 V @ 249.4 mA,
ports 2/3 4.9985 V @ 30.0 mA each; stack A 279.4 mA, stack B 30.0 mA.

The MATLAB `run_all` that regenerates `../simulink/results/` is pending (remote college-PC
tunnel offline as of 2026-12-26). The 3D value card, the BOM and the docs carry the same
design values and state this explicitly.

## Files

```
index.html            page, UI, CSS, import map
start_3d_viewer.bat   one-click local server + browser
src/main.js           three.js scene: geometry, pins, wires, labels, picking, panels
vendor/               three.module.js (r170) + OrbitControls.js
screenshots/          21 Playwright captures (see README validation list)
```

Screenshots: overview, power, i2c_bus, sensors, jetson, camera_display, usb_devices,
u2_selected, u3_selected, wire_selected, cam_selected, disp_selected, phmeter_selected,
mpa_selected, wristox_selected, wire_19v, wire_12v, wire_12v_sel, wire_dp, wire_ble, verify.

## Validation (Playwright, headless Chromium)

Test script (outside the deliverable): loads the page, waits for `__APP_READY`, checks
**53 parts / 105 wires**, 0 console errors, no missing-pin warnings, then:
- opens part panels for U3, U4, J1, SW1, J7, J8, J9, U1, PHMETER, MPA2, DISP, SHT85,
  MLX90614 and checks description/specs/pin tables;
- selects wires W_PS1_J1, W_J1_SW1, W_F1_U3, W_U3_J8, W_J7_JET_DC, W_J8_DISP_5V,
  W_J9_PH_12V, W_U1_U2_VCCB, W_HARNESS_3V3, W_PH_ISM, W_BLE_AIR, W_GND_U3_GND_IN and
  checks FROM / TO, net and design value;
- Labels toggle hides/shows all labels; view buttons move the camera;
- screenshots verified for readability at 1600x1000 and header/toolbar checks at
  1366x768 / 1920x1080.

## Limits

- Geometry is an approximate, to-scale (1 unit = 1 cm) visual representation, not a
  manufacturing CAD model. Diagram scales: 7 in display 0.75x, SevenExcellence meter
  0.55x, pH electrode 0.75x (stated in their panels).
- The camera 3.3 V rail is drawn as an orange wire alongside the cyan CSI ribbon: on the
  real module both power and MIPI lanes travel inside the CSI ribbon.
- The BLE arc is a wireless link, not a cable. Body temperature is manual entry (no part).
- C1-C14 decoupling capacitors, D1/D2/D3 leakage and F1 cold resistance are documented
  but not in the DC operating-point model.
- If the wiring changes, update `../simulink/data/port_map.csv`, `../BOM/` and `src/main.js` together.
