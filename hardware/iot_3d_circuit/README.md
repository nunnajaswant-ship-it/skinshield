# SkinShield Sensor Interface Board - interactive 3D reference circuit (v3: every SkinShield reading)

Three.js visualisation of the FINAL hardware circuit (the same netlist as
`../simulink/SkinShield_Hardware_Circuit.slx`, `../simulink/data/port_map.csv` and
`../simulink/results/summary.md`). Use it as the visual reference when wiring the real
hardware: every board, chip, connector, instrument, cable and wire is a clickable 3D object.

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
  Labels toggle; **49 checks** opens the v3 design values and notes the pending Simulink run.
- Labels: major parts always labelled; small passives are labelled when zoomed in
  (camera distance < 24) or on hover/selection. Overlapping labels are auto-hidden.

## What is in the scene (41 parts, 87 wires)

### Compute, power, camera, display
- **PS1** 19 V DC power supply (included with the Jetson Orin Nano dev kit) -> pink
  19 V cable -> **Jetson J16 DC jack**. Only board supply (9-20 V, 4.2 A max).
- **Jetson Orin Nano Dev Kit**: heatsink/fins; 40-pin header (pins 1, 2, 3, 5, 6 used);
  back edge: J16 DC jack, J8 DisplayPort 1.2 (DP++), USB-C (data only), RJ45, microSD;
  4x USB-A 3.2 Gen2 on the right edge; **J20 CAM0 / J21 CAM1** CSI connectors (CAM0 active).
- **CAM** Raspberry Pi Camera Module v2 (IMX219 8 MP): cyan CSI ribbon to **J20 CAM0**
  (15-pin -> 22-pin adapter cable) + orange `CAM_3V3` 3.3 V feed from J20 (0.26 A budget).
- **DISP** 7 in 1024x600 HDMI monitor (0.75x diagram scale): violet DisplayPort 1.2 ->
  HDMI adapter cable from **J8** (DP++); powered by its own **PS2** 5 V 2 A adapter
  (red `DISP_5V` lead + grey return).

### Sensor Interface Board (SIB) - I2C domain
- **J2** 5-pin harness header (5V, 3V3, SDA1, SCL1, GND) wired to the Jetson 40-pin
  header. 5 V flows FROM Jetson pin 2 into the SIB (`V5_HDR`), through **F1** PTC fuse
  0.2 A -> `VBUS_5V` (red trace); **D1** TVS SMBJ5.0A clamps the rail.
- **U1** AMS1117-3.3 LDO -> dedicated sensor rail `V3V3_SENS`; **C1** 10 uF, **C2**
  100 nF, **C3** 22 uF.
- **U2** TXS0108E I2C level translator / bus buffer; **C4**, **C5** 100 nF.
- **Rpu_SDA_A/SCL_A** (4.7 k to V3V3_JET), **Rpu_SDA_B/SCL_B** (4.7 k to V3V3_SENS),
  **Rs_SDA/Rs_SCL** 33 ohm, **D2/D3** ESD diodes.
- **J3-J6** sensor connectors (VDD, SDA, SCL, GND; 0.05 ohm contacts), **GND** star point.
- **SHT85** (room T + RH), **MLX90614** 3 V medical (lesion / perilesional / contralateral
  skin temperature, single spot repositioned), **TMP117** and **MAX30205** (optional
  contact reference temperature, sealed patch - fit only one at 0x48).

### USB clinical instruments on the Jetson USB-A ports (v3)
- **MPA2** Courage + Khazaka Multi Probe Adapter MPA 2: USB-powered 2-probe base unit on
  **Jetson USB-A port 1 (stack A)**, red `USB1_5V` cable (0.25 A budget; 4.9875 V,
  249.4 mA design). **CORNEOMETER** = Corneometer CM 825 skin hydration probe on its
  probe socket, orange cord `CM825` (capacitance, 0-120 a.u., optional/secondary reading;
  MPA CTplus software is Windows-only -> optional/manual channel on the Linux Jetson).
