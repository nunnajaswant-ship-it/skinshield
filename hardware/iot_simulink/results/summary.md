# SkinShield IoT Simulink run summary (v5 handheld)

Generated: 2026-12-28 10:04:37 | MATLAB 26.1.0.3276743 (R2026a) Update 3 | host DESKTOP-CKOCKQL

Checks passed: **49 / 49**

## Hardware circuit v5 (single 19 V input, small I2C sensors)

- 19 V single input J1: 18.9384 V, 1.2322 A (23.34 W total; jack 9-20 V, 4.2 A max)
- 19 V bus after SW1 + F1 3 A: 18.7905 V (I = 1.2322 A, below 3 A hold)
- Jetson J16 DC jack (J7 cable): 18.7511 V, 0.7895 A (board load model 0.8 A = 15.2 W)
- 5 V rail V5_SYS (U3 buck): 4.9548 V, 1.5062 A (2.5 A rating); LED 8.95 mA
- Display DISP_5V (J8 lead): 4.8961 V, 1.4688 A (1.5 A model)
- V3V3_SENS (U1 LDO): 3.3000 V; rail current 23.506 mA (sensor boards 23.496 mA + pull-up/U2 0.010 mA); worst case both I2C lines low 24.910 mA
- U1 dissipation 63.45 mW total (pass 38.90 mW + quiescent 24.55 mW at 4.955 mA; 800 mW package limit)
- Sensor VDD pins: SHT85 3.2999 V, MLX90614 3.2999 V, EZO-pH 3.2998 V, MAX30102 3.2993 V
- Jetson pin1 3.3 V ref V3V3_JET: 3.3000 V, 0.0036 mA (0.1 A limit, logic ref only)
- Camera (IMX219 on J20 CAM0): 3.2925 V, 149.66 mA (0.26 A camera connector limit)
- I2C idle high: JET side SDA/SCL 3.2992 / 3.2992 V; SENS side SDA/SCL 3.2992 / 3.2992 V

## I2C bus rise time

- t30-70 = 0.788 us (formula 0.796 us, limit 1.0 us)

## Data path (baseline -> cellulitis at t=10..15 s)

- Packets at t=5 s: [26.04 55.12 36.9 33.26 32.68 32.7 0.58 0.56 5.42 5.09 0.33 76 97 49 52 -3]
- Packets at t=29 s: [25.91 59.79 38.1 36.58 33.3 32.94 3.28 3.64 6.91 5.29 1.62 107 95 62 50 12]
- Worst-case packet latency budget 533.1 ms

## Checks

| id | pass | value | limit | description |
|---|---|---|---|---|
| HW-1 | 1 | 18.94 | 9..20 V | 19 V jack V19_JACK within 9-20 V DC input spec |
| HW-2 | 1 | 1.232 | <= 4.2 A | 19 V single-input current below 4.2 A jack rating |
| HW-3 | 1 | 18.79 | >= 18.5 V | 19 V bus V19_BUS above 18.5 V (F1/SW1 drop small) |
| HW-4 | 1 | 1.232 | <= 3.0 A | 19 V input current below F1 PTC 3 A hold |
| HW-5 | 1 | 4.955 | 4.75..5.25 V | 5 V system rail V5_SYS within 5 V +-5% |
| HW-6 | 1 | 1.506 | <= 2.5 A | U3 5 V buck load current below 2.5 A module rating |
| HW-7 | 1 | 4.896 | 4.75..5.25 V | Display rail DISP_5V within 5 V +-5% |
| HW-8 | 1 | 1.469 | <= 1.5 A | Display current within 1.5 A design allocation |
| HW-9 | 1 | 3.3 | 3.234..3.366 V | 3.3 V sensor rail V3V3_SENS within 3.3 V +-2% |
| HW-10 | 1 | 3.3 | 3.234..3.366 V | Jetson 3.3 V reference V3V3_JET within 3.3 V +-2% |
| HW-11 | 1 | 18.75 | 9..20 V | Jetson J16 input JET_19V within 9-20 V spec |
| HW-12 | 1 | 0.7895 | <= 4.2 A | Jetson J16 current below 4.2 A DC jack rating |
| HW-13a | 1 | 3.3 | 2.15..5.5 V | SHT85 VDD pin within datasheet limit 2.15..5.5 V |
| HW-13b | 1 | 3.3 | 2.6..3.6 V | MLX90614 (3 V medical) VDD pin within 2.6..3.6 V |
| HW-13c | 1 | 3.3 | 3.0..5.5 V | EZO-pH VDD pin within 3.0..5.5 V supply range |
| HW-13d | 1 | 3.299 | 3.1..3.6 V | MAX30102 VDD pin within 3.1..3.6 V module range |
| HW-14 | 1 | 3.299 | >= 2.31 V | I2C idle high level (both sides) >= 0.7 x VDD |
| HW-15 | 1 | 23.51 | <= 100 mA | 3.3 V sensor rail current (U1 output) below 100 mA design budget |
| HW-16 | 1 | 24.91 | <= 100 mA | Worst-case sensor rail current (both pull-ups low) below 100 mA |
| HW-17 | 1 | 63.45 | <= 800 mW | U1 LDO dissipation below 800 mW package limit |
| HW-18 | 1 | 0.003646 | <= 100 mA | Jetson 40-pin pin1 3.3 V reference current below 0.1 A limit |
| HW-19 | 1 | 8.954 | <= 20 mA | 5 V power LED current below 20 mA |
| HW-20 | 1 | 3.293 | 3.135..3.465 V | Camera 3.3 V pin CAM_3V3 within 3.3 V +-5% |
| HW-21 | 1 | 149.7 | <= 260 mA | Camera connector current below 0.26 A limit |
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
