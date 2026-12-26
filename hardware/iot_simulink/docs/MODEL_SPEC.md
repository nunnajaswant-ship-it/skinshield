# SkinShield IoT Sensor Wing - Model Specification (FINAL circuit v3: every SkinShield reading)

Date: 2026-12-26
Tools: MATLAB R2026a Update 3 (26.1.0.3276743), Simulink, Simscape, Simscape Electrical.
Host: DESKTOP-CKOCKQL (college PC). Run scripts in `scripts/`, results in `results/`.

> STATUS 2026-12-26: v3 design (camera + display + 19 V Jack power + Corneometer CM 825 /
> MPA 2, SevenExcellence pH via USB-RS232, Nonin WristOx2 3150 BLE via BLE dongle,
> Exergen 740 manual) is complete in the scripts/docs/3D circuit/BOM; the MATLAB `run_all`
> (49 checks) and `.slx` rebuild are pending because the college PC tunnel is offline.
> Values in section 5 are nodal-check design values; `results/` still contains the v1 run
> (37 checks) until `run_all` is re-run.

## 1. Scope

Final reference circuit for the SkinShield sensor interface board (SIB), camera and
display plus end-to-end simulation:

1. Jetson Orin Nano Developer Kit power from the included **19 V DC PSU into J16 DC
   jack** (9-20 V, 4.2 A max), not from USB-C and not from the 40-pin 5 V pin.
2. SIB 5 V bus: Jetson 40-pin **pin 2 5 V (VDD_5V_SYS, 0.5 A max)** -> J2 -> F1 PTC
   0.2 A -> D1 TVS -> VBUS_5V.
3. Dedicated 3.3 V sensor rail from a surface-mount LDO (U1 AMS1117-3.3) - sensors are
   NOT powered from a Jetson 3.3 V pin. Jetson **pin 1 3.3 V (VDD_3V3_SYS, 0.1 A max)**
   is the U2 A-side logic reference only.
4. I2C1 from the Jetson 40-pin header (pin 3 SDA1, pin 5 SCL1) goes through a level
   translator / bus buffer (U2 TXS0108E) with separate pull-ups on both sides, series
   resistors and ESD protection to the sensor bus.
5. Sensor connectors J3-J6 and sensor boards: SHT85, MLX90614 3 V medical, TMP117,
   MAX30205 (optional).
6. Camera: Raspberry Pi Camera Module v2 (IMX219) on CSI J20 CAM0 (22-pin) through the
   15-pin -> 22-pin adapter cable; 3.3 V from the camera connector rail (0.26 A budget).
7. Display: 7-inch 1024x600 HDMI monitor on DisplayPort J8 (DP 1.2, DP++) through a
   DP-to-HDMI adapter cable; own 5 V 2 A adapter PS2 (not powered by the Jetson).
8. (v3) USB clinical instruments on the Jetson USB-A host ports (0.5 A per stacked
   connector):
   - Corneometer CM 825 hydration probe -> Courage + Khazaka MPA 2 (USB-powered, USB 2.0
     type B) -> port 1 (stack A): USB1_5V, 0.25 A budget; hydration is optional/secondary.
   - SevenExcellence pH meter (own 12 V DC mains adapter) -> RS232 Data port (9600 baud,
     8 data bits, even parity) -> USB-RS232 adapter -> port 2 (stack A): USB2_5V, 0.03 A.
   - Nonin WristOx2 3150 BLE wrist oximeter (2x AAA) -> BLE -> USB BLE dongle -> port 3
     (stack B): USB3_5V, 0.03 A; port 4 spare.
   - Exergen 740 body thermometer: standalone handheld, 9 V battery, manual entry (no
     electrical connection).
9. Sensor/camera/display/USB supply pins checked against their limits at the pins.
10. I2C bus electrical rise time check (4.7 k / 200 pF).
11. Data path: sensor behaviour -> 1 Hz skinshield.iot.v1 packet fields + quality flags.

