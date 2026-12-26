# SkinShield Sensor Interface Board - interactive 3D reference circuit (v2: camera + display)

Three.js visualisation of the FINAL hardware circuit (the same netlist as
`../simulink/SkinShield_Hardware_Circuit.slx`, `../simulink/data/port_map.csv` and
`../simulink/results/summary.md`). Use it as the visual reference when wiring the real
hardware: every board, chip, connector, connector port, resistor and wire is a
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
  flow from FROM -> TO, and the panel shows FROM / TO, net, measured value and wire type.
- **Esc** or the X clears the selection.
- Toolbar views: Overview, Power, I2C bus, Sensors, Jetson, **Camera + Display**;
  Labels toggle; **44 checks - run pending** opens the v2 design values and notes that
  the Simulink run_all is waiting on remote access to the college PC.
- Labels: major parts always labelled; small passives are labelled when zoomed in
  (camera distance < 24) or on hover/selection. Overlapping labels are auto-hidden.

## What is in the scene (33 parts, 80 wires)

- **PS1** 19 V DC power supply (included with the Jetson Orin Nano dev kit) -> pink
  19 V cable -> **Jetson J16 DC jack**. This is the only board supply (9-20 V, 4.2 A
  max). The USB-C port on the dev kit is data-only and is NOT used.
- **Jetson Orin Nano Dev Kit**: heatsink/fins; 40-pin header (pins 1, 2, 3, 5, 6 used);
  back edge: J16 DC jack, J8 DisplayPort 1.2 (DP++), USB-C (data only), RJ45, microSD;
  4x USB-A 3.2 Gen2 on the right edge; **J20 CAM0 / J21 CAM1** 22-pin CSI connectors on
  the front-left (CAM0 active, marked green).
- **SIB** Sensor Interface Board (16 x 11 cm prototype PCB):
  - **J2** 5-pin harness header (5V, 3V3, SDA1, SCL1, GND) wired to the Jetson 40-pin
    header. 5 V flows FROM Jetson pin 2 into the SIB (`V5_HDR`), through **F1** PTC
    fuse 0.2 A -> `VBUS_5V` (red trace); **D1** TVS SMBJ5.0A clamps the rail.
  - **U1** AMS1117-3.3 LDO -> dedicated sensor rail `V3V3_SENS`, bulk caps **C1** 10 uF,
    **C2** 100 nF, **C3** 22 uF.
  - **U2** TXS0108E I2C level translator / bus buffer, decoupling **C4**, **C5** 100 nF.
  - I2C pull-ups **Rpu_SDA_A/SCL_A** (4.7 k to V3V3_JET), **Rpu_SDA_B/SCL_B**
    (4.7 k to V3V3_SENS), series **Rs_SDA/Rs_SCL** 33 ohm, ESD diodes **D2/D3**.
  - **J3-J6** sensor connectors (VDD, SDA, SCL, GND; 0.05 ohm contacts), **GND** star point.
- **CAM** Raspberry Pi Camera Module v2 (IMX219 8 MP): board + lens; cyan CSI ribbon
  from its FFC connector to **J20 CAM0** (15-pin -> 22-pin adapter cable) and the
  orange `CAM_3V3` wire from the J20 3.3 V rail (0.26 A camera budget, 149.7 mA model).
- **DISP** 7 in 1024x600 HDMI monitor (drawn at 0.75x diagram scale, noted in its panel):
  violet DisplayPort 1.2 -> HDMI adapter cable from **J8** to the monitor's DP/HDMI
  input; powered by its own **PS2** 5 V 2 A adapter (red `DISP_5V` lead + grey return).
- **Sensor breakout boards**: **SHT85** (white body + opening), **MLX90614** (TO-39
  metal can), **TMP117** and **MAX30205** (small ICs) - each with 4-pin header and
  decoupling cap. Headers at the left edge of each board.
- **Wires**: 80 wire objects - PCB traces on the SIB (thin, net-coloured), GND returns
  to the star point, 5 harness wires (J2 -> Jetson 40-pin), 4 x 4 sensor cable wires
  (J3-J6 -> sensor boards), 19 V barrel cable, CSI ribbon, CAM_3V3 + CAM GND,
  DisplayPort -> HDMI cable, display 5 V leads.

Net colours: 19 V pink, 5 V red (VBUS / display / header), 3V3_SENS + CAM orange,
3V3_JET yellow, SDA blue, SCL green, GND grey; CSI ribbon cyan, DP->HDMI violet.

