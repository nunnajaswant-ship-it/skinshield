# SkinShield IoT Sensor Wing - Model Specification

Date: 2026-12-23
Tools: MATLAB R2026a Update 3 (26.1.0.3276743), Simulink, Simscape, Simscape Electrical.
Host: DESKTOP-CKOCKQL (college PC). Run scripts in `scripts/`, results in `results/`.

## 1. Scope

Build the hardware body of the SkinShield IoT sensor wing as a Simulink/Simscape
Electrical circuit and an end-to-end data-path simulation:

1. 5 V input and distribution to the Jetson Orin Nano dev kit.
2. 3.3 V sensor rail from the Jetson 40-pin header (pin 1) through breadboard
   wiring to four sensor breakout boards, with I2C1 (pin 3 SDA1, pin 5 SCL1) and
   pull-ups, all pins at their datasheet voltage limits and common ground.
3. Optional sensor boards TMP117 and MAX30205 on the same bus.
4. I2C1 bus electrical rise-time check for the 4.7 k / 200 pF budget.
5. Data path: sensor behaviour -> 1 Hz packet (skinshield.iot.v1 numeric fields),
   quality flags and measured-vs-truth checks.

Non-goals: no changes to the 37-class image model or the Jetson app; no clinical
validation claims; no PCB layout or EMI/ESD sign-off.

## 2. Architecture

```
 5 V 4 A USB-C adapter (5.000 V)
   |  USB-C cable + connector (0.05 ohm budget)
   +--> VBUS 4.90 V (measured)
   |      |- Jetson Orin Nano board load      5.0 V / 1.5 A  (3.333 ohm)
   |      |- USB camera                       5.0 V / 0.5 A  (10 ohm)
   |      |- USB peripheral (serial adapter)  5.0 V / 30 mA  (166.7 ohm)
   |      +- Jetson Orin Nano 40-pin header (block Jetson_OrinNano_40pin)
   |           |- pin 1  P1_3V3 : 3.3 V regulator + 0.05 ohm -> 0.05 ohm jumper -> 3V3 rail
   |           |- pin 6  P6_GND : 0.05 ohm jumper -> GND rail (return)
   |           |- pin 3  P3_SDA1 -> SDA1 line
   |           +- pin 5  P5_SCL1 -> SCL1 line
   |  (USB-A -> camera; USB -> SevenExcellence pH meter data; HDMI -> display)
   |
 3V3 rail (3.2994 V measured)
   |- 4.7 k pull-up -> SDA1 line     (0.788 us rise with 200 pF)
   |- 4.7 k pull-up -> SCL1 line
   |- 0.10 ohm wire -> SHT85_Board   VDD   (load 1.5 mA max)   pins: VDD SDA SCL / VSS
   |- 0.10 ohm wire -> MLX90614_Board VDD  (load 2.0 mA max)   pins: VDD SDA SCL / VSS
   |- 0.10 ohm wire -> TMP117_Board  VDD   (load 3.5 uA avg)   pins: VDD SDA SCL / VSS
   +- 0.10 ohm wire -> MAX30205_Board VDD  (load 0.6 mA budget) pins: VDD SDA SCL / VSS

 SDA1 / SCL1 lines: Jetson pin 3 / pin 5, 4.7 k pull-ups to 3V3 rail, and the
 SDA / SCL pins of all four sensor boards.
 Every board VSS pin -> GND rail (reference).
```

Port map (full list in `data/port_map.csv`): Jetson 40-pin header pin 1 = 3V3
supply, pin 2/4 = 5 V (not used by the 3.3 V sensors), pin 3 = I2C1 SDA1,
pin 5 = I2C1 SCL1, pin 6 = GND. All sensor boards sit in parallel on the bus.

## 3. Device data (see data/sensor_specs.csv for the machine-readable table)

| Device | Interface / addr | VDD range | Supply current | Accuracy / resolution | Source |
|---|---|---|---|---|---|
| SHT85 | I2C 0x44 | 2.15-5.5 V | 600 uA typ, 1500 uA max measurement; avg 1.7 uA at 1 Hz | +-1.5 %RH, +-0.1 C typ; 0.01 / 0.01 resolution | Sensirion SHT85 datasheet (downloaded) |
| MLX90614 (3 V medical D) | SMBus/I2C 0x5A | 2.6-3.6 V | 1.3 mA typ, 2 mA max; sleep max 5 uA | +-0.2 C medical body range; 0.02 C resolution | Melexis MLX90614 datasheet (downloaded) |
| TMP117 | I2C 0x48 | 1.7-5.5 V | 3.5 uA average at 1 Hz conversion | +-0.1 C max (-20..50 C); 0.0078 C LSB | TI TMP117 datasheet (downloaded) |
| MAX30205 (optional) | I2C default 0x48 | 2.7-3.3 V | 0.6 mA budget allocation | not used numerically | design budget |
| Exergen 740 | manual entry | battery | n/a | body temperature | Exergen datasheet (downloaded) |
| InLab Surface Pro-ISM + SevenExcellence | USB / RS232 / Ethernet | mains | n/a | pH lesion + reference | Mettler datasheets (downloaded) |
| Nonin WristOx2 3150 | BLE / USB | internal battery | n/a | HR + SpO2 | Nonin whitepaper (downloaded) |
| Corneometer CM 825 (optional) | manual / PC export | mains | n/a | hydration a.u. | optional channel |