Non-goals: no changes to the 37-class image model or the Jetson app; no clinical
validation claims; no PCB layout / EMI / ESD sign-off.

## 2. Architecture (net names as drawn on the schematic)

```
  PS1 19 V DC PSU (19 V, 0.05 ohm) -> JET_19V -> Jetson J16 DC jack
        (9-20 V, 4.2 A max; board load model 23.75 ohm = 0.8 A @ 19 V = 15.2 W)

  Jetson 40-pin header:
        pin 2 5 V (VDD_5V_SYS, 0.5 A max) -> V5_HDR -> J2 pin 1 (SIB)
              -> F1 PTC 0.2 A hold (0.05 ohm) -> VBUS_5V (4.9991 V)
                    |-- D1 TVS SMBJ5.0A clamp to GND (off-state leakage model)
                    |-- C1 10 uF, C2 100 nF (documented, not in DC model)
                    +-- U1 AMS1117-3.3 LDO (5 V in -> 3.3 V out, 800 mA) -> V3V3_SENS
        pin 1 3.3 V (VDD_3V3_SYS, 0.1 A max) -> V3V3_JET -> U2 VCCA (1 Mohm) only
        pin 3 SDA1 -> SDA_JET        pin 5 SCL1 -> SCL_JET        pin 6 GND -> GND
        J20 CAM0 (22-pin CSI-2, 3.3 V 0.26 A max) -> CAM_3V3 -> camera IMX219
        J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter cable -> 7 in HDMI monitor
              (monitor power: PS2 5 V 2 A adapter -> DISP_5V, own supply)
        USB-A host ports (0.5 A per stacked connector; 5 V VBUS through 0.05 ohm per port):
              port 1 (stack A) -> USB1_5V -> MPA 2 + Corneometer CM 825 (20 ohm, 0.25 A)
              port 2 (stack A) -> USB2_5V -> USB-RS232 adapter -> SevenExcellence RS232 (0.03 A)
              port 3 (stack B) -> USB3_5V -> BLE dongle -> (BLE) -> Nonin WristOx2 3150 (0.03 A)
              port 4 (stack B) -> spare
        (Exergen 740: standalone manual entry, no electrical connection)

   V3V3_SENS (3.3000 V):
        |-- Rpu_SDA_B 4.7 k -> SDA_B      |-- Rpu_SCL_B 4.7 k -> SCL_B
        |-- U2 VCCB
        +-- J3..J6 VDD_IN (through 0.05 ohm contacts)

   U2 TXS0108E level translator / bus buffer:
        A side: VCCA=V3V3_JET, SDA_A=SDA_JET, SCL_A=SCL_JET (pull-ups 4.7 k to V3V3_JET)
        B side: SDA_B, SCL_B (pull-ups 4.7 k to V3V3_SENS), VCCB=V3V3_SENS, GND
        -> Rs_SDA 33 ohm -> SDA_SENS   -> Rs_SCL 33 ohm -> SCL_SENS
        -> D2/D3 ESD diodes on SDA_SENS / SCL_SENS to GND

   J3 SHT85 connector     -> SHT_VDD / SHT_SDA / SHT_SCL / SHT_GND -> SHT85 board (0x44)
   J4 MLX90614 connector  -> MLX_* -> MLX90614 3 V medical board (0x5A)
   J5 TMP117 connector    -> TMP_* -> TMP117 board (0x48, optional)
   J6 MAX30205 connector  -> MAX_* -> MAX30205 board (0x48 optional, NOT with TMP117)

   CAM: 22-ohm load (3.3 V / 0.150 A) on CAM_3V3; CSI ribbon to J20 CAM0 (3.3 V + GND)
   DISP: 3.333333-ohm load (1.5 A at 5 V) on DISP_5V from PS2 (5 V, 0.05 ohm)

   GND: single star net (GND_REF 0 V); each sensor connector GND contact 0.05 ohm;
        sensor-side grounds SHT_GND/MLX_GND/TMP_GND/MAX_GND connect only through
        those contacts. CAM, DISP and PS2 negatives are on the GND net as well.
```

