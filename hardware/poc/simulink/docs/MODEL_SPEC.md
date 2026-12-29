# SkinShield POC v1 - Model Specification (bench POC on the Jetson Nano)

Date: 2026-12-29
Tools: MATLAB R2026a Update 3, Simulink, Simscape, Simscape Electrical (build host:
DESKTOP-CKOCKQL). Run scripts in `scripts/`, results in `results/`.

> STATUS 2026-12-29: v1 synced and simulated. `matlab -batch "run_all_poc; snap_poc_model"`
> finished with RUN_ALL_POC_OK 35/35 checks (2026-12-29 10:46), rebuilt the three `.slx`
> models and regenerated `results/`. Values in section 4 are measured values from that run.

## 1. Scope

Bench proof-of-concept of the SkinShield sensor chain on the **Jetson Nano Developer Kit**
with the parts in hand:

1. Room temperature + room humidity: **DHT11 module** (single-wire) on Jetson pin 7.
2. Skin temperature (lesion / perilesional / contralateral): **DS18B20** (1-Wire), one
   contact probe moved over the three spots, on Jetson pin 11.
3. Heart rate + SpO2: **MAX30100 module** (I2C 0x57, raw red/IR PPG, algorithm on the
   Jetson) on I2C bus 1: pin 3 SDA, pin 5 SCL.