Note: TMP117 and MAX30205 share the 0x48 default address; fit only one, or use
the TMP117 address strap to move it to 0x49.

## 4. Circuit model (SkinShield_Hardware_Circuit.slx)

Blocks: Simscape Electrical DC Voltage Source (V5 = 5.0 V), Resistors (cable,
board loads, jumpers, pull-ups, sensor loads), Electrical Reference, Solver
Configuration, Voltage Sensor + PS-Simulink Converter + To Workspace probes,
and subsystem board blocks built from `nesl_utility/Connection Port` + Resistor:
`Jetson_OrinNano_40pin` (left: Pin1_3V3, Pin3_SDA1, Pin5_SCL1; right:
Pin6_GND; internal 3.3 V source through Rint 0.05 ohm, 1 Gohm pin leak paths),
`SHT85_Board` (P2_VDD, P4_SDA, P1_SCL left; P3_VSS right),
`MLX90614_Board` (P3_VDD, P2_SDA, P1_SCL left; P4_VSS right),
`TMP117_Board` (P5_VDD, P6_SDA, P1_SCL left; P2_GND right),
`MAX30205_Board` (VDD, SDA, SCL left; GND right)
(each: Rload = 3.3 V / Iload from VDD to VSS; 1 Gohm leak from SDA and SCL to VSS).
Pin names follow the downloaded datasheets: SHT85 1 SCL / 2 VDD / 3 VSS / 4 SDA;
MLX90614 TO-39 1 SCL-Vz / 2 SDA-PWM / 3 VDD / 4 VSS; TMP117 WSON-6 1 SCL / 2 GND /
5 V+ / 6 SDA. Subsystem `ShowPortLabels = FromPortBlockName` makes the pin names
visible on the schematic; net labels V3V3_RAIL, I2C1_SDA1, I2C1_SCL1, GND, VBUS_5V
and annotation notes with the pin limits are placed on the sheet.

Parameters:
- R_cable 0.05 ohm; R_jetson 3.333 ohm (1.5 A); R_cam 10 ohm (0.5 A);
  R_usb 166.67 ohm (30 mA); I_5V = (5 - V_BUS) / 0.05.
- Rint 0.05 ohm; R_w3v3 header jumper 0.05 ohm; R_wgnd 0.05 ohm; R_wire 0.10 ohm
  per sensor branch; Rpu 4.7 k on SDA and SCL; Rleak 1 Gohm per pin (simulator
  DC path, no physical effect).
- Loads: Rload.sht = 2200 ohm (1.5 mA), Rload.mlx = 1650 ohm (2.0 mA),
  Rload.tmp = 942857 ohm (3.5 uA), Rload.max = 5500 ohm (0.6 mA).

Nominal analytic predictions (and simulated values):
- I_5V = 5/(R_cable + parallel loads): 1.990 A -> V_BUS = 5 - 1.990*0.05 = 4.9005 V (sim 4.9005 V).
- 3V3 load current = 1.5 + 2.0 + 0.0035 + 0.6 mA = 4.1035 mA (plus nA leaks).
- Drop 3.3 V -> rail = I*(Rint + R_w3v3 + R_wgnd) = 4.1035 mA * 0.15 ohm = 0.6155 mV
  -> 3.29938 V (sim 3.29939 V).
- Board VDD drop = I_board * 0.10 ohm: SHT85 0.150 mV, MLX 0.200 mV, TMP 0.35 uV,
  MAX 0.060 mV.
- Idle I2C lines = 3V3 rail - pull-up current through pin leaks (~nA) -> 3.2993 V.

Voltage limit checks (datasheet):
- SHT85: 3.299 V in 2.15..5.5 V
- MLX90614 (3 V): 3.299 V in 2.6..3.6 V
- TMP117: 3.299 V in 1.7..5.5 V
- MAX30205: 3.299 V in 2.7..3.3 V
- I2C idle high: >= 0.7 * VDD (2.31 V); 3.299 V.

## 5. Worst-case power model (SkinShield_PowerPorts.slx)

Same 3V3 rail logic but with worst-case static assumptions: pull-ups counted as
2 x 3.3 V / 4.7 k = 1.404 mA (both lines held low), 10 mohm shunt before the
branch wires. Total = 5.507 mA; port voltage min = 3.299745 V; worst drop
0.255 mV; all ports within 3.3 V +-2 %. Used as the conservative power budget.

## 6. I2C rise-time model (SkinShield_I2C_Bus.slx)