## 3. Component values used in the model

| Block | Model | Value | Note |
|---|---|---|---|
| PS1 | subsystem | 19 V + 0.05 ohm | 19 V DC PSU, barrel plug -> J16 DC jack |
| PS2 | subsystem | 5 V + 0.05 ohm | 5 V 2 A adapter for the display only |
| F1 | resistor | 0.05 ohm | PTC 0.2 A hold cold resistance, V5_HDR -> VBUS_5V |
| D1 | resistor | 1e7 ohm | TVS SMBJ5.0A off-state leakage only |
| CAM | subsystem | 22 ohm | IMX219 camera load: 3.3 V / 0.150 A, CAM_3V3 -> GND |
| DISP | subsystem | 3.333333 ohm | 7 in display load: 5 V / 1.5 A, DISP_5V -> GND |
| MPA2 | subsystem | 20 ohm | MPA 2 + Corneometer CM 825 on USB1_5V (USB-A port 1, stack A): 5 V / 0.25 A |
| USB-RS232 adapter | subsystem | 166.667 ohm | USB-RS232 adapter (SevenExcellence pH) on USB2_5V (port 2, stack A): 5 V / 0.03 A |
| BLE dongle | subsystem | 166.667 ohm | USB BLE dongle (WristOx2 3150 BLE) on USB3_5V (port 3, stack B): 5 V / 0.03 A |
| U1 | subsystem | see below | AMS1117-3.3 LDO |
| U2 | subsystem | see below | TXS0108E level translator |
| Rpu_* | resistor | 4700 ohm | 4 I2C pull-ups (A and B side, SDA and SCL) |
| Rs_* | resistor | 33 ohm | series protection SDA/SCL |
| D2, D3 | resistor | 1e7 ohm | ESD diodes (off-state leakage) |
| J2 | subsystem | see below | 5-pin harness header (5V, 3V3, SDA1, SCL1, GND) |
| J3..J6 | subsystem | 0.05 ohm/pin | 4-pin connectors VDD, SDA, SCL, GND |
| sensors | subsystem | Rload = 3.3 V / Iload | SHT85 1.5 mA (2200 ohm), MLX90614 2.0 mA (1650 ohm), TMP117 3.5 uA (942857 ohm), MAX30205 0.6 mA (5500 ohm); 1 Gohm pin leaks on SDA/SCL |

PS1 subsystem pins: p (left), n (right). Inside: 19 V DC source -> 0.05 ohm -> p; source
negative -> n. PS2 identical with 5 V.

Jetson J2 block (`J2_Jetson_OrinNano_40pin`): pins DC_IN, P2_5V, P1_3V3, P3_SDA1, P5_SCL1
(left); CAM_3V3, USB1_5V, USB2_5V, USB3_5V, P6_GND (right). Inside: 23.75 ohm DC_IN ->
P6_GND (0.8 A board load at 19 V); 5 V source -> 0.05 ohm -> P2_5V; 3.3 V source -> 0.05 ohm
-> P1_3V3 and -> 0.05 ohm -> CAM_3V3; 5 V USB source -> 0.05 ohm each -> USB1_5V / USB2_5V
/ USB3_5V; all source negatives -> P6_GND; 1 Gohm leaks on P3_SDA1/P5_SCL1.

Camera subsystem (`CAM_IMX219_CSI_camera`): pins VDD (left), VSS (right); inside 22 ohm
between VDD and VSS.

Display subsystem (`DISP_7in_HDMI_1024x600`): pins V5 (left), GND (right); inside
3.333333 ohm between V5 and GND.

USB device subsystems (`MPA2_Corneometer_CM825`, `USB_RS232_pH_adapter`,
`BLE_dongle_WristOx2_3150`): pins USB_5V (left), VSS (right); inside 20 ohm, 166.667 ohm and
166.667 ohm respectively. Exergen 740 is an annotation only (manual entry, no connection).