Design values shown in panels come from the v2 circuit equations (nodal check of the same
netlist; the MATLAB run_all that regenerates `../simulink/results/` is pending remote
access to the college PC as of 2026-12-26):
19 V jack 18.960 V @ 0.798 A, V5_HDR 4.9995 V @ 9.36 mA, VBUS 4.9991 V, V3V3_SENS
3.3000 V, sensor VDD pins 3.2999-3.3000 V, I2C idle 3.299 V, CAM_3V3 3.2925 V @
149.7 mA, DISP_5V 4.926 V @ 1.478 A, I2C rise 0.788 us (from the earlier unchanged I2C
bus model).

## Files

```
index.html            page, UI, CSS, import map
start_3d_viewer.bat   one-click local server + browser
src/main.js           three.js scene: geometry, pins, wires, labels, picking, panels
vendor/               three.module.js (r170) + OrbitControls.js
screenshots/          Playwright captures: overview, power, i2c_bus, sensors, jetson,
                      camera_display, u2_selected, wire_selected, cam_selected, disp_selected
```

## Wiring checklist for the real device (build order)

1. **J2 harness** (5 wires): SIB `5V` -> Jetson 40-pin **pin 2**; `3V3` -> **pin 1**;
   `SDA1` -> **pin 3**; `SCL1` -> **pin 5**; `GND` -> **pin 6**. Note the direction:
   5 V and 3.3 V come OUT of the Jetson header into the SIB (pin 1 is only the U2 VCCA
   logic reference; the 5 V pin feeds F1 -> U1).
2. **Sensors**: J3 -> SHT85, J4 -> MLX90614 3 V medical, J5 -> TMP117 (or J6 -> MAX30205,
   never both at 0x48). 4-pin cables: VDD, SDA, SCL, GND.
3. **Camera**: 15-pin FFC on the IMX219 module -> 15-to-22-pin CSI adapter cable -> Jetson
   **J20 CAM0**. Power comes from J20 on `CAM_3V3`; leave J21 CAM1 free. If CAM0 does not
   probe, enable it with `jetson-io.py` (JetPack 6.x has the IMX219 driver).
4. **Display**: Jetson **J8 DisplayPort** (DP 1.2, DP++) -> DP-to-HDMI adapter cable -> 7 in
   1024x600 monitor HDMI in. Power the monitor from its own **PS2 5 V 2 A adapter** (barrel
   or USB lead). Do NOT power the display from the Jetson 40-pin 5 V pin.
5. **19 V power**: plug PS1's barrel plug into the Jetson **J16 DC jack** last. The USB-C
   port is data/device/recovery only - never a power input, never a display output.
6. Power up: the 19 V PSU feeds the board; the board then supplies 5 V/3.3 V to the SIB
   through pin 2/pin 1; U1 makes the 3.3 V sensor rail; U2 links I2C1 to the sensors.

## Validation (Playwright, headless Chromium)

Test script (outside the deliverable): loads the page, waits for `__APP_READY`,
checks 33 parts / 80 wires, 0 console errors, then:
- moves the mouse over U2 -> canvas cursor becomes `pointer`;
- real mouse click on U2 -> info panel opens with `IC` / `U2 - TXS0108E ...` + pin table;
- selects CAM, DISP, PS1, PS2 -> each panel opens with its description, specs and pin table;
- `selectWire('W_PS1_JET_DC')`, `W_CAM_CSI`, `W_DP_HDMI`, `W_PS2_DISP_5V`, `W_J2_F1`,
  `W_HARNESS_5V` -> panel shows FROM / TO, net and measured values;
- Labels toggle hides/shows all labels; view buttons move the camera;
- screenshots verified for readability at 1600x1000 and responsive checks at
  1366x768 / 1920x1080 (header and toolbar do not overlap).

## Limits

- Geometry is an approximate, to-scale (1 unit = 1 cm) visual representation, not a
  manufacturing CAD model: chip packages and ports are simplified primitives. The 7 in
  display is drawn at 0.75x scale so it does not eclipse the boards.
- The camera 3.3 V rail is drawn as an orange wire alongside the cyan CSI ribbon: on the
  real module both power and MIPI lanes travel inside the CSI ribbon/cable.
- The display's PS2 adapter is a two-wire lead to the monitor; its return joins the GND
  net in the schematic; the 3D shows the lead to the monitor (not a separate star wire).
- Decoupling capacitors, OE pull-up, fuse/TVS leakage: shown as parts where present
  in the schematic; the DC Simulink model does not simulate every passive.
- If the wiring changes, update `../simulink/data/port_map.csv` + `src/main.js` together.