4. Body temperature: manual entry (user's own thermometer; no device part).
5. Display: **college PC monitor** on Jetson HDMI (own mains power).
6. Power: Jetson **5 V 4 A adapter** -> DC barrel jack (J48 jumper fitted); the sensors run
   from the Jetson 40-pin **pin 1 (3V3)** through the breadboard + rail.

Not in this POC (full v5 handheld design only): skin pH (EZO-pH board + flat electrode),
lesion image (IMX219 camera on CSI), dedicated 7-inch display.

## 2. Architecture

```
PS5V 5 V 4 A adapter -> Jetson DC barrel jack (J48 fitted)
Jetson Nano 40-pin header J41 (3.3 V logic):
  pin 1  3V3  -> + rail V3V3 (3.3 V + 0.05 ohm) -> DHT11 VDD (1320 ohm = 2.5 mA)
                                                   MAX30100 VIN (660 ohm = 5.0 mA avg)
                                                   DS18B20 VDD (2200 ohm = 1.5 mA)
                                                   R_DHT 10k -> DHT_DATA
                                                   R_SDA 4.7k -> SDA_LINE ; R_SCL 4.7k -> SCL_LINE
                                                   R_DQ 4.7k -> DQ_LINE
                                                   C1 100 uF electrolytic, C2/C3/C4 47 uF electrolytic as built (100 nF nominal) (decoupling)
  pin 6  GND  -> - rail BB_GND (0.05 ohm return)
  pin 3  SDA  -> SDA_LINE -> MAX30100 SDA   (R_SDA 4.7k pull-up to 3V3)
  pin 5  SCL  -> SCL_LINE -> MAX30100 SCL   (R_SCL 4.7k pull-up to 3V3)
  pin 7  GPIO9 (line 216) -> DHT_DATA -> DHT11 DATA (R_DHT 10k pull-up)
  pin 11 GPIO  (line 50)  -> DQ_LINE  -> DS18B20 DQ  (R_DQ 4.7k pull-up)
  HDMI -> college PC monitor (own mains cord)
MAX30100 module worst case (GY-MAX30100): internal 4.7k pull-ups SDA/SCL -> MOD_1V8
  (module 1.8 V rail modelled as 1.8 V + 50 ohm to BB_GND)
```

## 3. Component values used in the model

| Block | Model | Value | Note |
|---|---|---|---|
| Jetson 3V3 header | subsystem | 3.3 V + 0.05 ohm | pin 1 + trace; 50 mA design budget |
| Pin 6 GND return | resistor | 0.05 ohm | BB_GND -> GND |
| DHT11 | resistor | 1320 ohm | 2.5 mA at 3.3 V (datasheet max while measuring) |
| MAX30100 module | resistor | 660 ohm | 5.0 mA avg = 1.0 mA quiescent + 4.0 mA LED average |
| DS18B20 | resistor | 2200 ohm | 1.5 mA at 3.3 V (datasheet max active) |
| Jumper feeds | resistors | 0.05 ohm | V3V3 -> DHT_VDD / MAX_VIN / DS_VDD |
| R_DHT | resistor | 10 kohm | DHT_DATA pull-up |
| R_SDA, R_SCL | resistors | 4.7 kohm | I2C pull-ups (external, both lines) |
| R_DQ | resistor | 4.7 kohm | 1-Wire pull-up |
| MOD_1V8 | subsystem | 1.8 V + 50 ohm | GY-MAX30100 internal rail (worst case) |
| R_MOD_SDA, R_MOD_SCL | resistors | 4.7 kohm | module internal pull-ups to 1.8 V |
| Pin leaks | resistors | 1e9 ohm | DHT_DATA, DQ_LINE, SDA_LINE, SCL_LINE |
| I2C bus model | RC | 4.7 kohm, 150 pF | 3.3 V source (separate `SkinShield_POC_I2C.slx`) |

C1 100 uF, C2-C4 100 nF nominal (as built 47 uF electrolytic) are decoupling; they are documented and not simulated in the
DC operating point. The 50 mA MAX30100 LED pulse droop is computed from the model:
50 mA x (0.05 + 0.05) ohm = 5.0 mV.

## 4. Measured values (MATLAB R2026a Update 3 run, 2026-12-29 10:46, 35/35 checks)

- 3V3 rail V3V3 3.2995 V; total current from pin 1 9.313 mA.
- DHT11 VDD 3.2994 V @ 2.500 mA; MAX30100 VIN 3.2993 V @ 4.999 mA avg; DS18B20 VDD
  3.2995 V @ 1.500 mA.
- Pull-ups: SDA 0.158 mA, SCL 0.158 mA, DQ ~0, DHT_DATA ~0 -> 0.316 mA; low sink 0.702 mA.
- Idle highs: SDA 2.5579 V, SCL 2.5579 V, DHT_DATA 3.2995 V, DQ 3.2995 V (Jetson VIH =
  0.7 x 3.3 V = 2.31 V).
- BB_GND rail shift 0.4656 mV; LED pulse droop 5.00 mV.
- I2C rise: t30-70 = 0.596 us (formula 0.8473 x 4700 x 150 pF = 0.597 us), V final 3.297 V
  at 5 us (settles to 3.3 V), limit 1.0 us (100 kHz). 400 kHz Fast-mode 0.3 us not met.
- Data path: 31 packets; max |error| clean windows: roomT 1 C, roomRH 1 %, bodyT 0.1 C,
  lesionT 0.175 C, perilesionalT 0.1625 C, contralateralT 0.1375 C, dPeri 0.2625 C,
  dContra 0.3125 C, HR 2 bpm, SpO2 1 %; allOk=1 from t >= 2 s; allOk=0 at t = 0; deltas
  exact (0).
- Packet at t = 5 s: [26, 54, 36.9, 33.375, 32.75, 32.563, 0.625, 0.813, 76, 98];
  packet at t = 29 s: [26, 61, 38.1, 36.5, 33.563, 32.875, 2.938, 3.625, 108, 97].
- Protocol: 1 s cycle 777 ms (DS18B20 750 + DHT11 25 + FIFO read 2); I2C utilisation
  3.78 % (420 bytes/s at 100 kHz, 9 bits/byte).

## 5. Limits checked

| Limit | Source | Check (measured) |
|---|---|---|
| 3V3 rail 3.3 V +-2 % | Jetson 40-pin pin 1 3.3 V | 3.2995 V |
| 3V3 rail current <= 50 mA | design budget (NVIDIA does not publish a 3V3 header limit) | 9.313 mA |
| DHT11 VDD 3.0-5.5 V, 2.5 mA max | DHT11 datasheet | 3.2994 V, 2.500 mA |
| MAX30100 VIN 3.3 V +-5 %, 10 mA budget | module spec (3-5 V), chip IDD + LED average | 3.2993 V, 4.999 mA |
| DS18B20 VDD 3.0-5.5 V, 1.5 mA max | DS18B20 datasheet | 3.2995 V, 1.500 mA |
| Jetson VIH 0.7 x VDD = 2.31 V | Jetson 3.3 V logic | SDA/SCL 2.558 V; DHT_DATA/DQ 3.2995 V |
| GND shift <= 5 mV | 0.05 ohm return model | 0.466 mV |
| LED pulse droop <= 20 mV | 50 mA pulse x source + return R | 5.00 mV |
| I2C IOL <= 3 mA (Standard-mode) | I2C spec | 0.702 mA |
| I2C rise <= 1.0 us | 100 kHz Standard-mode | 0.596 us |
| 1 s cycle <= 1000 ms | DS18B20 750 ms + DHT11 25 ms + FIFO 2 ms | 777 ms |
| I2C load <= 10 % | 420 bytes/s at 100 kHz | 3.78 % |
| Data path tolerances | sensor resolution/accuracy model | 14 checks pass |

## 6. Data path model (`SkinShield_POC_DataPath.slx`)

- Ts = 0.25 s, 30 s, fixed-step discrete; truth scenario = baseline -> cellulitis at
  t = 10-15 s (same 12-channel truth vector as the v5 datapath: channels 1 roomT, 2 roomRH,
  3 lesionT, 4 periT, 5 contraT, 6 bodyT, 9 HR, 10 SpO2 are used; 7, 8, 11, 12 = pH and
  hydration of v5 are terminated).
- DHT11 block: 1 C / 1 %RH rounding, 1 Hz sampling, first-order lag 3 s, noise 1.2 / 2.4.
- DS18B20 block: 0.0625 C rounding (12-bit), 1 Hz, lag 1 s, noise 0.30 C, 3 spots.
- PulseOx block: HR integer, noise 4 bpm; SpO2 integer, noise 2 %; valid (finger on) from
  t >= 1 s.
- ManualBody block: captured at t = 1 s and 18 s, 0.1 C rounding, noise 0.2 C.
- Assembly: 10-field packet [roomT, roomRH, bodyT, lesionT, perilesionalT, contralateralT,
  dPeri, dContra, HR, SpO2] + 7 status flags [allOk, dhtOk, dsOk, pulseOk, bodyOk, rangeOk,
  tNow]; range checks (roomT 0-50, RH 20-90, skin T 20-45, HR 30-220, SpO2 50-100).

## 7. Assumptions

- Jetson 3V3 header source resistance 0.05 ohm, pin 6 return 0.05 ohm, jumper contacts
  0.05 ohm (breadboard contact resistance is small; not all contacts modelled separately).
- MAX30100 module modelled at its average current (LED pulses averaged); the instantaneous
  50 mA pulse is checked by the droop calculation and covered by C1 100 uF.
- GY-MAX30100 internal pull-ups modelled as 4.7 k to 1.8 V (worst case for the idle high
  level). Boards that pull to 3.3 V give 3.3 V idle. External R_SDA/R_SCL 4.7 k fitted.
- DHT11 = 2.5 mA max while measuring (datasheet); its data pin is modelled only as a pull-up
  + leakage (protocol level not simulated).
- MAX30100 is a raw optical front end (red 660 nm + IR 880 nm); HR/SpO2 algorithms run on
  the Jetson - prototype sensor, not a certified medical oximeter.

## 8. References

- NVIDIA Jetson Nano Developer Kit user guide + 40-pin expansion header documentation
  (pin functions, pin 1 = 3V3, pin 3/5 = I2C bus 1 /dev/i2c-1, pin 6 GND, pin 7 GPIO9 line
  216, pin 11 GPIO line 50; 5 V 4 A DC barrel jack; J48 jumper selects barrel jack vs
  micro-USB) - checked 2026-12-29.
- Aosong DHT11 datasheet + module documentation (3.0-5.5 V, 2.5 mA max, 1 Hz, 1 C / 1 %RH)
  - checked 2026-12-29.
- Maxim MAX30100 datasheet (VDD 1.8 V, VLED+ 3.1-5.0 V, IDD 600 uA typ / 1200 uA max, LED
  0-50 mA, 200 us-1.6 ms pulses, I2C 0x57) + GY-MAX30100 module documentation (VIN 3.3-5 V,
  two on-board LDOs, 4.7 k pull-ups to 1.8 V) - checked 2026-12-29.
- Maxim DS18B20 datasheet (3.0-5.5 V, 1.5 mA active / 750 nA standby, 12-bit 750 ms, 4.7 k
  pull-up, TO-92 pinout 1 GND 2 DQ 3 VDD) - checked 2026-12-29.