3.3 V source -> 4.7 k pull-up -> bus node (capacitor 200 pF to GND) -> voltage
probe. Simulation 5 us, MaxStep 10 ns.
Rise time 30 % -> 70 % of VDD: t_r = 0.8473 * R * C = 0.8473 * 4700 * 200 pF
= 0.796 us (limit 1.0 us for Standard-mode 100 kHz I2C). Measured 0.788 us
(1.1 % from formula). Bus capacitance budget 200 pF (board pins + 20 cm wiring).
If a faster bus (400 kHz, limit 300 ns) is needed later, use 1.5 k pull-ups or
lower bus capacitance.

## 7. Data-path model (SkinShield_DataPath.slx)

Sample time 0.25 s, fixed-step discrete solver, 30 s. Blocks (MATLAB Function
blocks with Stateflow EMChart, plus Simulink From Workspace/Demux/Digital Clock/
To Workspace):

- `truth` From Workspace reads `truth_ts` (30 s, 100 Hz grid, 12 columns):
  roomT, roomRH, lesionT, periT, contraT, bodyT, pH_L, pH_R, HR, SpO2, hydL, hydR.
- Scenario: baseline for t <= 10 s; cosine transition 10-15 s; cellulitis
  15-30 s. Presets from the SkinShield digital twin packet schema:
  baseline [26, 55, 33.2, 32.8, 32.7, 36.8, 5.4, 5.1, 76, 98, 48, 52];
  cellulitis [26, 60, 36.6, 33.4, 32.8, 38.2, 6.9, 5.3, 108, 96, 62, 50].
- `SHT85`: first-order (tau_T 1.0 s, tau_RH 1.5 s) + uniform noise +-0.10 C /
  +-0.75 %RH + resolution 0.01.
- `MLX90614`: 3 spot channels, tau 0.20 s, noise +-0.20 C, resolution 0.02 C.
- `PhMeter`: lesion + reference, tau 0.70 s, noise +-0.02 pH, resolution 0.01.
- `PulseOx`: integer HR noise +-2 bpm, SpO2 noise +-1 %.
- `Exergen`: manual capture at t = 1.0 s and t = 18.0 s, noise +-0.1 C, 0.1 C
  resolution, valid flag after first capture.
- `Hydration` (optional): capture at t = 1.5 s and 18.0 s, noise +-2 a.u.,
  integer, valid flag after first capture.
- `Assembly`: builds the 16 skinshield.iot.v1 numeric fields and a 6-value
  status: [allOk; channelsOk; bodyOk; hydrationOk; rangeOk; tNow]:
  packet order = [roomT, roomRH, bodyT, lesionT, perilesionalT, contralateralT,
  dPeri, dContra, pH_lesion, pH_reference, dPH, HR, SpO2, hyd_lesion,
  hyd_reference, dHyd].
- Plausibility ranges: roomT 5..50 C, RH 0..100 %, skin T 20..45 C, pH 0..14,
  HR 30..220, SpO2 50..100, hydration 0..100; body 30..45 C.
- Checks: 31 packets (t = 0..30 at 1 Hz), max errors in stable windows
  (t 4..9 and 21..29) vs truth, flags, exact delta propagation.

## 8. Protocol budget (computed in run_all, not from a transient)

- I2C 100 kHz Standard-mode: bit 10 us; frame estimate per cycle: SHT85 10 bytes
  (addr+cmd 3, read addr + 6 data) = 90 bits; MLX90614 3 x 6 bytes = 162 bits;
  total 252 bits = 2.52 ms -> utilisation 0.252 % of a 1 s cycle. With optional
  TMP117/MAX30205 (2 x 5 bytes) total 3.42 ms.
- SHT85 conversion 15 ms (high repeatability).
- UART pH (9600 8N1, 15-byte line): 15.6 ms per frame, meter at 2 Hz -> worst
  wait 500 ms + 15.6 ms.
- BLE WristOx2: connection interval 30 ms.
- Worst-case packet latency = 15 + 2.52 + max(500 + 15.6, 30) = 533 ms < 1 s.

## 9. Assumptions

- Wire/connector resistances are budgets: USB-C cable 0.05 ohm, jumpers
  0.05-0.10 ohm, onboard regulator output + trace 0.05 ohm.
- 5 V loads: Jetson board 1.5 A (includes the 3V3 header supply), camera 0.5 A,
  USB peripheral 30 mA; adapter 5 V 4 A.
- 3V3 header supply budget 100 mA (design budget; actual load 4.1 mA).
- Bus capacitance 200 pF; pull-ups 4.7 k (both lines); I2C clock 100 kHz.
- Sensor behaviour parameters (noise, tau, resolution) approximate typical
  datasheet values; they test the data path and packet logic, not clinical
  accuracy.

## 10. References

- Sensirion SHT85 datasheet (download: see IOT_SONSOR WING lit papers/sensor_docs)
- Melexis MLX90614 datasheet
- Texas Instruments TMP117 datasheet
- Maxim MAX30205 product page (HTML capture; vendor PDF blocked)
- Exergen TemporalScanner 740 datasheet
- Mettler Toledo InLab Surface Pro-ISM datasheet
- Nonin WristOx2 3150 white paper
- SkinShield digital twin packet schema and presets: IOT_SENSOR_SIMULATION/index.html
- MathWorks docs: Simscape Electrical, Stateflow EMChart; support package notes in README
