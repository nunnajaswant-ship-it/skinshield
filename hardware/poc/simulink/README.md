# SkinShield POC v1 - Simulink models (bench POC on the Jetson Nano)

Date: 2026-12-29. MATLAB R2026a Update 3, Simulink, Simscape, Simscape Electrical on the
college PC (DESKTOP-CKOCKQL): `cd scripts` then `matlab -batch "run_all_poc; snap_poc_model"`.

> **STATUS 2026-12-29 - run COMPLETE.** `run_all_poc` rebuilt the three models from the
> scripts, simulated them and passed **35 / 35 checks** (`RUN_ALL_POC_OK 35/35`).
> `results/results.json`, `results/summary.md`, 4 PNG figures and `results/model_poc_circuit.png`
> were regenerated. All values below are measured values from that run (10:46, 2026-12-29).

## What this model set is

The bench proof-of-concept circuit that uses the parts actually in hand:

```
Jetson Nano Dev Kit (5 V 4 A adapter -> DC barrel jack, J48 jumper fitted)
   40-pin header J41:
     pin 1  3V3  -> breadboard + rail V3V3  (3.3 V + 0.05 ohm source)
     pin 6  GND  -> breadboard - rail BB_GND (0.05 ohm return)
     pin 3  I2C1 SDA  -> MAX30100 SDA  (4.7 k pull-up R_SDA to 3V3)
     pin 5  I2C1 SCL  -> MAX30100 SCL  (4.7 k pull-up R_SCL to 3V3)
     pin 7  GPIO9     -> DHT11 DATA    (10 k pull-up R_DHT to 3V3)
     pin 11 GPIO      -> DS18B20 DQ    (4.7 k pull-up R_DQ to 3V3)
     HDMI             -> college PC monitor (own mains power)
   loads on V3V3: DHT11 (2.5 mA), MAX30100 module (5.0 mA avg), DS18B20 (1.5 mA)
   caps: C1 100 uF electrolytic, C2/C3/C4 47 uF electrolytic as built (100 nF nominal) - decoupling, documented, not in the DC model
```

## Models

| Model | Script | What it does |
|---|---|---|
| `SkinShield_POC_Circuit.slx` | `scripts/build_poc_circuit_model.m` | Simscape DC circuit: Jetson 3V3 header source, load resistors, pull-ups, worst-case GY-MAX30100 1.8 V internal pull-ups, pin leaks, 9 voltage probes |
| `SkinShield_POC_I2C.slx` | `scripts/build_poc_i2c_model.m` | RC rise-time model of one I2C line: 3.3 V -> 4.7 k -> 150 pF -> GND |
| `SkinShield_POC_DataPath.slx` | `scripts/build_poc_datapath_model.m` | Data path: truth scenario -> DHT11, DS18B20 (3 spots), MAX30100 HR/SpO2, manual body temperature -> 1 Hz POC packet (10 fields) + status |

`scripts/run_all_poc.m` rebuilds + runs all three, evaluates the 35 checks, writes
`results/` and figures. `scripts/snap_poc_model.m` writes `results/model_poc_circuit.png`.

## Measured values (run 2026-12-29 10:46, 35/35 checks)

- 3V3 rail V3V3 (Jetson pin 1): **3.2995 V**, total **9.313 mA** (design budget 50 mA).
- DHT11 VDD 3.2994 V @ 2.500 mA; MAX30100 VIN 3.2993 V @ 4.999 mA avg; DS18B20 VDD
  3.2995 V @ 1.500 mA.
- Idle highs: SDA 2.5579 V, SCL 2.5579 V (>= 0.7 x 3.3 V = 2.31 V Jetson VIH; worst case
  with the module 4.7 k pull-ups to its internal 1.8 V rail: (3.3 + 1.8)/2 = 2.55 V),
  DHT_DATA 3.2995 V, DQ 3.2995 V.
- Pull-up currents: SDA 0.158 mA + SCL 0.158 mA = 0.316 mA (DQ and DHT_DATA carry only
  leakage, ~0.000 mA).