U1 subsystem pins: IN, OUT (left), GND (right). Inside: DC source 3.3 V through 0.05 ohm
to OUT (regulator output impedance), Rq 1000 ohm IN->GND (5 mA quiescent), Rpass 390 ohm
IN->OUT (draws the ~4 mA load current from VBUS). Decoupling (not in DC model):
C1 10 uF + C2 100 nF on IN, C3 22 uF on OUT.

U2 subsystem pins: VCCA, SDA_A, SCL_A (left); SDA_B, SCL_B, VCCB, GND (right). Inside:
5 ohm pass resistors SDA_A-SDA_B and SCL_A-SCL_B; 1 Mohm VCCA-GND and VCCB-GND.
OE tied high on the real board; 100 nF on VCCA/VCCB.

J2 (harness header) is wired by connection labels: 5V = V5_HDR, 3V3 = V3V3_JET,
SDA1 = SDA_JET, SCL1 = SCL_JET, GND = GND.

## 4. Jetson Orin Nano Developer Kit compatibility (checked against NVIDIA docs)

| Resource | NVIDIA spec / limit | This design | Check |
|---|---|---|---|
| J16 DC jack | 9-20 V, max 4.2 A; 19 V adapter included; only board power input | PS1 19 V, 18.960 V @ 0.798 A | HW-1, HW-2 |
| 40-pin pin 2 (VDD_5V_SYS) | 0.5 A max | SIB load 9.36 mA (V5_HDR 4.9995 V) | HW-3, HW-4 |
| 40-pin pin 1 (VDD_3V3_SYS) | 0.1 A max | U2 VCCA 1 Mohm, 3.6 uA | HW-5, HW-16 |
| I2C1 (pin 3 SDA1, pin 5 SCL1) | 3.3 V I2C1 | U2 A side 3.3 V, 4.7 k pull-ups, idle 3.299 V | HW-12, I2C-1..3 |
| CSI J20 CAM0 (22-pin) | 2x MIPI CSI-2 22-pin 0.5 mm; camera connectors 3.3 V 0.26 A max | IMX219 via 15->22-pin cable; CAM_3V3 3.2925 V @ 149.7 mA | HW-6, HW-8 |
| DisplayPort J8 | 1x DP 1.2 (DP++), no native HDMI | DP-to-HDMI adapter cable to 7 in HDMI monitor | design note |
| Display power | not supplied by the display port | PS2 5 V 2 A adapter: DISP_5V 4.926 V @ 1.478 A | HW-9, HW-10 |
| USB-C port | data / device / recovery only, no power input | not used | design note |
| USB-A stack A (ports 1+2) | 0.5 A per stacked connector | MPA 2 (Corneometer) 0.25 A + USB-RS232 adapter (pH) 0.03 A: 4.9875 V @ 249.4 mA + 4.9985 V @ 30.0 mA = 279.4 mA | HW-17, HW-19, HW-20 |
| USB-A stack B (ports 3+4) | 0.5 A per stacked connector | BLE dongle (WristOx2 3150) 0.03 A; port 4 spare: 4.9985 V @ 30.0 mA = 30.0 mA | HW-18, HW-21 |

Sources: NVIDIA Jetson Orin Nano Developer Kit user guide / carrier board specification
(SP-11324-001), hardware layout and 40-pin header tables (docs.nvidia.com, checked
2026-12-26); Raspberry Pi Camera Module v2 (IMX219) datasheet; JetPack 6.x IMX219 driver
notes; DisplayPort 1.2 / DP++ dual-mode adapter specification.

## 5. Nominal design values (nodal check; run_all pending)

- JET_19V = 18.9601 V, I_19V = 0.7983 A (jack 9-20 V, 4.2 A max).
- V5_HDR = 4.9995 V at I = 9.356 mA (header limit 500 mA); after F1: VBUS_5V = 4.9991 V.
- V3V3_SENS = 3.3000 V (3.3 V +-2 %); V3V3_JET = 3.3000 V at 3.6 uA (pin 1 limit 0.1 A).
- Sensor VDD pins: SHT85 3.2999 V, MLX90614 3.2999 V, TMP117 3.3000 V, MAX30205 3.3000 V.
  Limits: SHT85 2.15-5.5 V; MLX90614 3 V 2.6-3.6 V; TMP117 1.7-5.5 V; MAX30205 2.7-3.3 V.
