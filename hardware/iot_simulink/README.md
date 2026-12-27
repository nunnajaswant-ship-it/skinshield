# SkinShield IoT Sensor Wing - FINAL hardware circuit (v5 handheld: single 19 V input, small I2C sensors)

Date: 2026-12-27 (v5)
Target build: MATLAB R2026a Update 3, Simulink, Simscape, Simscape Electrical on the
college PC (DESKTOP-CKOCKQL): `cd scripts` then `matlab -batch run_all`.

> **STATUS 2026-12-27 - MATLAB run PENDING.** The remote college-PC OpenCode tunnel is
> offline and there is no local Simulink install. `scripts/`, the `.slx` models and
> `results/` still belong to the earlier v3/v1 iterations (49 / 37 checks). The **v5
> handheld circuit** is implemented and verified where it can be: the interactive 3D
> circuit `../3d_circuit/index.html` (Playwright validated, 46 parts / 103 wires), the
> BOM `../BOM/SkinShield_Build_of_Materials.xlsx` (51 items, 1:1 with the circuit), and
> these docs/CSVs. All v5 numbers are design values from the circuit equations (nodal
> check). When MATLAB is back: sync the Simulink builder to this spec, run `run_all`,
> regenerate `results/` and the schematic PNG.

## What changed in v5 (2026-12-27) - handheld, small sensors only

The v4 circuit used a hydration chain (Corneometer CM 825 + MPA 2), a pH chain with a
bench SevenExcellence pH meter (12 V rail) and a pulse oximeter pair (Nonin WristOx2
3150 BLE + dongle). Those were the same size class as lab instruments, not handheld.
v5 makes the device handheld and keeps only the sensors for the SkinShield reading table:

- **Hydration (optional) removed** from the reading list, circuit and BOM.
- **pH**: replaced the bench meter + ISM electrode by a **tiny Atlas Scientific EZO-pH
  board (16 x 28 mm, I2C 0x63, 3.3 V, 5 mA)** on SIB connector J5 with a **pen-size
  flat-surface combination pH electrode (BNC)** - one electrode, measured on the lesion
  then on normal reference skin; temperature compensation from MLX90614 skin temperature.
- **Heart rate + SpO2**: replaced the WristOx2 + BLE dongle by a **MAX30102 optical
  pulse-oximeter / heart-rate breakout (about 20 x 25 mm, I2C 0x57, 3.3 V, 15 mA avg)**
  on SIB connector J6; fingertip/forehead on the window; raw red/IR PPG processed on
  the Jetson (prototype sensor, not a certified medical oximeter).
- **Removed**: Corneometer CM 825 + MPA 2, SevenExcellence pH meter + InLab Surface
  Pro-ISM electrode, USB-RS232 adapter, Nonin WristOx2 3150 + BLE dongle, TMP117,
  MAX30205, Exergen 740, the U4 12 V buck + J9 and all USB-A instrument links.
- **Power tree is simpler**: ONE 19 V 65 W adapter -> SIB J1 -> SW1 -> F1 3 A -> 19 V bus
  -> J7 to Jetson J16 and U3 5 V buck -> J8 display 5 V + U1 3.3 V LDO -> V3V3_SENS for
  the four sensor connectors J3-J6. Jetson 40-pin pin 2 5 V is not used; pin 1 3.3 V is
  only the U2 logic reference.

## Readings and the components that capture them (v5)

