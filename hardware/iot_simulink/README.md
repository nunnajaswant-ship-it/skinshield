# SkinShield IoT Sensor Wing - FINAL hardware circuit (v4: single 19 V input, all listed readings)

Date: 2026-12-26 (v4)
Target build: MATLAB R2026a Update 3, Simulink, Simscape, Simscape Electrical on the
college PC (DESKTOP-CKOCKQL): `cd scripts` then `matlab -batch run_all`.

> **STATUS 2026-12-26 - MATLAB run PENDING.** The remote college-PC OpenCode tunnel is
> offline and there is no local Simulink install. `scripts/` and the `.slx` files still
> implement the earlier v3 model (49 checks) and `results/` still holds the 2026-12-23 v1
> run. The **v4 circuit** (single 19 V input on the SIB, U3 5 V / U4 12 V bucks, only the
> sensors for the listed readings) is implemented and verified where it can be:
> the interactive 3D circuit `../3d_circuit/index.html` (Playwright validated),
> the BOM `../BOM/SkinShield_Build_of_Materials.xlsx`, and the design docs/CSVs here.
> All v4 numbers are design values from the circuit equations (nodal check). When MATLAB
> is available: sync the Simulink builder to this document, run `run_all`, then regenerate
> `results/` and the schematic PNG.

## Readings and the components that capture them (v4)

