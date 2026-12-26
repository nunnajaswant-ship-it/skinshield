# SkinShield IoT Sensor Wing - FINAL MATLAB/Simulink hardware circuit + data-path model (v2)

Date: 2026-12-26 (v3: every SkinShield reading in the circuit - I2C sensors, Corneometer CM 825, SevenExcellence pH, WristOx2 3150, Exergen 740, camera + display; 49 checks)
Target build: MATLAB R2026a Update 3 (26.1.0.3276743), Simulink, Simscape and Simscape Electrical
on the college PC (DESKTOP-CKOCKQL). Rerun: `cd scripts` then `matlab -batch run_all`
(expected last line after the v3 run: `RUN_ALL_OK 49/49 checks passed`).

> **STATUS 2026-12-26 - v3 MATLAB run PENDING.** The v3 scripts, docs, BOM and 3D circuit
> are ready (49 checks defined), but the remote college PC (DESKTOP-CKOCKQL) OpenCode
> tunnel went offline while this change was being made and there is no local Simulink
> install. The `SkinShield_*.slx` files and `results/` in this folder are therefore still
> the 2026-12-23 v1 run (37 checks). The v3 numbers quoted below are design values from
> the circuit equations (nodal check of the same netlist); run `matlab -batch run_all` in
> `scripts/` on the college PC to rebuild the models, execute the 49 checks and regenerate
> `results/`. Complete BOM: `../BOM/SkinShield_Build_of_Materials.xlsx`.

## What this is

The **final reference circuit** for the SkinShield sensor interface board (SIB), the
camera and the display - plus the end-to-end data-path simulation - as runnable
Simulink/Simscape models. The hardware schematic is drawn as a net-label schematic
(`SkinShield_Hardware_Circuit.slx`): every block has a note under it saying what it is
(power source, connector, fuse, TVS diode, regulator, header, IC, resistor, ESD diode,
camera, display, sensor, probe), and its pins carry the real signal names from the
datasheets. Exported view: `results/model_hardware_circuit.png`.
Interactive 3D wiring reference (three.js): `../3d_circuit/index.html`.

## What changed in v2 (2026-12-26) - camera, display, and the power fix

The v1 sheet powered the Jetson from a 5 V 4 A USB-C adapter on the SIB (through
J1 -> F1 1.5 A -> J2 -> Jetson 40-pin pin 2, 1.5 A load). That is wrong for the
**Jetson Orin Nano Developer Kit**:

- The board is powered **only** through the **J16 DC jack** (barrel, 9-20 V, max 4.2 A,
  19 V adapter included). The USB-C port is data/device/recovery only and cannot power
  the board.
- The 40-pin header 5 V pin (pin 2, VDD_5V_SYS) is limited to **0.5 A** and the 3.3 V pin
  (pin 1, VDD_3V3_SYS) to **0.1 A** (carrier board spec Table 5-3).

v2 therefore models the real topology:

- **PS1 19 V DC PSU -> Jetson J16 DC jack** (net `JET_19V`): 18.960 V at 0.798 A (board
  load model 0.8 A / 15.2 W; jack 9-20 V, 4.2 A max).
- **Jetson 40-pin pin 2 (5 V, 0.5 A budget) -> harness -> SIB J2 -> F1 PTC 0.2 A ->
  VBUS_5V** (net `V5_HDR`): SIB draws 9.36 mA. F1 is now a 0.2 A hold PTC protecting the
  Jetson 5 V pin, not a 1.5 A input fuse. D1 TVS and U1 stay on VBUS_5V.
- **Jetson pin 1 (3.3 V, 0.1 A budget)** = `V3V3_JET` logic reference for U2 VCCA only
  (3.6 uA). It never powers a sensor.
- **Camera**: Raspberry Pi Camera Module v2 (IMX219, 8 MP) on **CSI J20 CAM0** (22-pin
  0.5 mm) through the 15-pin -> 22-pin adapter cable. Power comes from the J20 camera
  connector 3.3 V rail (`CAM_3V3`, camera connector budget 0.26 A; model 22 ohm ->
  0.150 A; 3.2925 V measured).
