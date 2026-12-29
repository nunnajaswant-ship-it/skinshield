# Hardware

SkinShield runs on a commodity edge board with a camera, a microphone and four skin/environment sensors.

> **Bench POC v1 (2026-12-29)** - proof of concept with the parts in hand: Jetson Nano Dev Kit
> (own 5 V 4 A adapter, J48 fitted) + DHT11 (room T/RH) + MAX30100 (HR + SpO2, I2C) + DS18B20
> (skin T, 1-Wire) on a breadboard + college PC monitor on HDMI; Simulink run 35/35 checks.
> See [poc/README.md](poc/README.md) (wiring guide, 3D circuit, BOM, Simulink).

## Board

| Item | Specification |
|---|---|
| Sensor board | **Raspberry Pi 4B** (4 GB) - the rig in the photo above |
| Inference target | **Jetson Nano 4 GB** Developer Kit (JetPack 4.6.6, TensorRT 8.2) |
| Camera | Raspberry Pi Camera Module on the CSI ribbon (v2/IMX219 on the Nano) |
| Microphone | Analog **MIC module** (VCC / GND / OUT) via an ADS1115 ADC, or a USB microphone |
| Power | 5 V / 4 A barrel jack on the Nano (10 W mode), battery pack for field use |

## Sensors

| Sensor | Model (example) | Interface | Measures |
|---|---|---|---|
| Temperature | DHT22 / DS18B20 / MLX90614 | GPIO / I2C | Skin and ambient temperature |
| Moisture | Capacitive soil-moisture sensor (repurposed for skin surface) | ADC | Surface hydration |
| Light | BH1750 | I2C | Incident light intensity (lux) |
| Colour | TCS34725 | I2C | Red / green / blue reflectance |

## Wiring summary

```
Raspberry Pi 4B
├── CSI   → Camera Module (image input)
├── GPIO  → temperature sensor (data)
├── I2C   → BH1750 (light), TCS34725 (colour)
├── ADC   → capacitive moisture sensor, MIC module OUT (text input)
└── GND/VCC rail → all modules
```

All modules sit on a single breadboard, so the whole rig is one self-contained unit.

### Porting the rig to the Jetson Nano

The Nano has **no ADC**, so two analog signals need a converter, and its camera support is narrower:

| Signal | On the Pi 4B | On the Jetson Nano |
|---|---|---|
| BH1750 light, TCS34725 colour, digital temperature | I2C-1 | I2C-1 on the 40-pin header - no change |
| Capacitive moisture (analog) | on-board ADC | **ADS1115** on I2C (0x48), channel A0 |
| MIC module (analog) | on-board ADC | **ADS1115** channel A1, or a USB audio dongle (simpler) |
| Camera | any CSI camera | **IMX219 (Pi Camera v2)** or IMX477. A Camera Module 3 (IMX708) does not enumerate on L4T 32.x |

Full bring-up and benchmark procedure: [`../deploy/README.md`](../deploy/README.md).

## Dashboard

A **Flask** web dashboard runs on the Pi and displays live readings:

| Metric | Example reading |
|---|---|
| Overall skin condition | Poor circulation |
| Temperature | 31.90 °C (LOW) |
| Light | 25.83 lux (LOW LIGHT) |
| Redness (R:G:B) | 45 : 45 : 45 (NORMAL) |
| Moisture | MOIST |

The dashboard is served locally, so it works without an internet connection.

## Why these sensors

Each sensor captures a signal that is clinically relevant but invisible in a single photograph:

- **Temperature** — local inflammation, infection and circulation.
- **Moisture** — barrier integrity, eczema and xerosis.
- **Light** — UV exposure and lesion visibility.
- **Colour (RGB)** — erythema, pigmentation and blanching.

Together with the photograph and the patient's description, they form the three-modality input that the model consumes.

## Photos

| File | Shows |
|---|---|
| `raspberry_pi_sensor_rig.png` | Full annotated rig: Raspberry Pi 4B, Camera Module, MIC module, moisture, temperature, light and colour sensors |
| `esp32_sensor_rig.jpeg` | Earlier ESP32 prototype on a perfboard |
| `dashboard.jpeg` | Live Flask dashboard running on the Pi |

## Status

- [x] Sensor rig assembled and reading live data
- [x] Camera Module and MIC module wired to the same Pi (bench setup)
- [x] Flask dashboard operational
- [ ] Camera + microphone integrated into a single enclosure
- [ ] Model deployed on-device (ONNX / TensorRT)
- [ ] Field pilot