| # | Reading (SkinShield table) | Device component (small) | Interface / connector | Power |
|---|---|---|---|---|
| 1 | Room temperature + room humidity | SHT85 breakout (I2C 0x44) | J3 -> U2 TXS0108E -> Jetson I2C1 | V3V3_SENS 3.2999 V, 1.5 mA |
| 2 | Lesion / perilesional / contralateral skin temperature | MLX90614 3 V medical (I2C 0x5A), repositioned | J4 -> U2 -> Jetson I2C1 | V3V3_SENS 3.2999 V, 2.0 mA |
| 3 | Body temperature | manual entry (user's own thermometer) | no device component | - |
| 4 | Skin surface pH - lesion and normal skin | EZO-pH board (16 x 28 mm, I2C 0x63) + flat-surface pH electrode (BNC, pen-size) | J5 -> U2 -> Jetson I2C1 | V3V3_SENS 3.2998 V, 5 mA |
| 5 | Heart rate + SpO2 | MAX30102 breakout (I2C 0x57, red 660 nm + IR 880 nm) | J6 -> U2 -> Jetson I2C1 | V3V3_SENS 3.2993 V, 15 mA avg |
| 6 | Image (lesion photo) | Raspberry Pi Camera Module v2 (IMX219 8 MP) | 15->22-pin CSI ribbon -> Jetson J20 CAM0 | Jetson J20 3.3 V, 149.7 mA (0.26 A budget) |
| - | UI display | 7-inch 1024x600 HDMI monitor | Jetson J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter | SIB J8, DISP_5V 4.896 V @ 1.469 A design |

I2C addresses: 0x44, 0x5A, 0x57, 0x63 - no conflicts. USB-A ports: all four free.

## ONE 19 V input feeds the whole handheld device

```
PS1 19 V 3.42 A (65 W) -> J1 19 V jack -> SW1 switch (0.02) -> F1 PTC 3 A (0.05) -> V19_BUS
   |-- D1 TVS SMBJ18A, C1 100 uF/35 V, C2 100 nF
   |-- J7 --(0.05 cable)--> JET_19V -> Jetson J16 DC jack (23.75 ohm = 0.8 A / 15.2 W model)
   +-- U3 19 V -> 5 V buck 2.5 A (D24V22F5, 0.03 ohm) -> V5_SYS
          |-- J8 --(0.04)--> DISP_5V -> 7 in display (3.333 ohm = 1.5 A model)
          |-- U1 AMS1117-3.3 LDO (Rq 1000, Rpass 68) -> V3V3_SENS
          |       |-- J3 SHT85 (2200 ohm = 1.5 mA)
          |       |-- J4 MLX90614 (1650 ohm = 2.0 mA)
          |       |-- J5 EZO-pH (660 ohm = 5.0 mA)
          |       |-- J6 MAX30102 (220 ohm = 15 mA avg; LED pulses <=50 mA)
          |       +-- C9 22 uF, C10 100 nF (VCCB), Rpu_SDA_B / Rpu_SCL_B 4.7 k, U2 VCCB
          +-- R_LED 330 ohm + LED1 (2.0 V, ~9 mA)
Jetson 40-pin J2 harness (4 wires): pin 1 3.3 V -> V3V3_JET (U2 VCCA ref only, 3.6 uA);
pin 3 SDA1 -> SDA_JET; pin 5 SCL1 -> SCL_JET; pin 6 GND. Pin 2 5 V NOT used.
```

Design values (nodal check of the v5 netlist; MATLAB run pending):
- 19 V single input 18.938 V @ 1.236 A = 23.5 W (65 W adapter, 36 %); V19_BUS 18.852 V.
- Jetson J16 18.812 V @ 0.792 A. V5_SYS 4.955 V @ 1.507 A (2.5 A max); DISP_5V 4.896 V @
  1.469 A; U1 input 29.3 mA; LED 9.0 mA.
- V3V3_SENS 3.3000 V, load 23.50 mA (worst case 24.91 mA); SHT85 3.2999 V; MLX90614
  3.2999 V; EZO-pH 3.2998 V; MAX30102 3.2993 V; U1 dissipation 41.2 mW.
- I2C idle high 3.299 V both sides; rise time 0.788 us (unchanged I2C bus model).
- Camera CAM_3V3 3.2925 V @ 149.7 mA (0.26 A budget).
- Data path (unchanged model): 31 packets, 16 skinshield.iot.v1 fields, all in tolerance;
  worst-case packet latency 533 ms per 1 s cycle.

## Jetson Orin Nano Developer Kit compatibility matrix (every component checked)

| Component / link | Jetson resource / limit | v5 design value | Verdict |
|---|---|---|---|
| PS1 19 V -> SIB J1 -> J7 -> J16 DC jack | J16 9-20 V, 4.2 A max | 18.812 V @ 0.792 A | OK |
| 40-pin pin 2 (VDD_5V_SYS, 0.5 A max) | not connected | - | n/a |
| 40-pin pin 1 (VDD_3V3_SYS, 0.1 A max) | U2 VCCA logic reference only | 3.3000 V @ 3.6 uA | OK |
| 40-pin pin 3 / pin 5 / pin 6 | I2C1 + GND | idle 3.299 V, rise 0.788 us | OK |
| U2 TXS0108E | VCCA 1.65-3.6 V, VCCB 2.3-5.5 V | 3.300 V / 3.300 V | OK |
| Camera IMX219 on CSI J20 CAM0 | camera connector 3.3 V, 0.26 A max | 3.2925 V @ 149.7 mA | OK |
| 7 in HDMI display on J8 DisplayPort | 1x DP 1.2 (DP++), no native HDMI, no panel power | DP-to-HDMI adapter; power from SIB J8 | OK |
| USB-A (4 ports) | 0.5 A per stacked connector | all four free (0 mA) | OK |
| USB-C port | data/device/recovery only - NOT a power input | not used | n/a |

## Files

```
README.md                  this file
docs/MODEL_SPEC.md         v5 design spec: architecture, component values, design values, limits
data/port_map.csv          net -> connected pins (final v5 wiring list)
data/sensor_specs.csv      device, interface, supply/current limits, source
../3d_circuit/index.html   interactive 3D reference circuit (46 parts, 103 wires; Playwright validated)
../3d_circuit/README.md    3D controls, reading coverage, wiring checklist
../BOM/SkinShield_Build_of_Materials.xlsx   complete BOM (51 items, S.No / Component name / What it is used for)
scripts/build_*.m, run_all.m                Simulink builders/runner (v3 scripts - v5 sync pending MATLAB)
results/                   last MATLAB results (v1, 2026-12-23) - regenerate with run_all
SkinShield_*.slx           last built models (v3 / v1) - rebuild with the scripts
```

## Libraries and assumptions

Installed on the college PC: MATLAB R2026a with 116 toolboxes (Simulink, Simscape,
Simscape Electrical, ...) plus the Arduino and NVIDIA Jetson support packages (deployment
blocks only - no vendor blocks for SHT85, MLX90614, EZO-pH, MAX30102). The circuit is
built the standard Simscape way (sources, resistors, sensors, connection ports/labels).

Assumptions: 19 V board-load model 0.8 A / 15.2 W; U3 buck 90 % efficiency; display
1.5 A model; EZO-pH 5 mA design (10 mA budget); MAX30102 15 mA average (LED pulses
<=50 mA buffered by C7/C9 and the 800 mA LDO); camera 22 ohm (0.15 A); source/cable/
contact resistances 0.02-0.07 ohm; decoupling capacitors, TVS/ESD leakage and fuse cold
resistance are documented but not all simulated in the DC model. MAX30102 and EZO-pH are
prototype/research-grade sensors: this is a design-level simulation, not a clinical
validation.