- Breadboard GND rail shift 0.4656 mV; 50 mA MAX30100 LED pulse droop 5.00 mV
  (50 mA x (0.05 + 0.05) ohm); I2C pull-up low sink 0.702 mA.
- I2C rise time (4.7 k, 150 pF): **0.596 us** (formula 0.597 us, 0.19 % difference);
  limit 1.0 us at 100 kHz Standard-mode. 400 kHz Fast-mode (0.3 us) is NOT met -> run the
  bus at 100 kHz.
- Data path: 31 packets at 0..30 s; max |error| in the stable windows: roomT 1 C (tol 1.5),
  roomRH 1 % (tol 3), bodyT 0.1 C (tol 0.3), lesionT 0.175 C, perilesionalT 0.1625 C,
  contralateralT 0.1375 C (tol 0.5), dPeri 0.2625 C, dContra 0.3125 C (tol 0.8), HR 2 bpm
  (tol 3), SpO2 1 % (tol 2); allOk=1 from t >= 2 s, allOk=0 at t = 0; deltas exact.
- Protocol: 1 s cycle = DS18B20 750 ms + DHT11 read 25 ms + MAX30100 FIFO read 2 ms =
  777 ms; I2C utilisation for the MAX30100 FIFO stream (100 sps, poll 10 Hz) 3.78 %.

## Checks (35)

| Group | IDs | Count |
|---|---|---|
| POC circuit (Simscape DC) | HW-1 .. HW-15 | 15 |
| I2C rise time | I2C-1 .. I2C-4 | 4 |
| Data path (10 fields + status + deltas) | DP-0, DP-01..DP-10, DP-S1, DP-S2, DP-D1 | 14 |
| Protocol budget | PB-1, PB-2 | 2 |

Full table with values and limits: `results/summary.md` (and `results/results.json`).

## Files

```
README.md                 this file
docs/MODEL_SPEC.md        POC model specification: architecture, values, measured results, limits
data/port_map.csv         net -> connected pins -> measured value
data/sensor_specs.csv     device, interface, supply/current limits, source
scripts/build_poc_*.m     model builders (circuit, I2C, datapath)
scripts/run_all_poc.m     runs + checks + results + figures
scripts/snap_poc_model.m  schematic PNG
results/                  results.json, summary.md, fig_poc_hw.png, fig_poc_i2c.png,
                          fig_poc_datapath_temps.png, fig_poc_datapath_vitals.png, model_poc_circuit.png
SkinShield_POC_*.slx       the 3 models rebuilt by the run
```

## Assumptions

- Jetson 3V3 header: 3.3 V source + 0.05 ohm (pin + trace); pin 6 GND return 0.05 ohm.
  NVIDIA does not publish a 3V3 header current limit for the Jetson Nano dev kit; the
  50 mA design budget is our own (measured load 9.31 mA).
- DHT11 = 2.5 mA max while measuring (datasheet); MAX30100 module = 5.0 mA average
  (1.0 mA quiescent: chip IDD 600 uA typ / 1200 uA max at 1.8 V + two LDOs; plus 4.0 mA
  LED average: 25 mA pulses, 1.6 ms, 50 sps, red + IR); DS18B20 = 1.5 mA max active.
- Worst-case GY-MAX30100 on-board I2C pull-ups: 4.7 k to the module internal 1.8 V rail
  (some boards pull to 3.3 V -> idle 3.3 V, still valid). External R_SDA/R_SCL 4.7 k are
  fitted in both cases.
- Bus capacitance 150 pF (breadboard jumpers + module + pin capacitance).
- Capacitors C1-C4, the 100 uF bulk and the decoupling caps are documented but not in the
  DC operating-point model; the 50 mA LED pulse droop is computed from the source/return
  resistance.
- DHT11 is a hobby-grade sensor, MAX30100 + Jetson algorithm is a prototype optical
  HR/SpO2 path: this is a design-level POC simulation, not a clinical validation.
