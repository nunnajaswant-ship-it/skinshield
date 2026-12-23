# SkinShield Sensor Interface Board - interactive 3D reference circuit

Three.js visualisation of the FINAL hardware circuit (the same netlist as
`../simulink/SkinShield_Hardware_Circuit.slx`, `../simulink/data/port_map.csv` and
`../simulink/results/summary.md`). Use it as the visual reference when wiring the real
hardware: every board, chip, connector, resistor and wire is a clickable 3D object.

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
- Toolbar views: Overview, Power, I2C bus, Sensors, Jetson; Labels toggle; **37/37 checks**
  opens the Simulink verification numbers.
- Labels: major parts always labelled; small passives are labelled when zoomed in
  (camera distance < 24) or on hover/selection. Overlapping labels are auto-hidden.

## What is in the scene (33 parts, 79 wires)

- **V1** 5 V 4 A USB-C adapter -> red cable -> **J1** USB-C on the SIB.
- **SIB** Sensor Interface Board (16 x 11 cm prototype PCB):
  - **F1** PTC fuse 1.5 A, **D1** TVS SMBJ5.0A, loads **R_CAM** (0.5 A camera) /
    **R_USB** (30 mA USB peripheral), bulk caps **C1** 10 uF, **C2** 100 nF.
  - **U1** AMS1117-3.3 LDO -> dedicated sensor rail `V3V3_SENS`, output cap **C3** 22 uF.
  - **U2** TXS0108E I2C level translator / bus buffer, decoupling **C4**, **C5** 100 nF.
  - I2C pull-ups **Rpu_SDA_A/SCL_A** (4.7 k to V3V3_JET), **Rpu_SDA_B/SCL_B**
    (4.7 k to V3V3_SENS), series **Rs_SDA/Rs_SCL** 33 ohm, ESD diodes **D2/D3**.
  - **J2** 5-pin harness header (5V, 3V3, SDA1, SCL1, GND), **J3-J6** sensor
    connectors (VDD, SDA, SCL, GND; 0.05 ohm contacts), **GND** star point.
- **Jetson Orin Nano Dev Kit**: heatsink/fins, 40-pin header (pins 1,2,3,5,6 used),
  USB-A ports, HDMI, USB-C, RJ45, microSD.
- **Sensor breakout boards**: **SHT85** (white body + opening), **MLX90614** (TO-39
  metal can), **TMP117** and **MAX30205** (small ICs) - each with 4-pin header and
  decoupling cap. Headers at the left edge of each board.
- **Wires**: 79 wire objects. PCB traces on the SIB (thin, net-coloured), GND returns
  to the star point, 5 harness wires (J2 -> Jetson 40-pin), 4 x 4 sensor cable wires
  (J3-J6 -> sensor boards), adapter cable.

Net colours: 5 V red, 3V3_SENS orange, 3V3_JET yellow, SDA blue, SCL green, GND grey.
Measured values shown in panels come from the Simulink run (37/37 checks):
VBUS 4.861 V @ 1.983 A, V3V3_SENS 3.3000 V, sensor VDD pins 3.2999-3.3000 V,
I2C idle 3.299 V, I2C rise 0.788 us.

## Files

```
index.html            page, UI, CSS, import map
start_3d_viewer.bat   one-click local server + browser
src/main.js           three.js scene: geometry, pins, wires, labels, picking, panels
vendor/               three.module.js (r170) + OrbitControls.js
screenshots/          Playwright captures: overview, power, i2c_bus, sensors, jetson,
                      u2_selected, wire_selected
```

## Validation (Playwright, headless Chromium)

Test script (outside the deliverable): loads the page, waits for `__APP_READY`,
checks 33 parts / 79 wires, 0 console errors, then:
- moves the mouse over U2 -> canvas cursor becomes `pointer`;
- real mouse click on U1 -> info panel opens with `REGULATOR` / `U1 - AMS1117-3.3 LDO regulator` + pin table;
- real mouse click on SHT85 board -> `SENSOR` panel;
- `selectWire('W_RS_SDA_D2')` -> panel FROM `Rs_SDA - 33 ohm series - 2` TO `D2 - ESD diode - p`, net `SDA_SENS`;
- Labels toggle hides/shows all labels; view buttons move the camera;
- screenshots verified for readability (label collision avoidance active).

Note: a web search for Three.js MCP servers (threejs-devtools-mcp, paprika3d, etc.)
showed they exist, but the scene is built directly with the vendored three.js + the
Python Playwright already installed on this laptop, so no extra MCP was needed.

## Limits

- Geometry is an approximate, to-scale (1 unit = 1 cm) visual representation, not a
  manufacturing CAD model: chip packages and ports are simplified primitives.
- Decoupling capacitors, OE pull-up, fuse/TVS leakage: shown as parts where present
  in the schematic; the DC Simulink model does not simulate every passive.
- If the wiring changes, update `../simulink/data/port_map.csv` + `src/main.js` together.
