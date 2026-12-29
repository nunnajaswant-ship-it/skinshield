# SkinShield POC v1 Simulink run summary (bench POC on Jetson Nano)

Generated: 2026-12-29 10:46:29 | MATLAB 26.1.0.3276743 (R2026a) Update 3 | host DESKTOP-CKOCKQL

Checks passed: **35 / 35**

## POC circuit (Simscape DC: 3V3 from Jetson pin 1, GND pin 6)

- 3V3 rail V3V3: 3.2995 V, total current 9.313 mA (design budget 50 mA)
- DHT11 VDD pin 3.2994 V, 2.500 mA; MAX30100 VIN pin 3.2993 V, 4.999 mA avg; DS18B20 VDD pin 3.2995 V, 1.500 mA
- Idle highs: SDA 2.5579 V, SCL 2.5579 V, DHT_DATA 3.2995 V, DQ 3.2995 V (Jetson VIH = 2.31 V)
- Pull-up currents: SDA 0.158 mA + SCL 0.158 mA + DQ 0.0000 mA + DHT 0.0000 mA = 0.316 mA
- Breadboard GND rail shift 0.4656 mV; 50 mA LED pulse droop 5.00 mV; I2C sink when low 0.702 mA

## I2C bus rise time (4.7 k, 150 pF)

- t30-70 = 0.596 us (formula 0.597 us, limit 1.0 us; 400 kHz Fast-mode 0.3 us not met -> run the bus at 100 kHz)

## POC data path (baseline -> cellulitis at t=10..15 s)

- Packet at t=5 s: [26 54 36.9 33.375 32.75 32.563 0.625 0.813 76 98]
- Packet at t=29 s: [26 61 38.1 36.5 33.563 32.875 2.938 3.625 108 97]
- 1 s cycle budget 777 ms; I2C utilisation 3.78 %

## Checks

| id | pass | value | limit | description |
|---|---|---|---|---|
| HW-1 | 1 | 3.3 | 3.234..3.366 V | 3V3 rail V3V3 (Jetson pin 1) within 3.3 V +-2% |
| HW-2 | 1 | 9.313 | <= 50 mA | 3V3 rail total current from Jetson pin 1 below 50 mA design budget |
| HW-3 | 1 | 3.299 | 3.0..5.5 V | DHT11 VDD pin within supply spec 3.0..5.5 V |
| HW-4 | 1 | 3.299 | 3.135..3.465 V | MAX30100 module VIN within 3.3 V +-5% (module spec 3..5 V) |
| HW-5 | 1 | 3.299 | 3.0..5.5 V | DS18B20 VDD pin within supply spec 3.0..5.5 V |
| HW-6 | 1 | 2.558 | >= 2.31 V | I2C SDA idle high >= 0.7 x 3.3 V (Jetson VIH; worst-case module 1.8 V pull-up) |
| HW-7 | 1 | 2.558 | >= 2.31 V | I2C SCL idle high >= 2.31 V (Jetson VIH) |
| HW-8 | 1 | 3.3 | >= 2.31 V | DHT11 DATA idle high >= 2.31 V (Jetson pin 7 VIH) |
| HW-9 | 1 | 3.3 | >= 2.31 V | DS18B20 DQ idle high >= 2.31 V (Jetson pin 11 VIH) |
| HW-10 | 1 | 0.4656 | <= 5 mV | Breadboard GND rail shift (pin 6 return 0.05 ohm) below 5 mV |
| HW-11 | 1 | 5 | <= 20 mV | 3V3 droop during a 50 mA MAX30100 LED pulse (50 mA x 0.10 ohm) below 20 mV |
| HW-12 | 1 | 4.999 | <= 10 mA | MAX30100 module VIN average current within 10 mA budget |
| HW-13 | 1 | 2.5 | <= 2.5 mA | DHT11 supply current below 2.5 mA max |
| HW-14 | 1 | 1.5 | <= 1.5 mA | DS18B20 supply current below 1.5 mA max |
| HW-15 | 1 | 0.702 | <= 3 mA | I2C pull-up low sink current (V3V3 / 4.7 k) below 3 mA Standard-mode IOL |
| I2C-1 | 1 | 0.5962 | <= 1.0 us | I2C 30-70% rise time within 100 kHz Standard-mode limit (1 us) |
| I2C-2 | 1 | 3.297 | 3.234..3.366 V | I2C line settles to 3.3 V +-2% |
| I2C-3 | 1 | 0.1855 | <= 5 % | Simulated rise time matches 0.8473*R*C formula (4.7 k, 150 pF) within 5% |
| I2C-4 | 1 | 0.5962 | <= 0.8 us | Rise time margin: below 0.8 us (20 % margin to the 1.0 us limit) |
| DP-0 | 1 | 31 | 31 packets | POC packets logged at every integer second 0..30 s (31 packets) |
| DP-01 | 1 | 1 | <= 1.5 | max |error|: roomT_C (stable windows) |
| DP-02 | 1 | 1 | <= 3 | max |error|: roomRH_pct (stable windows) |
| DP-03 | 1 | 0.1 | <= 0.3 | max |error|: bodyT_C (stable windows) |
| DP-04 | 1 | 0.175 | <= 0.5 | max |error|: lesionT_C (stable windows) |
| DP-05 | 1 | 0.1625 | <= 0.5 | max |error|: perilesionalT_C (stable windows) |
| DP-06 | 1 | 0.1375 | <= 0.5 | max |error|: contralateralT_C (stable windows) |
| DP-07 | 1 | 0.2625 | <= 0.8 | max |error|: delta_perilesional_C (stable windows) |
| DP-08 | 1 | 0.3125 | <= 0.8 | max |error|: delta_contralateral_C (stable windows) |
| DP-09 | 1 | 2 | <= 3 | max |error|: heart_rate_bpm (stable windows) |
| DP-10 | 1 | 1 | <= 2 | max |error|: SpO2_pct (stable windows) |
| DP-S1 | 1 | 1 | 1 | All packets valid (allOk=1) from t>=2 s (body temp captured, pulse finger on) |
| DP-S2 | 1 | 0 | 0 | Validator reports invalid before manual body temperature is captured (t=0) |
| DP-D1 | 1 | 0 | <= 1e-9 | Delta fields equal parent field differences (exact propagation) |
| PB-1 | 1 | 3.78 | <= 10 % | I2C bus utilisation for MAX30100 FIFO streaming (100 sps, poll 10 Hz) below 10 % |
| PB-2 | 1 | 777 | <= 1000 ms | 1 s cycle: DS18B20 750 ms + DHT11 read 25 ms + I2C FIFO read 2 ms fits in 1000 ms |
