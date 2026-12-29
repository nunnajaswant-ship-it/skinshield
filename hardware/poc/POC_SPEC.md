# SkinShield POC v1 - bench proof of concept on the Jetson Nano with the parts in hand

Status: design (2026-12-29). Everything here is for the *bench POC* that proves the SkinShield
sensor chain end to end with the hardware on hand. It is a separate, simpler circuit than the
full v5 handheld design (`../simulink/`, `../3d_circuit/`): no SIB, no 19 V input, no own
display power, no pH board, no camera.

## 1. What the POC proves

| Reading (SkinShield list) | POC part in hand | Interface | Jetson Nano pin |
|---|---|---|---|
| Room temperature + room humidity | DHT11 module | single-wire (1 data line) | pin 7 (GPIO9, line 216) |
| Skin temperature - lesion / perilesional / contralateral | DS18B20 (TO-92 or probe), one contact probe moved over the 3 spots | 1-Wire | pin 11 (GPIO, line 50) |
| Heart rate + SpO2 | MAX30100 module (raw red/IR PPG, algorithm on the Jetson) | I2C bus 1, address 0x57 | pin 3 SDA / pin 5 SCL |
| Body temperature | manual entry (user's own thermometer) | no device part | - |
| UI display | college PC monitor (own mains power) | HDMI from the Jetson | HDMI port |
| Power | Jetson Nano 5 V 4 A adapter -> Jetson DC barrel jack (J48 jumper fitted) | - | DC jack |

Not in this POC (they stay in the full v5 design): skin surface pH (EZO-pH board + flat
electrode), lesion image (IMX219 camera on CSI), dedicated 7 in display.

## 2. Parts on the bench (POC BOM)

| ID | Part | Qty | Notes |
|---|---|---|---|
| JETSON | NVIDIA Jetson Nano Developer Kit (4 GB, B01/A02 carrier, 40-pin header J41) | 1 | Jetson Nano (not Orin Nano) |
| PS5V | 5 V 4 A DC power adapter (Jetson Nano supply) | 1 | barrel jack, J48 fitted -> adapter supplies the board |
| MON | College PC monitor (HDMI, own mains cord) | 1 | display only, not powered from the circuit |
| DHT11 | DHT11 temperature + humidity module (3-pin: VCC, DATA, GND) | 1 | +-2 C, +-5 %RH, 1 Hz max, 3.3 V ok |
| MAX30100 | MAX30100 pulse oximeter / heart-rate module (VIN, GND, SCL, SDA, INT) | 1 | I2C 0x57, 3.3 V VIN, red 660 nm + IR 880 nm |
| DS18B20 | DS18B20 1-Wire digital thermometer (TO-92 or waterproof probe) | 1 | 3.0-5.5 V, 12-bit 0.0625 C, 750 ms |
| BB | Solderless breadboard, 830 tie points (2 power rails top + bottom) | 1 | |
| R_DQ | 4.7 kOhm resistor (1/4 W or 1/2 W) | 1 | DS18B20 DQ pull-up to 3V3; 1/2 W is fine (< 3 mW) |
| R_SDA | 4.7 kOhm resistor (1/4 W or 1/2 W) | 1 | I2C SDA pull-up to 3V3 |
| R_SCL | 4.7 kOhm resistor (1/4 W or 1/2 W) | 1 | I2C SCL pull-up to 3V3 |
| R_DHT | 10 kOhm resistor (1/4 W or 1/2 W) | 1 | DHT11 DATA pull-up to 3V3 |
| C1 | 100 uF electrolytic capacitor, 10 V or more (as built; any 47-470 uF >= 6.3 V fine) | 1 | bulk on 3V3 rail (+ long leg to 3V3, striped - leg to GND) |
| C2 | 47 uF electrolytic capacitor, >= 6.3 V (as built; 100 nF nominal, 4.7-47 uF electrolytic or 10 nF-1 uF ceramic are equivalent) | 1 | decoupling at MAX30100 VIN (+ long leg to 3V3, striped - leg to GND) |
| C3 | 47 uF electrolytic capacitor, >= 6.3 V (same as C2) | 1 | decoupling at DHT11 VCC |
| C4 | 47 uF electrolytic capacitor, >= 6.3 V (same as C2) | 1 | decoupling at DS18B20 VDD |
| WIRES | Jumper wires (M-M), ~25 + HDMI cable + 5 V adapter lead | - | |

## 3. Jetson Nano 40-pin header (J41) - pins used

| Pin | Name | Function | Linux / note | Wire |
|---|---|---|---|---|
| 1 | 3V3 | 3.3 V power out (alternate: pin 17) | feeds the breadboard + rail | W_JET_3V3 |
| 3 | I2C1_SDA | I2C bus 1 SDA | /dev/i2c-1, enabled at boot | W_JET_SDA |
| 5 | I2C1_SCL | I2C bus 1 SCL | /dev/i2c-1, enabled at boot | W_JET_SCL |
| 6 | GND | ground | breadboard - rail | W_JET_GND |
| 7 | GPIO9 | GPIO (audio MCLK alternate) | tegra-gpio line 216, Jetson.GPIO BCM 4 | W_JET_DHT |
| 11 | GPIO / UART1_RTS | GPIO at boot | tegra-gpio line 50, Jetson.GPIO BCM 17 | W_JET_DS |
| - | DC jack | 5 V 4 A barrel input | J48 jumper fitted = barrel jack selected | W_PS5V_DC |
| - | HDMI | HDMI 2.0 output | to college PC monitor | W_HDMI |

Not used: pin 2/4 (5 V), pin 17 (second 3V3), pins 27/28 (I2C bus 0), UART, SPI, CSI, USB.

Nets: V3V3 (pin 1 -> + rail), GND (pin 6 -> - rail), SDA (pin 3 -> MAX30100 SDA),
SCL (pin 5 -> MAX30100 SCL), DHT_DATA (pin 7 -> DHT11 DATA), DQ (pin 11 -> DS18B20 DQ).

## 4. Wire list (netlist - also in simulink/data/port_map.csv and the 3D scene)

| # | Wire ID | Net | From (part.pin) | To (part.pin) | Physical |
|---|---|---|---|---|---|
| 1 | W_PS5V_DC | JET_5V | PS5V.out | JETSON.DC_IN | 5 V 4 A adapter barrel plug into Jetson DC jack |
| 2 | W_HDMI | HDMI | JETSON.HDMI | MON.HDMI | HDMI cable Jetson -> monitor |
| 3 | W_MON_MAINS | MAINS | MON.AC | SOCKET.AC | monitor mains cord (own power, not the circuit) |
| 4 | W_JET_3V3 | V3V3 | JETSON.P1 | BB.P3 | jumper pin 1 -> + rail hole col 3 |
| 5 | W_JET_GND | GND | JETSON.P6 | BB.N3 | jumper pin 6 -> - rail hole col 3 |
| 6 | W_RAIL_3V3 | V3V3 | BB.P31 | BB.P33 | rail bridge jumper across the middle of the + rail |
| 7 | W_RAIL_GND | GND | BB.N31 | BB.N33 | rail bridge jumper across the middle of the - rail |
| 8 | W_DHT_VCC | V3V3 | DHT11.VCC | BB.P6 | jumper col 6 strip (row A) -> + rail col 6 |
| 9 | W_DHT_GND | GND | DHT11.GND | BB.N8 | jumper col 8 strip (row A) -> - rail col 8 |
| 10 | W_JET_DHT | DHT_DATA | JETSON.P7 | DHT11.DATA | jumper pin 7 -> col 7 row A |
| 11 | W_RDHT_D | DHT_DATA | R_DHT.1 | DHT11.DATA | R_DHT leg 1 in col 7 row D |
| 12 | W_RDHT_P | V3V3 | R_DHT.2 | BB.P9 | R_DHT leg 2 in + rail col 9 |
| 13 | W_C3_P | V3V3 | C3.p | BB.P10 | C3 + leg in + rail col 10 |
| 14 | W_C3_N | GND | C3.n | BB.N10 | C3 - leg in - rail col 10 |
| 15 | W_MAX_VIN | V3V3 | MAX30100.VIN | BB.P25 | jumper col 25 strip (row A) -> + rail col 25 |
| 16 | W_MAX_GND | GND | MAX30100.GND | BB.N26 | jumper col 26 strip (row A) -> - rail col 26 |
| 17 | W_JET_SDA | SDA | JETSON.P3 | MAX30100.SDA | jumper pin 3 -> col 28 row A |
| 18 | W_JET_SCL | SCL | JETSON.P5 | MAX30100.SCL | jumper pin 5 -> col 27 row A |
| 19 | W_RSDA_1 | SDA | R_SDA.1 | MAX30100.SDA | R_SDA leg 1 in col 28 row D |
| 20 | W_RSDA_2 | V3V3 | R_SDA.2 | BB.P30 | R_SDA leg 2 in + rail col 30 |
| 21 | W_RSCL_1 | SCL | R_SCL.1 | MAX30100.SCL | R_SCL leg 1 in col 27 row D |
| 22 | W_RSCL_2 | V3V3 | R_SCL.2 | BB.P32 | R_SCL leg 2 in + rail col 32 |
| 23 | W_C2_P | V3V3 | C2.p | BB.P34 | C2 + leg in + rail col 34 |
| 24 | W_C2_N | GND | C2.n | BB.N34 | C2 - leg in - rail col 34 |
| 25 | W_DS_GND | GND | DS18B20.GND | BB.N39 | jumper col 39 strip (row A) -> - rail col 39 |
| 26 | W_DS_VDD | V3V3 | DS18B20.VDD | BB.P41 | jumper col 41 strip (row A) -> + rail col 41 |
| 27 | W_JET_DS | DQ | JETSON.P11 | DS18B20.DQ | jumper pin 11 -> col 40 row A |
| 28 | W_RDQ_1 | DQ | R_DQ.1 | DS18B20.DQ | R_DQ leg 1 in col 40 row D |
| 29 | W_RDQ_2 | V3V3 | R_DQ.2 | BB.P43 | R_DQ leg 2 in + rail col 43 |
| 30 | W_C4_P | V3V3 | C4.p | BB.P45 | C4 + leg in + rail col 45 |
| 31 | W_C4_N | GND | C4.n | BB.N45 | C4 - leg in - rail col 45 |
| 32 | W_C1_P | V3V3 | C1.p | BB.P50 | C1 + leg in + rail col 50 |
| 33 | W_C1_N | GND | C1.n | BB.N50 | C1 - leg in - rail col 50 |

MAX30100 INT pin: not connected (FIFO polling). Module extra pins IRD (IR LED driver) and RD (red LED driver), if brought out: not connected either (LEDs are wired on-board).

## 5. Breadboard placement (columns 1..63, rows A-E top half, F-J bottom half)

- Top `+` rail (red) = V3V3; top `-` rail (blue) = GND. Rail holes used: P3 P6 P9 P10 P25 P30
  P31 P32 P33 P34 P41 P43 P45 P50; N3 N8 N10 N26 N31 N33 N34 N39 N45 N50.
- DHT11 module legs: col 6 (VCC) col 7 (DATA) col 8 (GND), row E.
- MAX30100 module legs: col 25 (VIN) col 26 (GND) col 27 (SCL) col 28 (SDA) col 29 (INT, nc), row E.
- DS18B20 legs: col 39 (GND) col 40 (DQ) col 41 (VDD), row E.
- R_DHT: leg 1 col 7 row D -> leg 2 + rail col 9.   R_SDA: col 28 row D -> + rail col 30.
  R_SCL: col 27 row D -> + rail col 32.             R_DQ: col 40 row D -> + rail col 43.
- C3 across rails col 10; C2 col 34; C4 col 45; C1 col 50 (+ leg to + rail, - leg to - rail).
- Rail bridge jumpers: col 31 -> col 33 on both rails (keeps the two rail halves joined on
  boards whose rails are split in the middle).

## 6. Electrical model (Simulink / Simscape on the college PC)

- Jetson 3V3 header: 3.3 V source + 0.05 ohm (pin + trace), pin 6 return 0.05 ohm to GND.
- DHT11 load 1320 ohm = 2.5 mA at 3.3 V (datasheet max while measuring).
- MAX30100 module (GY-MAX30100 class, 2 on-board LDOs: 3.3 V LEDs + 1.8 V core):
  average 5.0 mA = 1.0 mA quiescent (chip IDD 0.6 mA typ / 1.2 mA max at 1.8 V + LDOs)
  + 4.0 mA LED average (25 mA pulses, 1.6 ms, 50 sps, red + IR). Modelled 660 ohm.
  Worst case instantaneous LED pulse 50 mA is checked as a droop calc, not in the DC model.
- DS18B20 load 2200 ohm = 1.5 mA at 3.3 V (datasheet max active).
- Pull-ups: R_DHT 10k (DHT_DATA), R_SDA 4.7k, R_SCL 4.7k, R_DQ 4.7k (all to V3V3).
- Worst case module I2C pull-ups: 4.7k from SDA / SCL to the module's internal 1.8 V rail
  (GY-MAX30100 boards pull SDA/SCL/INT to 1.8 V). With the external 4.7k to 3V3 the idle
  level is (3.3 + 1.8)/2 = 2.55 V - still above the Jetson VIH (0.7 x 3.3 = 2.31 V).
- Pin leaks 1e9 ohm on DHT_DATA, DQ, SDA, SCL.
- I2C rise model: 3.3 V -> 4.7k -> node (C = 150 pF breadboard + module + pin) -> GND.
- Data path model: truth scenario (baseline -> cellulitis at t = 10..15 s, 30 s) ->
  DHT11 (1 C / 1 %RH, 1 Hz), DS18B20 (0.0625 C, 1 Hz, 3 spots), MAX30100 HR/SpO2 (integer,
  1 Hz; finger on from t = 1 s), manual body temperature (captured t = 1 s and 18 s) ->
  1 Hz packet (10 fields) + status (7) -> logs.
