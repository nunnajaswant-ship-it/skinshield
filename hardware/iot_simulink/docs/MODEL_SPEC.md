# SkinShield IoT Sensor Wing - Model Specification (v5 handheld: single 19 V input, small I2C sensors)

Date: 2026-12-27 (v5), MATLAB run 2026-12-28
Tools: MATLAB R2026a Update 3, Simulink, Simscape, Simscape Electrical (build host:
DESKTOP-CKOCKQL). Run scripts in `scripts/`, results in `results/`.

> STATUS 2026-12-28: v5 is synced and simulated. `scripts/build_hardware_circuit_model.m`
> and `scripts/run_all.m` implement this spec; `matlab -batch "run_all; snap_model"` on
> DESKTOP-CKOCKQL finished with RUN_ALL_OK 49/49 checks (2026-12-28 10:04), rebuilt the
> three `.slx` models and regenerated `results/` (results.json, summary.md, figures,
> model_hardware_circuit.png). Values in section 4 are measured values from that run.

## 1. Scope

Final reference circuit for the handheld SkinShield device - single 19 V input, SIB
power distribution, I2C sensor interface, camera and display - covering every reading
in the SkinShield table:

1. Room temperature + humidity: SHT85 (I2C 0x44) on J3.
2. Skin temperature (lesion / perilesional / contralateral): MLX90614 3 V medical (I2C 0x5A) on J4.
3. Body temperature: manual entry (user's own thermometer; no device component).
4. Skin surface pH (lesion + normal skin): EZO-pH board (I2C 0x63) + flat-surface pH electrode on J5.
5. Heart rate + SpO2: MAX30102 breakout (I2C 0x57) on J6.
6. Image: Raspberry Pi Camera Module v2 (IMX219) on CSI J20 CAM0.
7. UI display: 7-inch 1024x600 HDMI monitor on DisplayPort J8 (DP++) via DP-to-HDMI.

Removed in v5 (compared with v4): hydration (optional) and its Corneometer CM 825 +
MPA 2; the SevenExcellence bench pH meter + InLab Surface Pro-ISM electrode + USB-RS232;
Nonin WristOx2 3150 + BLE dongle; TMP117; MAX30205; Exergen 740; U4 12 V buck + J9.
Reason: the user needs a handheld device - only small, skin-usable, Jetson-compatible
sensors for the readings above.

## 2. Architecture

```
SINGLE 19 V INPUT
  PS1 (19 V 3.42 A, 65 W) -> J1 19 V jack -> SW1 switch (0.02) -> F1 PTC 3 A (0.05) -> V19_BUS
      |-- D1 TVS SMBJ18A, C1 100 uF/35 V, C2 100 nF
      |-- J7 --(0.05 cable)--> JET_19V -> Jetson J16 DC jack (board load 23.75 ohm = 0.8 A)
      |-- U3 19 V -> 5 V buck 2.5 A (D24V22F5, 0.03 ohm) -> V5_SYS
              |-- J8 --(0.04)--> DISP_5V -> display (3.333 ohm = 1.5 A model)
              |-- U1 AMS1117-3.3 LDO (Rq 1000, Rpass 70.4, 0.05 ohm) -> V3V3_SENS
              |       |-- C9 22 uF, C10 100 nF, Rpu_SDA_B / Rpu_SCL_B 4.7 k -> SDA_B / SCL_B
              |       |-- U2 VCCB
              |       |-- J3 VDD -> SHT85 (2200 ohm = 1.5 mA)
              |       |-- J4 VDD -> MLX90614 (1650 ohm = 2.0 mA)
              |       |-- J5 VDD -> EZO-pH (660 ohm = 5.0 mA)
              |       |-- J6 VDD -> MAX30102 (220 ohm = 15 mA avg)
              |       +-- (C11 100 nF VCCA on V3V3_JET)
              +-- R_LED 330 ohm + LED1 (2.0 V) -> GND  (~9 mA)

JETSON 40-PIN via J2 harness (4 wires)
  pin 1 3.3 V -> V3V3_JET (U2 VCCA logic reference only; Rpu_SDA_A/Rpu_SCL_A 4.7 k; C11 100 nF)
  pin 3 SDA1 -> SDA_JET -> U2 SDA_A      pin 5 SCL1 -> SCL_JET -> U2 SCL_A      pin 6 GND
  pin 2 5 V: NOT USED
  U2 TXS0108E: A side SDA_JET / SCL_JET (VCCA = V3V3_JET), B side SDA_B / SCL_B (VCCB = V3V3_SENS)
      -> Rs_SDA 33 ohm -> SDA_SENS -> D2 ESD -> J3-J6 SDA
      -> Rs_SCL 33 ohm -> SCL_SENS -> D3 ESD -> J3-J6 SCL

PH ELECTRODE
  Flat-surface combination pH electrode (BNC coax) -> EZO-pH BNC socket (J5 signal path)

JETSON HOST PORTS
  J20 CAM0 -> 3.3 V camera connector (CAM_3V3) -> IMX219 (22 ohm = 0.15 A) + CSI ribbon
  J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter -> 7 in HDMI monitor (power from SIB J8)
  USB-A x4: free (no USB instrument); USB-C: data only, not a power input
```

## 3. Component values used in the model

| Block | Model | Value | Note |
|---|---|---|---|
| PS1 | subsystem | 19 V + 0.05 ohm | 19 V 65 W adapter, single input |
| J1, SW1, F1 | resistors | 0.05 / 0.02 / 0.05 ohm | jack contact, switch, PTC 3 A cold |
| D1 | resistor | 1e7 ohm | TVS SMBJ18A off-state leakage |
| U3 buck | subsystem | 5 V source + 0.03 ohm; input draw equivalent R = V19_BUS^2 / P_in (P_in = P_out / 0.90) | design equivalent 42.45 ohm |
| J7 + 19 V cable | resistor | 0.05 ohm | to Jetson DC_IN |
| Jetson board load | resistor | 23.75 ohm | 0.8 A at 19 V = 15.2 W |
| J8 + display lead | resistor | 0.04 ohm | to DISP_5V |
| DISP | resistor | 3.333333 ohm | 1.5 A at 5 V |
| U1 LDO | subsystem | 3.3 V source + 0.05 ohm; Rq 1000 ohm IN-GND; Rpass 70.4 ohm IN-OUT | pass 70.4 ohm = (V5_SYS - 3.3 V) / 23.5 mA; rail 23.51 mA, input 28.46 mA |
| R_LED + LED1 | resistor + diode | 330 ohm + 2.0 V drop | ~9 mA |
| Rpu_* | resistor | 4700 ohm | 4 I2C pull-ups (A and B side, SDA and SCL) |
| Rs_* | resistor | 33 ohm | series protection SDA/SCL |
| D2, D3 | resistor | 1e7 ohm | ESD diodes (off-state leakage) |
| J2 | 4-pin harness | connection labels | 3V3 -> V3V3_JET; SDA1 -> SDA_JET; SCL1 -> SCL_JET; GND |
| J3-J6 | 4-pin connectors | 0.05 ohm/pin | VDD, SDA, SCL, GND |
| SHT85 | subsystem | 2200 ohm | 1.5 mA at 3.3 V; 1 Gohm SDA/SCL leaks |
| MLX90614 | subsystem | 1650 ohm | 2.0 mA at 3.3 V; 1 Gohm SDA/SCL leaks |
| EZO-pH | subsystem | 660 ohm | 5.0 mA at 3.3 V; 1 Gohm SDA/SCL leaks |
| MAX30102 | subsystem | 220 ohm | 15 mA average at 3.3 V (LED pulses <=50 mA not modelled separately) |
| CAM | subsystem | 22 ohm | 0.150 A at 3.3 V from Jetson J20 |

## 4. Measured values (MATLAB R2026a Update 3 run, 2026-12-28 10:04, 49/49 checks)

- 19 V single input: V19_JACK 18.9384 V, V19_BUS 18.7905 V; I = 1.2322 A (23.34 W
  total). Drop J1+SW1+F1 = 0.1479 V; F1 drop 0.0616 V (1.2322 A < 3 A hold).
- Jetson JET_19V 18.7511 V @ 0.7895 A (14.80 W; 0.8 A / 15.2 W board-load model).
- V5_SYS 4.9548 V @ 1.5062 A source current (7.46 W out, 8.32 W in, 0.4427 A at 19 V,
  89.7 % model efficiency); DISP_5V 4.8961 V @ 1.4688 A; LED 8.95 mA; U1 input 28.46 mA
  (pass 23.51 mA + quiescent 4.955 mA).
- V3V3_SENS 3.3000 V; rail current 23.506 mA (sensor boards 23.496 mA: SHT85 1.5 +
  MLX90614 2.0 + EZO-pH 5.0 + MAX30102 15.0 mA, plus pull-up/U2 0.010 mA); worst case
  24.910 mA (both I2C lines low); U1 dissipation 63.45 mW total (pass 38.90 mW +
  quiescent 24.55 mW); V3V3_JET 3.3000 V (3.6 uA).
- Sensor VDD pins: SHT85 3.2999 V, MLX90614 3.2999 V, EZO-pH 3.2998 V, MAX30102 3.2993 V.
- I2C idle high: SDA_JET 3.2992 V, SCL_JET 3.2992 V, SDA_SENS 3.2992 V, SCL_SENS 3.2992 V;
  rise time 0.7878 us (formula 0.7965 us, 1.09 % difference; 4.7 k / 200 pF, limit 1.0 us).
- Camera CAM_3V3 3.2925 V @ 149.66 mA (0.26 A camera-connector budget).
- Data path: 31 packets; max errors in the stable windows roomT 0.1 C, roomRH 0.75 %,
  bodyT 0.1 C, lesionT 0.2 C, perilesional/contralateral 0.18 C, delta T 0.24/0.32 C,
  pH 0.02, delta pH 0.03, HR 2 bpm, SpO2 1 %; all valid from t >= 2 s; delta fields exact;
  I2C utilisation 0.252 %; worst-case packet latency 533.1 ms.

## 5. Limits checked

| Limit | Source | Check (measured) |
|---|---|---|
| Jetson J16 9-20 V, 4.2 A max | NVIDIA carrier board spec | 18.751 V @ 0.7895 A |
| Jetson 40-pin pin 2 5 V 0.5 A max | NVIDIA Table 5-3 | not connected |
| Jetson 40-pin pin 1 3.3 V 0.1 A max | NVIDIA Table 5-3 | 3.6 uA |
| Camera connector 3.3 V 0.26 A max | NVIDIA Table 5-3 | 149.66 mA |
| USB-A 0.5 A per stacked connector | NVIDIA Table 5-3 | all four free |
| Display 5 V +-5 % | 7 in monitor 5 V input | 4.8961 V (2.1 % low) |
| U3 5 V 2.5 A max | D24V22F5 | 1.5062 A (60 %) |
| F1 3 A hold | PTC 30 V class | 1.2322 A (41 %) |
| SHT85 VDD 2.15-5.5 V, 1.5 mA max | datasheet | 3.2999 V, 1.5 mA |
| MLX90614 3 V VDD 2.6-3.6 V, 2.0 mA max | datasheet | 3.2999 V, 2.0 mA |
| EZO-pH VDD 3.3-5.0 V, 10 mA budget | EZO-pH documentation | 3.2998 V, 5.0 mA |
| MAX30102 3.3 V module, LED pulses <=50 mA | MAX30102 module documentation | 3.2993 V; 15 mA avg, C7 10 uF + C9 22 uF + 800 mA LDO cover pulses |
| I2C rise time <= 1.0 us | 100 kHz Standard-mode | 0.788 us |
| I2C addresses unique | - | 0x44, 0x5A, 0x57, 0x63 |

## 6. Data path and protocol budget (model unchanged; re-run and passing 2026-12-28)

- `SkinShield_DataPath.slx`: Ts 0.25 s, 30 s, baseline -> cellulitis; 31 packets of 16
  skinshield.iot.v1 fields + 6 status; all 16 fields inside tolerance in the stable
  windows (max |error| values in section 4); exact delta propagation; valid from t >= 2 s.
  Body temperature is a manual-entry channel (operator's own thermometer); pH comes from
  the EZO-pH at ~1-2 Hz; SHT85/MLX90614/MAX30102 at 1 Hz. Hydration fields (14-16) remain
  in the unchanged 16-field packet schema/model as optional channels; the hydration
  sensor itself was removed from the device in v5 and these fields are unused.
- Protocol: I2C 100 kHz, SHT85 10 bytes + MLX90614 3x6 bytes = 252 bits = 2.52 ms/cycle
  (0.252 %); UART 9600 8N1 15-byte line = 15.6 ms at 2 Hz; BLE interval 30 ms; worst
  packet latency 533.1 ms < 1 s (PB-1, PB-2 pass).

## 7. Assumptions

- Buck converter modelled as an ideal 5 V source behind 0.03 ohm with an equivalent
  input resistor for its input power (90 % efficiency). The real module also needs its
  input/output capacitors (C3-C6) - documented, not in the DC model.
- Decoupling capacitors C1-C11, TVS/ESD leakage and PTC cold resistance are documented
  but not all simulated in the DC operating point.
- The four sensor boards, camera and display are supply-equivalent loads; MAX30102 LED
  pulses are averaged (15 mA) with the ripple left to C7/C9 and the LDO headroom.
- MAX30102 is a raw optical PPG front end: HR/SpO2 algorithms run on the Jetson; it is
  not a certified medical oximeter. EZO-pH accuracy assumes 2-point calibration (pH
  4.01/7.00) and temperature compensation from the MLX90614 skin temperature; one
  flat-surface electrode is used for both skin sites. JetPack 6.x includes the IMX219
  driver; enable CAM0 with jetson-io.py if needed.

## 8. References

- NVIDIA Jetson Orin Nano Developer Kit user guide + carrier board specification
  SP-11324-001 (power jack, 40-pin header table, CSI, DisplayPort, USB) - checked 2026-12-26.
- Sensirion SHT85; Melexis MLX90614; Maxim MAX30102 + SparkFun Qwiic / MH-ET LIVE
  MAX30102 breakout documentation; Atlas Scientific EZO-pH documentation; flat-surface
  combination pH electrode documentation; Raspberry Pi Camera Module v2 / Sony IMX219;
  Pololu D24V22F5 regulator documentation - researched 2026-12-27.
- SkinShield digital twin packet schema: IOT_SENSOR_SIMULATION/index.html.