- I2C idle high: SDA_JET 3.2992 V, SCL_JET 3.2992 V, SDA_SENS 3.2992 V, SCL_SENS 3.2992 V
  (>= 0.7 x VDD). The 0.8 mV offset from 3.3 V is the 10 Mohm ESD diode leakage through
  the effective ~2.35 k pull-up.
- Sensor rail load: 4.107 mA; worst case (both pull-ups low): 5.511 mA (budget 100 mA).
- U1 dissipation (4.9991 - 3.3000) V * 4.107 mA = 6.98 mW (limit 800 mW).
- Camera: CAM_3V3 = 3.2925 V at 149.66 mA (camera connector budget 260 mA).
- Display: DISP_5V = 4.9261 V at 1.4778 A from PS2 (2 A adapter rating; model 1.5 A).
- USB-A stack A: USB1_5V = 4.9875 V at 249.4 mA (MPA 2 + Corneometer CM 825); USB2_5V =
  4.9985 V at 30.0 mA (USB-RS232 adapter, pH meter); stack total 279.4 mA (limit 500 mA).
- USB-A stack B: USB3_5V = 4.9985 V at 30.0 mA (BLE dongle, WristOx2 3150); stack total
  30.0 mA (limit 500 mA).
- Grounds: single GND net; connector GND contact 0.05 ohm in the path of each sensor
  return (SHT_GND etc. are separate nets joined to GND only through that contact).

## 6. I2C bus rise time (SkinShield_I2C_Bus.slx)

3.3 V -> 4.7 k pull-up -> 200 pF bus capacitance -> GND, 5 us transient.
t_r(30-70 %) = 0.8473 R C = 0.796 us; measured 0.788 us (limit 1.0 us, 100 kHz
Standard-mode). Increased bus capacitance needs smaller pull-ups or lower clock.

## 7. Data path (SkinShield_DataPath.slx)

Sample time 0.25 s, fixed-step discrete solver, 30 s run. `truth` From Workspace reads
`truth_ts` (30 s, 100 Hz grid, 12 columns): roomT, roomRH, lesionT, periT, contraT,
bodyT, pH_L, pH_R, HR, SpO2, hydL, hydR.

Scenario: baseline for t <= 10 s; cosine transition 10-15 s; cellulitis 15-30 s.
baseline  [26 55 33.2 32.8 32.7 36.8 5.4 5.1 76 98 48 52]
cellulitis[26 60 36.6 33.4 32.8 38.2 6.9 5.3 108 96 62 50]

Sensor blocks (MATLAB Function, state persistent):
- SHT85: tau 1.0 s (T) / 1.5 s (RH), noise +-0.10 C / +-0.75 %RH, resolution 0.01.
- MLX90614: 3 spots, tau 0.20 s, noise +-0.20 C, resolution 0.02 C.
- PhMeter: lesion + reference, tau 0.70 s, noise +-0.02 pH, resolution 0.01.
- PulseOx: integer HR noise +-2 bpm, SpO2 +-1 %.
- Exergen: manual capture t=1.0 s and 18.0 s, noise +-0.1 C, 0.1 C steps, valid flag.
- Hydration (optional): capture t=1.5 s and 18.0 s, noise +-2 a.u., valid flag.
- Assembly: 16 skinshield.iot.v1 fields + 6 status values:
  packet = [roomT, roomRH, bodyT, lesionT, perilesionalT, contralateralT, dPeri, dContra,
            pH_lesion, pH_reference, dPH, HR, SpO2, hyd_lesion, hyd_reference, dHyd]
  status = [allOk, channelsOk, bodyOk, hydrationOk, rangeOk, tNow]
  ranges: roomT 5..50, RH 0..100, skin T 20..45, pH 0..14, HR 30..220, SpO2 50..100,
  hydration 0..100, body 30..45.
