# SkinShield IoT Sensor Wing - FINAL MATLAB/Simulink hardware circuit + data-path model

Date: 2026-12-23
Built and simulated on the college PC (DESKTOP-CKOCKQL) with MATLAB R2026a Update 3
(26.1.0.3276743), Simulink, Simscape and Simscape Electrical.
Rerun: `cd scripts` then `matlab -batch run_all` (expected last line: `RUN_ALL_OK 37/37 checks passed`).

## What this is

The **final reference circuit** for the SkinShield sensor interface board (SIB) and the
end-to-end data-path simulation, as runnable Simulink/Simscape models. The hardware
schematic is drawn as a net-label schematic (`SkinShield_Hardware_Circuit.slx`): every
block has a note under it saying what it is (power source, connector, fuse, TVS diode,
load, regulator, header, IC, resistor, ESD diode, sensor, probe), and its pins carry
the real signal names from the datasheets. Exported view: `results/model_hardware_circuit.png`.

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
- 5 V input is protected: J1 USB-C connector -> F1 PTC fuse (1.5 A hold) -> D1 TVS
  SMBJ5.0A clamp -> VBUS_5V -> 5 V loads (Jetson Orin Nano via J2 40-pin, camera, USB
  peripheral) and U1.
- Optional MAX30205 shares I2C address 0x48 with TMP117: fit only one (noted on the sheet).

## Final circuit blocks (SkinShield_Hardware_Circuit.slx)

| Block | Type | Role |
|---|---|---|
| V1_5V_4A_adapter | power source | 5 V 4 A USB-C adapter |
| J1_USBC_input_connector | connector | USB-C 5 V input, 0.02 ohm contact |
| F1_PTC_fuse | fuse | PTC resettable 1.5 A hold (0.05 ohm) |
| D1_TVS_SMBJ5V0A | TVS diode | SMBJ5.0A clamp on VBUS (leakage model) |
| R_CAM_usb_camera, R_USB_peripheral | loads | 0.5 A camera, 30 mA USB peripheral at 5 V |
| U1_AMS1117_3V3_LDO | regulator | 5 V in -> 3.3 V out, 800 mA -> V3V3_SENS |
| J2_Jetson_OrinNano_40pin | header | Jetson 40-pin: P2_5V, P1_3V3, P3_SDA1, P5_SCL1, P6_GND |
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
| PROBE_* + PS2S_* + LOG_* | probes | 12 voltage probes -> To Workspace logs (section F) |

Nets are named and joined by Simscape connection labels: `V5_ADAPTER`, `V5_RAW`,
`VBUS_5V`, `V3V3_JET`, `V3V3_SENS`, `SDA_JET`, `SCL_JET`, `SDA_B`, `SCL_B`, `SDA_SENS`,
`SCL_SENS`, `SHT_VDD/SDA/SCL/GND`, `MLX_*`, `TMP_*`, `MAX_*`, `GND`.
Full net/pin list: `data/port_map.csv`.

## Models

| Model | Type | What it proves |
|---|---|---|
| `SkinShield_Hardware_Circuit.slx` | Simscape DC circuit | VBUS 4.861 V at 1.983 A (< 4 A); V3V3_SENS 3.3000 V; sensor VDD pins 3.2999-3.3000 V (each inside datasheet limit); I2C idle high 3.299 V both sides; sensor load 4.103 mA; worst case 5.508 mA; U1 dissipation 6.41 mW |
| `SkinShield_I2C_Bus.slx` | Simscape RC transient | 4.7 k + 200 pF pull-up rise: 0.788 us (< 1 us, 100 kHz Standard-mode) |
| `SkinShield_DataPath.slx` | Simulink discrete (Ts 0.25 s, 30 s) | baseline -> cellulitis scenario: 31 1 Hz packets of 16 skinshield.iot.v1 fields, measured vs truth within tolerance, quality flags |

`scripts/run_all.m` rebuilds all three models from scratch, simulates them, asserts
37 checks, writes `results/results.json`, `results/summary.md` and PNG figures.

## Results (last run_all)

- Checks: **37 / 37 pass**.
- Hardware: VBUS 4.861 V @ 1.983 A; V3V3_SENS 3.3000 V; sensor VDD 3.2999 / 3.2999 /
  3.3000 / 3.3000 V (SHT85, MLX90614, TMP117, MAX30205); I2C idle high 3.299 V (JET and
  SENS side); load 4.103 mA, worst case 5.508 mA; U1 6.41 mW; V3V3_JET 3.3000 V.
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
SkinShield_*.slx            the three models
results/summary.md          human-readable result tables
results/results.json        full machine-readable results (values, checks, budget)
results/fig_*.png           voltage bars, I2C rise, data-path curves
results/model_hardware_circuit.png   exported view of the schematic (readable, labelled)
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
- Decoupling capacitors (C1 10 uF + C2 100 nF at U1 IN, C3 22 uF at OUT, 100 nF at
  U1/U2 and at each connector) are listed in the notes/MODEL_SPEC but not in the DC
  model: a 100 nF behind 0.05-0.1 ohm gives a 5-10 ns time constant that makes the
  variable-step Simscape solver take >1M steps for a DC operating point. They do not
  change the DC result.
- TVS/ESD diodes are modelled as their off-state leakage (1e7 ohm); fuses as cold
  resistance.
- The sensor blocks are supply-equivalent models (Rload per the datasheet current +
  1 Gohm pin leaks); no transistor-level replica of the sensor ICs exists in MATLAB.
- Behavioural sensor models in DataPath (noise, first-order response, resolution,
  manual-entry events) test the data path and packet logic, not clinical accuracy.