- **Display**: 7-inch 1024x600 HDMI monitor on **DisplayPort J8** (DisplayPort 1.2,
  DP++); the dev kit has no native HDMI port, so a DP-to-HDMI adapter cable is used.
  The monitor has its **own 5 V 2 A adapter PS2** (`DISP_5V`, model 3.33 ohm -> 1.478 A;
  4.926 V measured) and is never powered from the Jetson 40-pin header.
- Removed: V1 5 V 4 A adapter, J1 USB-C input, R_CAM/R_USB 5 V loads on the SIB.

### v3 (2026-12-26) - every SkinShield reading now has a device in the circuit

The v2 circuit/3D only showed the SIB I2C domain, the camera and the display. The SkinShield
reading table also requires body temperature (Exergen 740), skin surface pH (InLab Surface
Pro-ISM + SevenExcellence), skin hydration (Corneometer CM 825) and heart rate + SpO2
(Nonin WristOx2 3150). These are not I2C chips and were previously only in the data-path
model. v3 adds them as USB host devices on the Jetson USB-A ports (or, for the Exergen,
as a manual-entry instrument):

- **Skin hydration (optional/secondary)**: Corneometer CM 825 probe -> Courage + Khazaka
  **MPA 2** USB-powered 2-probe adapter (USB 2.0 type B) -> **Jetson USB-A port 1 (stack A)**,
  net `USB1_5V`, 0.25 A budget (4.9875 V, 249.4 mA design). The probe itself is a
  capacitance electrode (0.9-1.2 MHz, 0-120 a.u.), not an I2C sensor. C+K MPA CTplus
  software is Windows-only, so on the Linux Jetson hydration is recorded as an optional /
  manual channel (operator entry or PC export) until a Linux capture path is validated.
- **Skin pH (lesion + reference)**: SevenExcellence pH meter (own 12 V DC adapter, 10 W,
  mains) RS232 Data port (9600 baud, 8 data bits, even parity) -> **USB-RS232 adapter** ->
  **Jetson USB-A port 2 (stack A)**, net `USB2_5V`, 0.03 A (4.9985 V, 30.0 mA design);
  electrode InLab Surface Pro-ISM on the meter's ISM input.
- **Heart rate + SpO2**: Nonin **WristOx2 3150 BLE** wrist oximeter (2x AAA battery,
  8000SM-WO2 sensor) -> Bluetooth LE -> **USB BLE dongle** -> **Jetson USB-A port 3
  (stack B)**, net `USB3_5V`, 0.03 A (4.9985 V, 30.0 mA design); port 4 spare.
- **Body temperature**: Exergen TemporalScanner 740 - standalone handheld, 9 V battery,
  **no electrical connection**; the operator enters the reading in the SkinShield UI.

USB-A budget (carrier board spec Table 5-3): 0.5 A per stacked connector. Stack A
(ports 1+2) = 249.4 + 30.0 = 279.4 mA; stack B (ports 3+4) = 30.0 mA. Checks: **49**
(44 from v2 + 5 USB checks HW-17..HW-21).

## Jetson Orin Nano Developer Kit compatibility matrix (every component checked)

Limits from the NVIDIA Jetson Orin Nano Developer Kit carrier board specification
(Table 5-3) and user guide, checked 2026-12-26.