- Checks: 31 packets at integer seconds 0..30; max errors in stable windows
  (t = 4..9 and 21..29); flags; exact delta propagation.

## 8. Protocol budget (computed in run_all)

I2C 100 kHz, 10 us/bit. Per cycle: SHT85 10 bytes (90 bits) + MLX90614 3 x 6 bytes
(162 bits) = 252 bits = 2.52 ms -> 0.252 % of a 1 s cycle (with optional TMP117/MAX30205
+ 10 bytes = 3.42 ms). SHT85 conversion 15 ms. UART pH 9600 8E1 (meter default; same 10
bits per byte as 8N1), 15-byte line = 15.6 ms at 2 Hz -> worst wait 500 + 15.6 ms. BLE
interval 30 ms. Worst packet latency = 15 + 2.52 + max(500 + 15.6, 30) = 533 ms < 1 s.

## 9. Assumptions

- Source/cable/connector contact resistances (0.05 ohm PSU/camera/display/header
  feeds, 0.05 ohm fuse and connector contacts), load budgets and 200 pF bus capacitance
  are design budgets; sensor currents and voltage limits come from the downloaded
  datasheets (MAX30205 current 0.6 mA is a design allocation).
- Jetson board load 0.8 A at 19 V (15.2 W) is an operating-point model; the real board
  current depends on workload and peripherals. Camera load 0.150 A and display load
  1.5 A are allocation models (connector budget 0.26 A; display adapter 2 A).
- USB instruments are allocation loads: MPA 2 0.25 A (USB-powered Corneometer base),
  USB-RS232 adapter 0.03 A and BLE dongle 0.03 A from the 5 V USB VBUS behind 0.05 ohm per
  port. The SevenExcellence meter (12 V adapter, 10 W), the WristOx2 (2x AAA) and the
  Exergen 740 (9 V battery) carry their own supplies. C+K MPA CTplus is Windows-only, so
  hydration is an optional/manual channel on the Linux Jetson.
- The 19 V path is modelled from PS1 to J16; the mains side of the PSU is not modelled.
- Decoupling capacitors, OE pull-up, I2C ESD diode part numbers are documented in notes
  but not simulated (DC operating point unaffected).
- The sensor, camera and display boards are represented by their supply-equivalent
  load and pin leakage.
- MLX90614 must be the 3 V medical version (D); never fit the 5 V A version.
- TMP117 and MAX30205 default to I2C 0x48: fit only one, or re-strap TMP117 to 0x49.
- Camera: 15-pin Raspberry Pi Camera Module v2 needs the 15-pin -> 22-pin CSI adapter
  cable for J20; JetPack 6.x includes the IMX219 driver, CAM0 may need enabling with
  `jetson-io.py`. Display: a DP-to-HDMI adapter (DP++ dual-mode) cable is required
  because the Orin Nano dev kit has no HDMI port.

## 10. References

- NVIDIA Jetson Orin Nano Developer Kit user guide and carrier board specification
  (SP-11324-001): power jack, 40-pin header current table, CSI connectors, DisplayPort
  and USB-C power notes (docs.nvidia.com, checked 2026-12-26).
- Raspberry Pi Camera Module v2 (Sony IMX219) datasheet / product documentation.
- Sensirion SHT85 datasheet; Melexis MLX90614 datasheet; TI TMP117 datasheet;
  Maxim MAX30205 product page; Exergen TemporalScanner 740 datasheet; Mettler Toledo
  InLab Surface Pro-ISM datasheet; Nonin WristOx2 3150 white paper (local copies in
  IOT_SONSOR WING lit papers/sensor_docs).
- SkinShield digital twin packet schema and presets: IOT_SENSOR_SIMULATION/index.html
- MathWorks: Simscape Electrical, Connection Port/Label, Stateflow EMChart docs.