- **PHMETER** Mettler Toledo SevenExcellence pH meter (0.55x diagram scale, own 12 V DC
  mains adapter, 10 W) + **PH_ELECTRODE** InLab Surface Pro-ISM skin pH electrode (rose
  `ISM_PH` cable). Its RS232 Data port (9600 8E1) goes by the light-blue `RS232` lead to
  **USBSERIAL** (USB-RS232 adapter), then red `USB2_5V` USB cable to **Jetson USB-A port 2
  (stack A)** (30 mA design).
- **WRISTOX** Nonin WristOx2 3150 BLE wrist pulse oximeter (HR + SpO2; 2x AAA battery,
  8000SM-WO2 sensor) - no cable. The teal translucent arc `BLE` is the Bluetooth LE link
  to **BLEDONGLE** (USB BLE adapter) on **Jetson USB-A port 3 (stack B)** via a short
  USB extension lead (`USB3_5V`, 30 mA design; port 4 spare).
- **EXERGEN** Exergen TemporalScanner 740 (body temperature) - standalone handheld, 9 V
  battery, **no wire**: the operator enters the reading in the SkinShield UI. Shown with
  its own part panel so every reading of the SkinShield table has a component here.

### Wires
87 wire objects: SIB PCB traces (thin, net-coloured), GND returns to the star point,
5 harness wires (J2 -> Jetson 40-pin), 4 x 4 sensor cable wires (J3-J6 -> sensor boards),
19 V barrel cable, CSI ribbon, CAM_3V3 + CAM GND, DisplayPort -> HDMI cable, display 5 V
leads, 3 USB-A cables (MPA 2, USB-RS232, BLE dongle), CM 825 probe cord, RS232 cable,
ISM electrode cable, BLE wireless link.

Net colours: 19 V pink, 5 V red (VBUS / USB / display), 3V3_SENS + CAM orange, 3V3_JET
yellow, SDA blue, SCL green, GND grey, CSI ribbon cyan, DP->HDMI violet, RS232 link light
blue, CM 825 cord orange, ISM/pH rose, BLE wireless teal.

Design values shown in panels come from the v3 circuit equations (nodal check of the same
netlist; the MATLAB run_all that regenerates `../simulink/results/` is pending remote
access to the college PC as of 2026-12-26):
19 V jack 18.960 V @ 0.798 A, V5_HDR 4.9995 V @ 9.36 mA, VBUS 4.9991 V, V3V3_SENS
3.3000 V, sensor VDD pins 3.2999-3.3000 V, I2C idle 3.299 V, CAM_3V3 3.2925 V @ 149.7 mA,
DISP_5V 4.926 V @ 1.478 A, USB1 4.9875 V @ 249.4 mA, USB2/USB3 4.9985 V @ 30.0 mA,
stack A 279.4 mA, stack B 30.0 mA, I2C rise 0.788 us (from the earlier unchanged I2C
bus model).

## Wiring checklist for the real device (build order)

1. **J2 harness**: SIB `5V` -> Jetson 40-pin **pin 2**; `3V3` -> **pin 1**; `SDA1` ->
   **pin 3**; `SCL1` -> **pin 5**; `GND` -> **pin 6**. 5 V and 3.3 V come OUT of the
   Jetson header into the SIB (pin 1 is only the U2 VCCA reference; pin 2 feeds F1 -> U1).
2. **I2C sensors**: J3 -> SHT85, J4 -> MLX90614 3 V medical, J5 -> TMP117 (or J6 ->
   MAX30205, never both at 0x48). 4-pin cables: VDD, SDA, SCL, GND.
3. **Camera**: 15-pin FFC on the IMX219 module -> 15-to-22-pin CSI adapter cable ->
   Jetson **J20 CAM0** (power from J20 on `CAM_3V3`; J21 CAM1 free). Enable CAM0 with
   `jetson-io.py` if it does not probe (JetPack 6.x has the IMX219 driver).
