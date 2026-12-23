# SkinShield IoT Simulink run summary

Generated: 2026-12-23 12:00:37 | MATLAB 26.1.0.3276743 (R2026a) Update 3 | host DESKTOP-CKOCKQL

Checks passed: **37 / 37**

## Hardware circuit (DC operating point)

- 5 V adapter 5.000 V -> VBUS 4.861 V (1.983 A adapter current)
- V3V3_SENS (U1 LDO) 3.3000 V; sensor load 4.103 mA; worst case 5.508 mA; U1 dissipation 6.41 mW
- Sensor VDD pins: SHT85 3.2999 V, MLX90614 3.2999 V, TMP117 3.3000 V, MAX30205 3.3000 V
- I2C idle high: JET side SDA/SCL 3.2992 / 3.2992 V; SENS side SDA/SCL 3.2992 / 3.2992 V
- Jetson 3.3 V reference pin V3V3_JET 3.3000 V

## I2C bus rise time

- t30-70 = 0.788 us (formula 0.796 us, limit 1.0 us)

## Data path (baseline -> cellulitis at t=10..15 s)

- Packets at t=5 s: [26.04 55.12 36.9 33.26 32.68 32.7 0.58 0.56 5.42 5.09 0.33 76 97 49 52 -3]
- Packets at t=29 s: [25.91 59.79 38.1 36.58 33.3 32.94 3.28 3.64 6.91 5.29 1.62 107 95 62 50 12]
- Worst-case packet latency budget 533.1 ms

## Checks

| id | pass | value | limit | description |
|---|---|---|---|---|
| HW-1 | 1 | 4.861 | 4.75..5.25 V | 5 V bus VBUS_5V at Jetson input within USB 5 V +-5% |
| HW-2 | 1 | 3.3 | 3.234..3.366 V | 3.3 V sensor rail V3V3_SENS (U1 LDO output) within 3.3 V +-2% |
| HW-3a | 1 | 3.3 | 2.15..5.5 V | SHT85 VDD pin within datasheet limit 2.15..5.5 V |
| HW-3b | 1 | 3.3 | 2.6..3.6 V | MLX90614 (3 V medical) VDD pin within 2.6..3.6 V |
| HW-3c | 1 | 3.3 | 1.7..5.5 V | TMP117 VDD pin within 1.7..5.5 V |
| HW-3d | 1 | 3.3 | 2.7..3.3 V | MAX30205 VDD pin within 2.7..3.3 V |
| HW-4 | 1 | 3.299 | >= 2.31 V | I2C idle high level (both sides) >= 0.7 x VDD |
| HW-5 | 1 | 1.983 | <= 4 A | 5 V input current below 4 A adapter rating |
| HW-6 | 1 | 4.103 | <= 100 mA | 3V3 sensor rail load current below 100 mA design budget |
| HW-7 | 1 | 6.406 | <= 800 mW | U1 LDO dissipation below 800 mW package limit |
| HW-8 | 1 | 5.508 | <= 100 mA | Worst-case sensor rail current (both pull-ups low) below 100 mA |
| HW-9 | 1 | 3.3 | 3.234..3.366 V | Jetson 3.3 V reference pin (V3V3_JET) within 3.3 V +-2% |
| I2C-1 | 1 | 0.7878 | <= 1.0 us | I2C 30-70% rise time within 100 kHz Standard-mode limit (1 us) |
| I2C-2 | 1 | 3.284 | 3.234..3.366 V | I2C line settles to 3.3 V +-2% |
| I2C-3 | 1 | 1.093 | <= 5 % | Simulated rise time matches 0.8473*R*C formula within 5% |
| DP-0 | 1 | 31 | 31 packets | Packets logged at every integer second 0..30 s (31 packets) |
| DP-01 | 1 | 0.1 | <= 0.5 | max |error|: roomT_C (stable windows) |
| DP-02 | 1 | 0.75 | <= 2.5 | max |error|: roomRH_pct (stable windows) |
| DP-03 | 1 | 0.1 | <= 0.3 | max |error|: bodyT_C (stable windows) |
| DP-04 | 1 | 0.2 | <= 0.5 | max |error|: lesionT_C (stable windows) |
| DP-05 | 1 | 0.18 | <= 0.5 | max |error|: perilesionalT_C (stable windows) |
| DP-06 | 1 | 0.18 | <= 0.5 | max |error|: contralateralT_C (stable windows) |
| DP-07 | 1 | 0.24 | <= 1 | max |error|: delta_perilesional_C (stable windows) |
| DP-08 | 1 | 0.32 | <= 1 | max |error|: delta_contralateral_C (stable windows) |
| DP-09 | 1 | 0.02 | <= 0.05 | max |error|: pH_lesion (stable windows) |
| DP-10 | 1 | 0.02 | <= 0.05 | max |error|: pH_reference (stable windows) |
| DP-11 | 1 | 0.03 | <= 0.1 | max |error|: delta_pH (stable windows) |
| DP-12 | 1 | 2 | <= 4 | max |error|: heart_rate_bpm (stable windows) |
| DP-13 | 1 | 1 | <= 2 | max |error|: SpO2_pct (stable windows) |
| DP-14 | 1 | 1 | <= 4 | max |error|: hydration_lesion_au (stable windows) |
| DP-15 | 1 | 0 | <= 4 | max |error|: hydration_reference_au (stable windows) |
| DP-16 | 1 | 1 | <= 8 | max |error|: hydration_delta_au (stable windows) |
| DP-S1 | 1 | 1 | 1 | All packets valid (allOk=1) from t>=2 s (all channels captured) |
| DP-S2 | 1 | 0 | 0 | Validator reports invalid before manual channels are captured (t=0) |
| DP-D1 | 1 | 0 | <= 1e-9 | Delta fields equal parent field differences (exact propagation) |
| PB-1 | 1 | 0.252 | <= 5 % | I2C bus utilisation below 5 % of the 1 s cycle |
| PB-2 | 1 | 533.1 | <= 1000 ms | Worst-case packet latency below 1 s cycle |