| # | Reading (SkinShield table) | Device component | Where in the circuit | Power |
|---|---|---|---|---|
| 1 | Room temperature + room humidity | SHT85 breakout (I2C 0x44) | J3 -> U2 TXS0108E -> Jetson I2C1 | V3V3_SENS (U1 LDO) 3.2999 V |
| 2 | Lesion / perilesional / contralateral skin temperature | MLX90614 3 V medical (I2C 0x5A) - one non-contact sensor repositioned | J4 -> U2 -> Jetson I2C1 | V3V3_SENS (U1 LDO) 3.2999 V |
| 3 | Body temperature | manual entry (user's own thermometer) | no device component, no wire | - |
| 4 | Skin hydration (optional/secondary) | Corneometer CM 825 probe + MPA 2 adapter | MPA 2 -> Jetson USB-A port 1 (stack A) | USB 5 V from Jetson, 249.4 mA design (0.25 A budget) |
| 5 | Skin surface pH - lesion and normal skin | InLab Surface Pro-ISM electrode + SevenExcellence pH meter | meter 12 V IN <- SIB J9; RS232 -> USB-RS232 adapter -> Jetson USB-A port 2 | SIB 12 V rail (U4 buck) 9.86 W; adapter 30 mA from USB |
| 6 | Heart rate + SpO2 | Nonin WristOx2 3150 BLE | BLE -> BLE dongle on Jetson USB-A port 3 (stack B) | oximeter 2x AAA; dongle 30 mA from USB |
| 7 | Image (lesion photo) | Raspberry Pi Camera Module v2 (IMX219 8 MP) | 15-pin -> 22-pin CSI ribbon -> Jetson J20 CAM0 | Jetson J20 3.3 V, 149.7 mA (0.26 A budget) |
| - | UI display | 7-inch HDMI monitor 1024x600 | Jetson J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter | SIB 5 V rail via J8, 4.897 V @ 1.469 A design |

`TMP117` / `MAX30205` (optional contact temperature) and the `Exergen 740` (standalone
body thermometer) from v3 were removed: the readings table needs only the sensors above,
and the user measures body temperature themselves.

## ONE 19 V input feeds the whole device

```
PS1 19 V 3.42 A (65 W) -> J1 19 V jack -> SW1 master switch -> F1 PTC 3 A -> 19 V bus
   |-- D1 TVS SMBJ18A, C1 100 uF/35 V, C2 100 nF
   |-- J7 -> 19 V cable -> Jetson J16 DC jack        JET_19V  18.744 V @ 0.789 A (15.2 W model)
   |-- U3 19 V -> 5 V buck 2.5 A (D24V22F5) -> V5_SYS 4.955 V @ 1.486 A
   |      |-- J8 -> display 5 V lead                 DISP_5V  4.897 V @ 1.469 A (1.5 A model)
   |      |-- U1 AMS1117-3.3 LDO -> V3V3_SENS 3.3000 V @ 3.504 mA -> J3 SHT85, J4 MLX90614
   |      +-- R_LED 330 ohm + LED1 (5 V power LED)
   +-- U4 19 V -> 12 V buck 2.3 A (D36V28F12) -> V12_SYS 11.975 V @ 0.828 A
          +-- J9 -> 12 V lead -> SevenExcellence 12 V IN   V12_PH  11.917 V @ 0.828 A (9.86 W)

Jetson 40-pin header: pin 1 3.3 V -> V3V3_JET (U2 VCCA logic reference only, 3.6 uA)
                      pin 3 SDA1, pin 5 SCL1, pin 6 GND  (pin 2 5 V is NOT used)
Jetson USB-A: port 1 MPA 2 (Corneometer), port 2 USB-RS232 (pH meter), port 3 BLE dongle
Jetson J20 CAM0 -> IMX219 camera (3.3 V 0.26 A budget); J8 DisplayPort -> DP-to-HDMI -> display
```

Design values (nodal check of the v4 netlist; MATLAB run pending):
- 19 V single input 18.910 V @ 1.804 A = 34.3 W (65 W adapter, 53 %); V19_BUS 18.784 V.
- Jetson J16 18.744 V @ 0.789 A; V5_SYS 4.955 V @ 1.486 A; DISP_5V 4.897 V @ 1.469 A.
- V12_SYS 11.975 V @ 0.828 A; V12_PH 11.917 V @ 0.828 A (9.86 W).
- V3V3_SENS 3.3000 V; SHT85 VDD 3.2999 V; MLX90614 VDD 3.2999 V; sensor load 3.504 mA,
  worst case 4.908 mA (both I2C lines low); U1 dissipation 5.8 mW; V3V3_JET 3.3000 V.
- I2C idle 3.299 V (both sides); rise time 0.788 us (unchanged I2C bus model, 4.7 k / 200 pF).
- Camera CAM_3V3 3.2925 V @ 149.7 mA (0.26 A budget); USB-A port 1 4.9875 V @ 249.4 mA,
  port 2/3 4.9985 V @ 30.0 mA; stack A 279.4 mA, stack B 30.0 mA (0.5 A per stacked connector).
- Data path (unchanged v2 model): 31 packets, 16 skinshield.iot.v1 fields, all in tolerance;
  worst-case packet latency 533 ms per 1 s cycle.

## Jetson Orin Nano Developer Kit compatibility matrix

| Component / link | Jetson resource / limit | v4 design value | Verdict |
|---|---|---|---|
| PS1 19 V -> SIB J1 -> J7 -> J16 DC jack | J16 9-20 V, 4.2 A max | 18.744 V @ 0.789 A | OK |
| 40-pin pin 2 (VDD_5V_SYS, 0.5 A max) | not connected | - | n/a |
| 40-pin pin 1 (VDD_3V3_SYS, 0.1 A max) | U2 VCCA logic reference only | 3.3000 V @ 3.6 uA | OK |
| 40-pin pin 3 / pin 5 / pin 6 | I2C1 + GND | idle 3.299 V, rise 0.788 us | OK |
| U2 TXS0108E | VCCA 1.65-3.6 V, VCCB 2.3-5.5 V | 3.300 V / 3.300 V | OK |
| Camera IMX219 on CSI J20 CAM0 | camera connector 3.3 V, 0.26 A max | 3.2925 V @ 149.7 mA | OK |
| 7 in HDMI display on J8 DisplayPort | 1x DP 1.2 (DP++), no native HDMI, no power | DP-to-HDMI adapter; powered from SIB J8 | OK |
| USB-A port 1 (stack A) | 0.5 A per stacked connector | MPA 2 + CM 825, 249.4 mA | OK |
| USB-A port 2 (stack A) | stack total 0.5 A | USB-RS232 adapter, 30.0 mA (stack A 279.4 mA) | OK |
| USB-A port 3 (stack B) | 0.5 A per stacked connector | BLE dongle, 30.0 mA (stack B 30.0 mA) | OK |
| USB-C port | data/device/recovery only - NOT a power input | not used | n/a |

## Files

```
README.md                  this file
docs/MODEL_SPEC.md         v4 design spec: architecture, component values, design values, limits
data/port_map.csv          net -> connected pins (final v4 wiring list)
data/sensor_specs.csv      device, interface, supply/current limits, source
../3d_circuit/index.html   interactive 3D reference circuit (53 parts, 105 wires; Playwright validated)
../3d_circuit/README.md    3D controls, reading coverage, wiring checklist
../BOM/SkinShield_Build_of_Materials.xlsx   complete BOM (63 items, S.No / Component name / What it is used for)
scripts/build_*.m, run_all.m                Simulink builders/runner (currently v3 - sync to v4 pending MATLAB)
results/                   last MATLAB results (v1, 2026-12-23) - regenerate with run_all
SkinShield_*.slx           last built models (v3 / v1) - rebuild with the scripts
```

## Libraries and assumptions

Installed on the college PC: MATLAB R2026a with 116 toolboxes (Simulink, Simscape,
Simscape Electrical, ...) plus the Arduino and NVIDIA Jetson support packages (deployment
blocks only - no vendor blocks for SHT85, MLX90614, Corneometer, SevenExcellence,
WristOx2). The circuit is therefore built the standard Simscape way (sources, resistors,
sensors, connection ports/labels).

Assumptions: 19 V board-load model 0.8 A / 15.2 W; U3 buck 90 % and U4 buck 92 %
efficiency; display 1.5 A model; pH meter 10 W at 12 V; camera 22 ohm (0.15 A); MPA 2
0.25 A budget; USB-RS232 and BLE dongle 30 mA each; source/cable/contact resistances
0.02-0.07 ohm; decoupling capacitors, TVS/ESD leakage and fuse cold resistance are
documented but not all simulated in the DC model. The Corneometer CM 825 and the
SevenExcellence pH meter are clinical instruments; their readings are design-level
inputs, not clinically validated by this simulation.