4. **Display**: Jetson **J8 DisplayPort** -> DP-to-HDMI adapter cable -> 7 in monitor
   HDMI in; power the monitor from its own **PS2 5 V 2 A adapter** (never the 40-pin 5 V).
5. **USB instruments** (Jetson USB-A, 0.5 A per stacked connector):
   - Port 1 (stack A): MPA 2 (USB 2.0 type B); plug the **Corneometer CM 825** into the
     MPA 2 probe socket (hydration, optional/manual on Linux).
   - Port 2 (stack A): USB-RS232 adapter; DB9 to the **SevenExcellence "Data" RS232**
     port (9600 baud, 8 data bits, even parity); electrode **InLab Surface Pro-ISM** to
     the meter's ISM input. The meter runs on its own 12 V adapter.
   - Port 3 (stack B): USB extension lead -> **BLE dongle**; pair the **Nonin WristOx2
     3150 BLE** (batteries inserted, sensor on finger). Port 4 stays spare.
6. **19 V power**: plug PS1's barrel plug into the Jetson **J16 DC jack** last. The
   USB-C port is data/device/recovery only - never a power input, never a display output.
7. **Exergen 740**: no cable - measure temporal artery temperature and enter the value
   in the SkinShield UI.

## Files

```
index.html            page, UI, CSS, import map
start_3d_viewer.bat   one-click local server + browser
src/main.js           three.js scene: geometry, pins, wires, labels, picking, panels
vendor/               three.module.js (r170) + OrbitControls.js
screenshots/          Playwright captures: overview, power, i2c_bus, sensors, jetson,
                      camera_display, usb_devices, u2_selected, wire_selected,
                      cam_selected, disp_selected, mpa_selected, corneometer_selected,
                      phmeter_selected, wristox_selected, exergen_selected, wire_19v,
                      wire_dp, wire_ble, verify
```

## Validation (Playwright, headless Chromium)

Test script (outside the deliverable): loads the page, waits for `__APP_READY`,
checks 41 parts / 87 wires, 0 console errors, no missing-pin warnings, then:
- moves the mouse over U2 -> canvas cursor becomes `pointer`;
- opens part panels for U2, CAM, DISP, PS1, PS2, MPA2, CORNEOMETER, PHMETER, USBSERIAL,
  WRISTOX, BLEDONGLE, EXERGEN and checks the pin tables;
- selects wires W_PS1_JET_DC, W_CAM_CSI, W_DP_HDMI, W_PS2_DISP_5V, W_J2_F1, W_HARNESS_5V,
  W_USB_MPA, W_CM825_PROBE, W_USB_RS232, W_RS232_PH, W_PH_ISM, W_USB_BLE, W_BLE_AIR and
  checks FROM / TO, net and design value;
- Labels toggle hides/shows all labels; view buttons move the camera;
- screenshots verified for readability at 1600x1000 and header/toolbar checks at
  1366x768 / 1920x1080.

## Limits

- Geometry is an approximate, to-scale (1 unit = 1 cm) visual representation, not a
  manufacturing CAD model: chip packages, instruments and ports are simplified primitives.
  Diagram scales: 7 in display 0.75x, SevenExcellence meter 0.55x, electrode and Exergen
  0.75x (stated in their panels).
- The camera 3.3 V rail is drawn as an orange wire alongside the cyan CSI ribbon: on the
  real module both power and MIPI lanes travel inside the CSI ribbon/cable.
- The BLE arc is a wireless link, not a cable; the WristOx2 has no wire to the Jetson.
- Exergen 740 has no electrical connection (manual entry); PS2 and the instruments with
  their own mains/battery supply show only their data/low-voltage leads.
- Decoupling capacitors, OE pull-up, fuse/TVS leakage: shown as parts where present
  in the schematic; the DC Simulink model does not simulate every passive.
- If the wiring changes, update `../simulink/data/port_map.csv` + `src/main.js` together.
