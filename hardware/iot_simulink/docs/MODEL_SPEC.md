# SkinShield IoT Sensor Wing - Model Specification (v4: single 19 V input, all listed readings)

Date: 2026-12-26
Tools: MATLAB R2026a Update 3, Simulink, Simscape, Simscape Electrical (target build host:
DESKTOP-CKOCKQL). Run scripts in `scripts/`, results in `results/`.

> STATUS 2026-12-26: v4 design complete in the 3D circuit, BOM and these docs. The MATLAB
> tunnel to the college PC is offline, so `scripts/` / `.slx` still implement v3 and
> `results/` still holds the v1 run. Values in section 4 are nodal-check design values of
> the v4 netlist. When MATLAB is back: sync the Simulink builder to this spec, run
> `run_all`, regenerate `results/` and the schematic PNG.

## 1. Scope

Final reference circuit for the SkinShield device - the Sensor Interface Board (SIB), the
single 19 V input and its distribution, the I2C sensor interface, the camera, the display
and the USB / 12 V clinical instruments - covering every reading in the SkinShield table:

1. Room temperature + humidity: SHT85 (I2C 0x44).
2. Skin temperature (lesion / perilesional / contralateral): MLX90614 3 V medical (I2C 0x5A).
3. Body temperature: manual entry (user's own thermometer; no device component).
4. Skin hydration (optional/secondary): Corneometer CM 825 probe + MPA 2 on Jetson USB-A port 1.
5. Skin surface pH (lesion + normal skin): InLab Surface Pro-ISM + SevenExcellence pH
   meter, powered from the SIB 12 V rail (J9), RS232 -> USB-RS232 adapter -> port 2.
6. Heart rate + SpO2: Nonin WristOx2 3150 BLE -> BLE dongle -> Jetson USB-A port 3.
7. Image: Raspberry Pi Camera Module v2 (IMX219) on CSI J20 CAM0.
8. UI display: 7-inch 1024x600 HDMI monitor on DisplayPort J8 (DP++) via DP-to-HDMI.

Non-goals: no changes to the 37-class image model or the Jetson app; no clinical
validation claims; no PCB layout / EMI sign-off.

## 2. Architecture

```
SINGLE 19 V INPUT
  PS1 (19 V 3.42 A, 65 W) -> J1 19 V jack -> SW1 switch (0.02) -> F1 PTC 3 A (0.05) -> V19_BUS
      |-- D1 TVS SMBJ18A, C1 100 uF/35 V, C2 100 nF
      |-- J7 --(0.05 cable)--> JET_19V -> Jetson J16 DC jack (board load 23.75 ohm = 0.8 A)
      |-- U3 19 V -> 5 V buck 2.5 A (0.03 ohm) -> V5_SYS
      |       |-- J8 --(0.04)--> DISP_5V -> display (3.333 ohm = 1.5 A model)
      |       |-- U1 AMS1117-3.3 LDO -> V3V3_SENS (C10/C11 in, C12 out; Rq 1000, Rpass 470)
      |       |       |-- C13 100 nF, Rpu_SDA_B 4.7 k -> SDA_B, Rpu_SCL_B 4.7 k -> SCL_B
      |       |       |-- U2 VCCB
      |       |       +-- J3 VDD -> SHT85 (2200 ohm = 1.5 mA); J4 VDD -> MLX90614 (1650 ohm = 2.0 mA)
      |       +-- R_LED 330 ohm -> LED1 (2.0 V) -> GND
      +-- U4 19 V -> 12 V buck 2.3 A (0.03 ohm) -> V12_SYS
              +-- J9 --(0.07)--> V12_PH -> SevenExcellence 12 V IN (14.4 ohm = 0.833 A = 10 W)

JETSON 40-PIN (J2 harness, 4 wires)
  pin 1 3.3 V -> V3V3_JET (U2 VCCA, Rpu_SDA_A/Rpu_SCL_A 4.7 k, C14 100 nF)  [logic reference only]
  pin 3 SDA1 -> SDA_JET -> U2 SDA_A      pin 5 SCL1 -> SCL_JET -> U2 SCL_A      pin 6 GND
  pin 2 5 V: NOT USED
  U2 TXS0108E: A side SDA_JET/SCL_JET (VCCA = V3V3_JET), B side SDA_B/SCL_B (VCCB = V3V3_SENS)
      -> Rs_SDA 33 ohm -> SDA_SENS -> D2 ESD -> J3/J4 SDA
      -> Rs_SCL 33 ohm -> SCL_SENS -> D3 ESD -> J3/J4 SCL

JETSON HOST PORTS (5 V comes from the Jetson, itself fed from the single 19 V input)
  USB-A port 1 (stack A) -> MPA 2 (20 ohm = 0.25 A) -> Corneometer CM 825 probe (hydration)
  USB-A port 2 (stack A) -> USB-RS232 adapter (166.67 ohm = 30 mA) -> RS232 -> SevenExcellence
  USB-A port 3 (stack B) -> BLE dongle (166.67 ohm = 30 mA) -> BLE -> Nonin WristOx2 3150 (2x AAA)
  J20 CAM0 -> 3.3 V camera connector -> IMX219 (22 ohm = 0.15 A) + CSI ribbon
  J8 DisplayPort 1.2 (DP++) -> DP-to-HDMI adapter -> 7 in HDMI monitor (power from SIB J8)
```

## 3. Component values used in the model

| Block | Model | Value | Note |
|---|---|---|---|
| PS1 | subsystem | 19 V + 0.05 ohm | 19 V 65 W adapter, single input |
| J1, SW1, F1 | resistors | 0.05 / 0.02 / 0.05 ohm | jack contact, switch, PTC 3 A cold |
| D1 | resistor | 1e7 ohm | TVS SMBJ18A off-state leakage |
| U3 buck | subsystem | 5 V source + 0.03 ohm; input draw equivalent R = V19_BUS^2 / P_in (P_in = P_out / 0.90) | design equivalent 42.73 ohm |
| U4 buck | subsystem | 12 V source + 0.03 ohm; input draw equivalent R (P_in = P_out / 0.92) | design equivalent 32.69 ohm |
| J7 + 19 V cable | resistor | 0.05 ohm | to Jetson DC_IN |
| Jetson board load | resistor | 23.75 ohm | 0.8 A at 19 V = 15.2 W |
| J8 + display lead | resistor | 0.04 ohm | to DISP_5V |
| DISP | resistor | 3.333333 ohm | 1.5 A at 5 V |
| U1 LDO | subsystem | 3.3 V source + 0.05 ohm; Rq 1000 ohm IN-GND; Rpass 470 ohm IN-OUT | load ~3.5 mA |
| R_LED + LED1 | resistor + diode | 330 ohm + 2.0 V drop | ~9 mA |
| J9 + 12 V lead | resistor | 0.07 ohm | to PHMETER PWR |
| PHMETER 12 V load | resistor | 14.4 ohm | 10 W at 12 V (0.833 A) |
| Rpu_* | resistor | 4700 ohm | 4 I2C pull-ups (A and B side, SDA and SCL) |
| Rs_* | resistor | 33 ohm | series protection SDA/SCL |
| D2, D3 | resistor | 1e7 ohm | ESD diodes (off-state leakage) |
| J2 | 4-pin harness | connection labels | 3V3 -> V3V3_JET; SDA1 -> SDA_JET; SCL1 -> SCL_JET; GND |
| J3/J4 | 4-pin connectors | 0.05 ohm/pin | VDD, SDA, SCL, GND |
| SHT85 | subsystem | 2200 ohm | 1.5 mA at 3.3 V; 1 Gohm SDA/SCL leaks |
| MLX90614 | subsystem | 1650 ohm | 2.0 mA at 3.3 V; 1 Gohm SDA/SCL leaks |
| CAM | subsystem | 22 ohm | 0.150 A at 3.3 V from Jetson J20 |
| MPA2 | subsystem | 20 ohm | 0.25 A budget on USB1_5V |
| USBSERIAL | subsystem | 166.67 ohm | 30 mA on USB2_5V |
| BLEDONGLE | subsystem | 166.67 ohm | 30 mA on USB3_5V |
| Jetson USB rails | inside Jetson block | 5 V source + 0.05 ohm per port | USB1/2/3 5 V pins |

## 4. Design values (nodal check of the v4 netlist)

- 19 V single input: V19_JACK 18.910 V, V19_SW 18.874 V, V19_BUS 18.784 V; I = 1.804 A
  (34.3 W total). F1 drop 0.090 V (1.804 A < 3 A hold).
- Branches: Jetson 0.789 A (18.744 V at J16); U3 0.440 A input (8.26 W) -> 5 V rail
  4.955 V @ 1.486 A (7.43 W out); U4 0.575 A input (10.8 W) -> 12 V rail 11.975 V @
  0.828 A -> meter 11.917 V @ 0.828 A (9.86 W).
- Display DISP_5V 4.897 V @ 1.469 A; LED 9.0 mA; U1 input 8.5 mA.
- V3V3_SENS 3.3000 V; SHT85 VDD 3.2999 V; MLX90614 VDD 3.2999 V; load 3.504 mA; worst
  case 4.908 mA (both pull-ups low); U1 dissipation 5.8 mW; V3V3_JET 3.3000 V (3.6 uA).
- I2C idle high 3.2992 V (SDA_JET/SCL_JET), 3.2992 V (SDA_SENS/SCL_SENS); rise 0.788 us.
- Camera CAM_3V3 3.2925 V @ 149.7 mA (0.26 A budget).
- USB-A: port 1 4.9875 V @ 249.4 mA; ports 2 and 3 4.9985 V @ 30.0 mA; stack A 279.4 mA,
  stack B 30.0 mA (0.5 A per stacked connector).

## 5. Limits checked

| Limit | Source | Check |
|---|---|---|
| Jetson J16 9-20 V, 4.2 A max | NVIDIA carrier board spec | 18.744 V @ 0.789 A |
| Jetson 40-pin pin 2 5 V 0.5 A max | NVIDIA Table 5-3 | not connected |
| Jetson 40-pin pin 1 3.3 V 0.1 A max | NVIDIA Table 5-3 | 3.6 uA |
| Camera connector 3.3 V 0.26 A max | NVIDIA Table 5-3 | 149.7 mA |
| USB-A 0.5 A per stacked connector | NVIDIA Table 5-3 | stack A 279.4 mA; stack B 30.0 mA |
| Display 5 V +-5 % | 7 in monitor 5 V input | 4.897 V (2.1 % low) |
| pH meter 12 V input, 10 W | SevenExcellence | 11.917 V @ 0.828 A = 9.86 W |
| U3 5 V 2.5 A max | D24V22F5 | 1.486 A (59 %) |
| U4 12 V 2.3 A max | D36V28F12 | 0.828 A (36 %) |
| F1 3 A hold | PTC 30 V class | 1.804 A (60 %) |
| Sensor VDD limits | datasheets | SHT85 3.2999 V (2.15-5.5 V); MLX90614 3.2999 V (2.6-3.6 V) |
| I2C rise time <= 1.0 us | 100 kHz Standard-mode | 0.788 us |

## 6. Data path and protocol budget (unchanged v2 model)

- `SkinShield_DataPath.slx`: Ts 0.25 s, 30 s, baseline -> cellulitis; 31 packets of 16
  skinshield.iot.v1 fields + 6 status; all fields in tolerance in the stable windows;
  exact delta propagation. Body temperature and (optionally) hydration are manual-entry
  channels; pH is sampled at 2 Hz, I2C sensors at 1 Hz.
- Protocol: I2C 100 kHz, SHT85 10 bytes + MLX90614 3x6 bytes = 252 bits = 2.52 ms/cycle
  (0.252 %); UART 9600 8N1 15-byte line = 15.6 ms at 2 Hz; BLE interval 30 ms; worst
  packet latency 533 ms < 1 s.

## 7. Assumptions

- Buck converters are modelled as ideal voltage sources behind 0.03 ohm with an
  equivalent input resistor for their input power (90 % / 92 % efficiency). The real
  modules also need their input/output capacitors (C3-C9) - documented, not in DC.
- Decoupling capacitors C1-C14, TVS/ESD leakage and PTC cold resistance are documented
  but not all simulated in the DC operating point.
- The cameras/instruments are supply-equivalent loads (Rload per budget); no
  transistor-level models exist. Clinical accuracy is out of scope.
- The Corneometer CM 825 (via MPA 2) is optional/secondary (MPA CTplus is Windows-only);
  on Linux it is a manual/PC-export channel. SevenExcellence readings are entered via
  the RS232 link (9600 8E1). JetPack 6.x includes the IMX219 driver; enable CAM0 with
  jetson-io.py if needed.

## 8. References

- NVIDIA Jetson Orin Nano Developer Kit user guide + carrier board specification
  SP-11324-001 (power jack, 40-pin header table, CSI, DisplayPort, USB) - checked 2026-12-26.
- Raspberry Pi Camera Module v2 / Sony IMX219; Sensirion SHT85; Melexis MLX90614;
  Courage + Khazaka Corneometer CM 825 / MPA 2; Mettler Toledo SevenExcellence +
  InLab Surface Pro-ISM; Nonin WristOx2 3150 BLE (local copies in IOT_SONSOR WING lit papers).
- Pololu D24V22F5 and D36V28F12 regulator documentation.
- SkinShield digital twin packet schema: IOT_SENSOR_SIMULATION/index.html.
