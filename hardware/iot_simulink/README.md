# SkinShield IoT Sensor Wing - MATLAB/Simulink hardware circuit + end-to-end model

Date: 2026-12-23
Built and simulated on the college PC (DESKTOP-CKOCKQL) with MATLAB R2026a Update 3
(26.1.0.3276743), Simulink, Simscape and Simscape Electrical.
Rerun everything: `cd scripts` then `matlab -batch run_all` (Windows, MATLAB on PATH).

## What this is

The hardware "body" of the SkinShield IoT sensor wing as a real, runnable
Simulink/Simscape Electrical circuit plus an end-to-end data-path simulation:

- every board of the finalised kit (SHT85, MLX90614 medical 3 V, TMP117, MAX30205)
  is a Simscape board block with its real pins (VDD, VSS, SDA, SCL) connected
  port-to-port to the Jetson Orin Nano 40-pin header (pin 1 = 3V3, pin 3 = SDA1,
  pin 5 = SCL1, pin 6 = GND) through a breadboard rail, I2C pull-ups and jumper
  wire resistances, inside the datasheet voltage limits of every device;
- the 5 V input side models the USB-C adapter, cable, Jetson board load, USB camera
  and a USB peripheral on VBUS, and checks the 5 V bus stays within 5 V +-5%;
- an RC circuit measures the I2C 30-70 % rise time against the 100 kHz limit;
- a Simulink data-path model runs the sensors -> 1 Hz skinshield.iot.v1 packet
  fields with measured-vs-truth checks and quality flags.

No placeholders: every number below comes from `run_all` (37/37 checks pass).

## Final kit and ports

| Device | Interface | Wired to | Power | Notes |
|---|---|---|---|---|
| SHT85 | I2C 0x44 | Jetson 40-pin: pin 1 3V3, pin 3 SDA1, pin 5 SCL1, pin 6 GND | 3.3 V rail | room T + RH; VDD 2.15-5.5 V; chip pins: 1 SCL, 2 VDD, 3 VSS, 4 SDA |
| MLX90614 (3 V medical D) | I2C/SMBus 0x5A | same I2C1 bus and 3.3 V | 3.3 V rail | lesion / perilesional / contralateral IR temp; VDD 2.6-3.6 V; TO-39 pins: 1 SCL/Vz, 2 SDA/PWM, 3 VDD, 4 VSS |
| TMP117 (optional) | I2C 0x48 | same bus | 3.3 V rail | VDD 1.7-5.5 V; WSON-6 pins: 1 SCL, 2 GND, 5 V+, 6 SDA; do not fit together with MAX30205 at 0x48 |
| MAX30205 (optional) | I2C 0x48 default | same bus | 3.3 V rail | VDD 2.7-3.3 V; optional contact temperature; breakout header names VDD, GND, SDA, SCL |
| Exergen TemporalScanner 740 | manual entry | no wire | internal battery | body temperature typed / captured in the UI |
| InLab Surface Pro-ISM + SevenExcellence | USB-B / RS232 / Ethernet | Jetson USB (data only) | mains | pH lesion + reference; electrode on ISM meter |
| Nonin WristOx2 3150 | BLE (or USB) | wireless to Jetson | internal battery | HR + SpO2 |
| Corneometer CM 825 (optional) | manual / PC export | no wire | mains | hydration a.u., optional channel |
| Camera | USB (or MIPI CSI) | Jetson USB | 5 V VBUS | 0.5 A load budget |
| Display | HDMI / DP | Jetson HDMI | own supply | UI output |

See `data/port_map.csv` for the full point-to-point connection list and
`docs/MODEL_SPEC.md` for the design equations and assumptions.

## Models

| Model | Type | What it proves |
|---|---|---|
| `SkinShield_Hardware_Circuit.slx` | Simscape Electrical DC circuit | 5 V input -> VBUS (4.901 V at 1.99 A), 3.3 V header rail (3.2994 V), sensor VDD pins at 3.2992-3.2994 V, I2C1 idle high 3.2993 V, 4.103 mA 3V3 load, every board inside its VDD limit. Schematic-grade: board ports carry the real pin names/numbers (SHT85 `P1_SCL P2_VDD P3_VSS P4_SDA`, MLX90614 `P1_SCL P2_SDA P3_VDD P4_VSS`, TMP117 `P1_SCL P2_GND P5_VDD P6_SDA`, Jetson `Pin1_3V3 Pin3_SDA1 Pin5_SCL1 Pin6_GND`), net labels `V3V3_RAIL I2C1_SDA1 I2C1_SCL1 GND VBUS_5V`, pin-limit notes on the sheet (diagram: `results/model_hardware_circuit.png`) |
| `SkinShield_PowerPorts.slx` | Simscape Electrical DC circuit | worst case: 3.3 V rail with both pull-ups low draws 5.507 mA, max port drop 0.255 mV (< 33 mV) |
| `SkinShield_I2C_Bus.slx` | Simscape RC transient | 4.7 k pull-up + 200 pF bus: 30-70 % rise 0.788 us (< 1 us Standard-mode 100 kHz limit; 0.8473*R*C = 0.796 us) |
| `SkinShield_DataPath.slx` | Simulink discrete (Ts = 0.25 s, 30 s) | baseline -> cellulitis step scenario: sensors, 16 packet fields, 31 packets at 1 Hz, max errors within limits, flags valid after manual channels are captured |