| Component / link | Connected to | Jetson resource / limit | Design / model value | Verdict |
|---|---|---|---|---|
| PS1 19 V DC PSU -> J16 DC jack | J16 DC jack | 9-20 V, max 4.2 A | 18.960 V, 0.798 A (0.8 A board load) | OK |
| SIB 5 V input (J2 pin 1 <- pin 2) | 40-pin pin 2 (VDD_5V_SYS) | 5 V, max 0.5 A | 4.9995 V, 9.36 mA | OK |
| U2 TXS0108E VCCA (logic reference) | 40-pin pin 1 (VDD_3V3_SYS) | 3.3 V, max 0.1 A | 3.3000 V, 3.6 uA | OK |
| I2C1 (SDA1 / SCL1) | 40-pin pin 3 / pin 5 | 3.3 V I2C1, pin mux I2C1 | idle 3.299 V, rise 0.788 us | OK |
| U2 TXS0108E level translator | I2C1 pin 3/5, VCCA pin 1 | VCCA 1.65-3.6 V, VCCB 2.3-5.5 V | VCCA 3.300 V, VCCB 3.300 V | OK |
| Camera IMX219 (Raspberry Pi Camera v2) | CSI J20 CAM0 | 2x 22-pin MIPI CSI-2; camera connector 3.3 V, max 0.26 A | 3.2925 V, 149.7 mA; 15-pin module -> 15-to-22-pin adapter cable; IMX219 driver in JetPack 6.x | OK |
| 7 in HDMI display 1024x600 | DisplayPort J8 | 1x DisplayPort 1.2 (DP++); no native HDMI | DP-to-HDMI adapter cable; own PS2 5 V 2 A supply (4.926 V, 1.478 A) | OK |
| SHT85, MLX90614 3 V (D), TMP117, MAX30205 | SIB J3-J6, V3V3_SENS from U1 | none directly on Jetson pins; I2C1 through U2 | pin voltages 3.2999-3.3000 V inside each datasheet limit | OK |
| USB-C port on dev kit | not used | data/device/recovery only, NOT a power input | unused | n/a |
| USB-A stack A (ports 1+2) | 0.5 A per stacked connector | Port 1: MPA 2 (Corneometer CM 825) 0.25 A; Port 2: USB-RS232 adapter (pH meter) 0.03 A | 4.9875 V @ 249.4 mA + 4.9985 V @ 30.0 mA = 279.4 mA | OK (HW-17, 19, 20) |
| USB-A stack B (ports 3+4) | 0.5 A per stacked connector | Port 3: BLE dongle (WristOx2 3150) 0.03 A; Port 4: spare | 4.9985 V @ 30.0 mA = 30.0 mA | OK (HW-18, 21) |

## Why the design is safe (not sensors plugged into Jetson pins)

- Sensors are **not** powered from the Jetson 3.3 V header pin. A dedicated 3.3 V LDO
  `U1 AMS1117-3.3` (fed from VBUS_5V, fuse + TVS protected) makes `V3V3_SENS` and only
  that rail feeds the sensor VDD pins. Each sensor VDD limit is checked by simulation:
  SHT85 2.15-5.5 V, MLX90614 3 V medical 2.6-3.6 V, TMP117 1.7-5.5 V, MAX30205 2.7-3.3 V.
- The Jetson I2C1 pins (pin 3 SDA1, pin 5 SCL1) do not see the sensor bus directly:
  they go through `U2 TXS0108E` level translator / bus buffer (A side = Jetson I2C1 with
  VCCA from Jetson pin 1 3.3 V logic reference only; B side = sensor bus on V3V3_SENS).
  Pull-ups: 4.7 k on both sides (A side to V3V3_JET, B side to V3V3_SENS), then 33 ohm
  series resistors and ESD diodes before the sensor connectors J3-J6.
- All grounds are the single `GND` net (star at the SIB); the 0.05 ohm GND contact of
  each connector is modelled and the sensor-side ground nets (SHT_GND, MLX_GND, TMP_GND,
  MAX_GND) are connected only through those contacts - no ground loops.
- The SIB 5 V bus is protected: Jetson pin 2 (0.5 A header budget) -> J2 -> F1 PTC 0.2 A
  -> D1 TVS SMBJ5.0A clamp -> VBUS_5V -> U1 (and its quiescent / pass current).
- Camera and display cannot overload the Jetson: camera sits on the camera-connector
  3.3 V rail (0.26 A budget, 0.150 A drawn); display has its own 5 V 2 A adapter.