Each model has a build script in `scripts/` and `scripts/run_all.m` rebuilds all
four from scratch, simulates them, asserts 37 checks, and writes
`results/results.json`, `results/summary.md` and 4 PNG figures.

## Results (from the last run_all)

- Checks: **37 / 37 pass** (see `results/summary.md`).
- Hardware circuit: 5 V source 5.000 V -> VBUS 4.901 V, 1.990 A; 3V3 rail 3.2994 V;
  sensor VDD pins SHT85 3.2992 V, MLX90614 3.2992 V, TMP117 3.2994 V, MAX30205 3.2993 V;
  I2C1 idle high SDA/SCL 3.2993 V; 3V3 load 4.103 mA.
- Worst-case power: 5.507 mA; max port drop 0.255 mV.
- I2C rise time: 0.788 us (limit 1 us), formula match 1.09 %.
- Data path at t=5 s:  [26.04 55.12 36.9 33.26 32.68 32.7 0.58 0.56 5.42 5.09 0.33 76 97 49 52 -3]
- Data path at t=29 s: [25.91 59.79 38.1 36.58 33.3 32.94 3.28 3.64 6.91 5.29 1.62 107 95 62 50 12]
  (order: roomT, roomRH, bodyT, lesionT, periT, contraT, dPeri, dContra,
   pH_L, pH_R, dPH, HR, SpO2, hydL, hydR, dHyd)
- Worst-case packet latency budget: 533 ms per 1 s cycle.

## Libraries: what is installed and what we built

Installed on the college PC: MATLAB R2026a with 116 toolboxes including Simulink,
Simscape, Simscape Electrical, Simscape Battery, SoC Blockset, Raspberry Pi Blockset,
STM32 Microcontroller Blockset.

Official hardware support packages were installed on the college PC with MPM on
2026-12-23 (to `C:\ProgramData\MATLAB\SupportPackages\R2026a`):

- **Simulink Support Package for Arduino Hardware** (ESP32 WROOM/WROVER boards,
  I2C Controller Read/Write, GPIO, Serial, SPI blocks);
- **MATLAB Coder Support Package for NVIDIA Jetson and NVIDIA DRIVE Platforms**
  (Camera, SDL Video Display, GPIO Read/Write, Serial, CAN, BME280/BMI160 blocks).

What MathWorks actually offers (checked 2026-12-23):

- No vendor blocks exist for SHT85, MLX90614, TMP117, MAX30205, WristOx2 or
  SevenExcellence (MathWorks documentation search).
- "MATLAB Coder Support Package for NVIDIA Jetson and NVIDIA DRIVE Platforms" has
  Camera, SDL Video Display, GPIO Read/Write, CAN, Serial, MQTT, BME280/BMI160 etc.
  but no I2C Simulink blocks in R2024a-R2026b (I2C is a MATLAB `i2cdev` API on a
  live `jetson` object). Its blocks are for deployment to real hardware.
- "Simulink Support Package for Arduino Hardware" supports ESP32 WROOM/WROVER and
  has I2C Controller Read/Write blocks, but they are deployment blocks: in host
  simulation source blocks emit zeros and sink blocks only terminate.
- Those packages are deployment libraries: the Arduino I2C blocks read/write real
  ESP32 hardware, and in host simulation they only output zeros, so they cannot
  serve as a circuit model. The circuit here is therefore built the standard
  Simscape way (see next paragraph).

So the circuit here is built the standard Simscape way: Simscape Electrical
components (DC voltage sources, resistors, voltage sensors, solver configuration,
electrical reference, PS-Simulink converters) plus reusable board subsystems
(`SHT85_Board`, `MLX90614_Board`, `TMP117_Board`, `MAX30205_Board`,
`Jetson_OrinNano_40pin`) whose pins are real electrical connection ports. That gives
a circuit that actually simulates and can be extended once hardware is on the bench.

## Files

```
README.md
docs/MODEL_SPEC.md        design spec: equations, parameters, assumptions, checks
data/sensor_specs.csv     device, interface, VDD limits, currents, accuracy, source
data/port_map.csv         point-to-point port connections (board pins -> header pins)
scripts/build_*.m         build each .slx from scratch
scripts/run_all.m         rebuild + simulate + verify + write results/
SkinShield_*.slx          the four models
results/summary.md        human-readable result tables
results/results.json      full machine-readable results (values, checks, budget)
results/fig_*.png         voltage bars, I2C rise, data-path curves
results/model_hardware_circuit.png   exported view of the schematic model
```

## How to rerun

```
cd C:\Users\admin\Desktop\SkinShield_IoT_Sim\scripts
E:\matlab\bin\matlab.exe -batch run_all
```

Expected last line: `RUN_ALL_OK 37/37 checks passed`.

## Assumptions and limitations

- Design-level model, not a certified electrical safety analysis: wire/connector
  resistances, cable drop, loads and current budgets are stated budgets (see
  MODEL_SPEC). Sensor accuracy figures come from the downloaded datasheets where
  available; MAX30205 current is a design allocation.
- The 5 V input budget (Jetson 1.5 A, camera 0.5 A, USB peripheral 30 mA) is a
  sizing budget; the Jetson 3V3 header current is already part of the board draw.
- The sensor behaviour blocks are discrete-time behavioural models (noise, first
  order response, resolution, manual-entry events) used to verify the data path
  and packet logic, not physics-level thermal/pH models.
- The 3V3 rail current budget uses 100 mA as a conservative design budget (actual
  measured simulation load is 4.1 mA).
- I2C bus capacitance 200 pF is a budget (4 boards + wiring).