- Optional MAX30205 shares I2C address 0x48 with TMP117: fit only one (noted on the sheet).

## Final circuit blocks (SkinShield_Hardware_Circuit.slx)

| Block | Type | Role |
|---|---|---|
| PS1_19V_DC_PSU | power source | 19 V PSU -> Jetson J16 DC jack (0.05 ohm) |
| PS2_5V_display_adapter | power source | 5 V 2 A adapter for the display only (0.05 ohm) |
| F1_PTC_fuse_0p2A | fuse | PTC resettable 0.2 A hold (0.05 ohm): V5_HDR -> VBUS_5V |
| D1_TVS_SMBJ5V0A | TVS diode | SMBJ5.0A clamp on VBUS_5V (leakage model) |
| U1_AMS1117_3V3_LDO | regulator | VBUS_5V in -> 3.3 V out, 800 mA -> V3V3_SENS |
| CAM_IMX219_CSI_camera | camera load | IMX219 on CSI J20 CAM0: 3.3 V, 22 ohm = 0.150 A |
| DISP_7in_HDMI_1024x600 | display load | 7 in HDMI monitor: 5 V, 3.33 ohm = 1.5 A |
| MPA2_Corneometer_CM825 | USB device | MPA 2 + Corneometer CM 825 on Jetson USB-A port 1 (stack A): 5 V, 20 ohm = 0.250 A |
| USB_RS232_pH_adapter | USB device | USB-RS232 adapter (SevenExcellence pH meter) on port 2 (stack A): 5 V, 166.7 ohm = 0.030 A |
| BLE_dongle_WristOx2_3150 | USB device | USB BLE dongle (Nonin WristOx2 3150 BLE) on port 3 (stack B): 5 V, 166.7 ohm = 0.030 A |
| J2_Jetson_OrinNano_40pin | header | Jetson 40-pin + J16 DC jack + J20 CAM0: DC_IN, P2_5V, P1_3V3, P3_SDA1, P5_SCL1, CAM_3V3, P6_GND |
| U2_TXS0108E_level_translator | IC | I2C1 level translator / bus buffer |
| Rpu_SDA_A, Rpu_SCL_A | resistors | 4.7 k pull-ups on Jetson side -> V3V3_JET |
| Rpu_SDA_B, Rpu_SCL_B | resistors | 4.7 k pull-ups on sensor side -> V3V3_SENS |
| Rs_SDA_33ohm, Rs_SCL_33ohm | resistors | 33 ohm series protection to sensor bus |
| D2_ESD_SDA, D3_ESD_SCL | ESD diodes | PESD clamps on the sensor bus |
| J3..J6 connectors | connectors | 4-pin VDD/SDA/SCL/GND, 0.05 ohm contacts |
| SHT85_sensor_board | sensor | SHT85 T/RH, I2C 0x44, VDD 2.15-5.5 V |
| MLX90614_3V_medical_sensor_board | sensor | IR thermometer, 0x5A, VDD 2.6-3.6 V |
| TMP117_sensor_board | sensor | contact temp, 0x48, VDD 1.7-5.5 V (optional) |
| MAX30205_sensor_board_optional | sensor | contact temp, 0x48, VDD 2.7-3.3 V (optional, not with TMP117) |
| GND_REF, Solver_Config | reference | Simscape ground reference (0 V) + solver configuration |
| PROBE_* + PS2S_* + LOG_* | probes | 18 voltage probes -> To Workspace logs (section F) |
| (annotation) | manual entry | Exergen 740 body thermometer: no electrical connection |

Nets are named and joined by Simscape connection labels: `JET_19V`, `V5_HDR`, `VBUS_5V`,
`USB1_5V`, `USB2_5V`, `USB3_5V`, `V3V3_JET`, `V3V3_SENS`, `CAM_3V3`, `DISP_5V`, `SDA_JET`, `SCL_JET`, `SDA_B`, `SCL_B`,
`SDA_SENS`, `SCL_SENS`, `SHT_VDD/SDA/SCL/GND`, `MLX_*`, `TMP_*`, `MAX_*`, `GND`.
Full net/pin list: `data/port_map.csv`.

## Models

| Model | Type | What it proves |
|---|---|---|
| `SkinShield_Hardware_Circuit.slx` | Simscape DC circuit | 19 V jack 18.960 V at 0.798 A; pin 2 5 V 4.9995 V at 9.36 mA (< 0.5 A); pin 1 3.3 V 3.3000 V; VBUS_5V 4.9991 V; V3V3_SENS 3.3000 V; sensor VDD pins 3.2999-3.3000 V inside datasheet limits; CAM_3V3 3.2925 V at 149.7 mA (< 0.26 A); DISP_5V 4.926 V at 1.478 A (< 2 A); USB stack A 279.4 mA, USB stack B 30.0 mA (< 0.5 A each), USB1 4.9875 V, USB2/USB3 4.9985 V; I2C idle 3.299 V both sides; sensor load 4.107 mA, worst case 5.511 mA; U1 6.98 mW |
| `SkinShield_I2C_Bus.slx` | Simscape RC transient | 4.7 k + 200 pF pull-up rise: 0.788 us (< 1 us, 100 kHz Standard-mode) |
| `SkinShield_DataPath.slx` | Simulink discrete (Ts 0.25 s, 30 s) | baseline -> cellulitis scenario: 31 1 Hz packets of 16 skinshield.iot.v1 fields, measured vs truth within tolerance, quality flags |

`scripts/run_all.m` rebuilds all three models from scratch, simulates them, asserts
49 checks, writes `results/results.json`, `results/summary.md` and PNG figures.

## v3 design values (nodal check - run_all pending)

Note: `results/results.json` and `results/summary.md` still hold the 2026-12-23 v1 run
(37/37) until `run_all` is executed on the college PC. The values below are the v3
circuit-equation results that `run_all` asserts (49 checks; same linear network).

- Checks: **49 checks defined** (v1 run in `results/`: 37/37).
- Power chain: PS1 -> J16 18.960 V @ 0.798 A; Jetson pin 2 -> J2 4.9995 V @ 9.36 mA;
  after F1 VBUS_5V 4.9991 V; V3V3_SENS 3.3000 V; sensor VDD 3.2999 / 3.2999 / 3.3000 /
  3.3000 V (SHT85, MLX90614, TMP117, MAX30205); I2C idle 3.299 V (JET and SENS side);
  load 4.107 mA, worst case 5.511 mA; U1 6.98 mW; V3V3_JET 3.3000 V.
- Camera: CAM_3V3 3.2925 V @ 149.7 mA (J20 connector budget 0.26 A).
- Display: DISP_5V 4.926 V @ 1.478 A from its own PS2 adapter (2 A rating).
- USB instruments: stack A (ports 1+2: MPA 2 + USB-RS232 adapter) 279.4 mA; stack B
  (port 3 BLE dongle + spare port 4) 30.0 mA (0.5 A per stacked connector limit);
  USB1_5V 4.9875 V, USB2_5V / USB3_5V 4.9985 V.
- I2C rise: 0.788 us (formula 0.796 us, limit 1.0 us).
- Data path: packets at t=5 s and t=29 s as in `results/summary.md`; worst-case packet
  latency budget 533 ms per 1 s cycle.

## Files

```
README.md
docs/MODEL_SPEC.md          design spec: equations, parameters, assumptions, checks
data/sensor_specs.csv       device, interface, VDD limits, currents, accuracy, source
data/port_map.csv           net -> connected pins (final wiring list)
scripts/build_*.m           build each .slx from scratch
scripts/run_all.m           rebuild + simulate + verify + write results/
scripts/snap_model.m        export results/model_hardware_circuit.png from the rebuilt .slx
SkinShield_*.slx            the three models
results/summary.md          human-readable result tables
results/results.json        full machine-readable results (values, checks, budget)
results/fig_*.png           voltage bars, I2C rise, data-path curves
results/model_hardware_circuit.png   exported view of the schematic (readable, labelled)
../BOM/SkinShield_Build_of_Materials.xlsx   complete Build of Materials (S.No | Component name | What it is used for) + readings/Jetson/USB sheets
```

## Libraries: what is installed and what we built

Installed on the college PC: MATLAB R2026a with 116 toolboxes including Simulink,
Simscape, Simscape Electrical, Simscape Battery, SoC Blockset, Raspberry Pi Blockset,
STM32 Microcontroller Blockset. The official support packages were installed via MPM on
2026-12-23 (to `C:\ProgramData\MATLAB\SupportPackages\R2026a`):

- **Simulink Support Package for Arduino Hardware** (ESP32 WROOM/WROVER, I2C Controller
  Read/Write, GPIO, Serial, SPI blocks);
- **MATLAB Coder Support Package for NVIDIA Jetson and NVIDIA DRIVE Platforms**
  (Camera, SDL Video Display, GPIO Read/Write, Serial, CAN, BME280/BMI160 blocks).

What MathWorks actually offers (checked 2026-12-23): there are no vendor blocks for
SHT85, MLX90614, TMP117, MAX30205, WristOx2 or SevenExcellence; the NVIDIA package has
no I2C Simulink blocks; the Arduino I2C blocks are deployment-only (host simulation
outputs zeros). Those packages cannot serve as a circuit model, so the circuit is built
the standard Simscape way: Simscape Electrical sources, resistors, voltage sensors,
solver configuration, electrical reference, plus board subsystems built from
`nesl_utility/Connection Port` and resistors. That is what makes it simulate.

## Assumptions and limitations

- Design-level model, not a certified electrical safety analysis. Wire/connector
  resistances, loads and current budgets are stated budgets (see MODEL_SPEC).
- Jetson board load is a 0.8 A / 15.2 W resistive equivalent at 19 V (illustrative
  operating point; the real board current depends on workload). The 19 V source/cable is
  0.05 ohm; the 5 V header source is 5.0 V behind 0.05 ohm; the 3.3 V rail 3.3 V behind
  0.05 ohm.
- Camera is a 22 ohm load (0.150 A at 3.3 V) on the J20 3.3 V rail; display is a
  3.33 ohm load (1.5 A at 5 V) on PS2. The display's 0.75x diagram scale in the 3D view
  does not affect the electrical model.
- USB loads are allocations: MPA 2 + Corneometer 0.25 A (USB-powered), USB-RS232 adapter
  0.03 A and BLE dongle 0.03 A from the 5 V USB VBUS behind 0.05 ohm per port. The
  SevenExcellence pH meter (12 V adapter, 10 W), the WristOx2 (2x AAA) and the Exergen
  740 (9 V battery) run from their own supplies; the Corneometer MPA CTplus software is
  Windows-only, so hydration is an optional/manual channel on the Linux Jetson.
- Decoupling capacitors (C1 10 uF + C2 100 nF at U1 IN, C3 22 uF at OUT, 100 nF at
  U1/U2 and at each connector) are listed in the notes/MODEL_SPEC but not in the DC
  model: a 100 nF behind 0.05-0.1 ohm gives a 5-10 ns time constant that makes the
  variable-step Simscape solver take >1M steps for a DC operating point. They do not
  change the DC result.
- TVS/ESD diodes are modelled as their off-state leakage (1e7 ohm); fuses as cold
  resistance.
- The sensor/camera/display blocks are supply-equivalent models (Rload per the datasheet
  or budget current + 1 Gohm pin leaks); no transistor-level replica exists in MATLAB.
- Behavioural sensor models in DataPath (noise, first-order response, resolution,
  manual-entry events) test the data path and packet logic, not clinical accuracy.
- The camera is the Raspberry Pi Camera Module v2 (15-pin FFC) on J20 CAM0 via the
  15-pin to 22-pin adapter cable; JetPack 6.x includes the IMX219 driver, and CAM0 may
  need enabling with `jetson-io.py`.
