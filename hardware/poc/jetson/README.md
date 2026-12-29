# SkinShield POC v1 - Jetson Nano bring-up software

Everything you run on the Jetson Nano to bring the bench POC to life: a live
dashboard on the college PC monitor (HDMI) showing room temperature/humidity
(DHT11), heart rate + SpO2 (MAX30100), skin temperature (DS18B20) and the manual
body-temperature entry.

```
jetson/
  README.md            this file: step-by-step bring-up
  selftest.py          hunts the MAX30100 (all i2c buses) and DHT11 (all 40-pin GPIOs), PASS/FAIL + hints
  diag.py              diagnostic report: i2cdetect for 0x57 on every bus, PART_ID, GPIO pin state, errors
  autopilot.py         runs the scan, then starts the dashboard on the bus / pin where the sensors answer
  poc_app.py           live dashboard: sensor threads + web page on http://127.0.0.1:8080
  start_poc.sh         runs autopilot.py + Chromium kiosk on the HDMI monitor
  skinlib/
    max30100.py        MAX30100 I2C driver (smbus, 0x57, PART_ID 0x11)
    max30102.py        MAX30102 I2C driver (same boards with the newer chip, PART_ID 0x15)
    hr_spo2.py         HR + SpO2 estimator from the raw PPG (prototype, not a medical device)
    dht11.py           DHT11 single-wire reader (Jetson.GPIO, BCM 4 = pin 7)
    ds18b20.py         DS18B20 backends: w1 sysfs or pydigitemp UART
    sim.py             simulated sensors for --demo (no hardware needed)
```

## 0. Before you power on (1 minute)

1. Power is OFF and the 5 V 4 A adapter is unplugged. J48 jumper **fitted**
   (barrel-jack power).
2. Look at the breadboard: + rail (red line) to - rail (blue line) must NOT be a
   short. C1..C4 electrolytics: + leg (long, opposite the stripe) in the + rail,
   striped leg in the - rail.
3. HDMI cable: Jetson HDMI -> college PC monitor (unplug the PC's video cable
   from the monitor first). Keyboard + mouse: USB, or SSH over Ethernet.
4. Plug the 5 V 4 A adapter into the Jetson DC barrel jack -> the Jetson boots to
   the JetPack desktop on the college PC monitor.

If you have a multimeter, check before/while powering: 3V3 rail ~3.3 V between
+ and - rail, SDA/SCL idle ~2.5-3.3 V, DHT_DATA and DQ idle ~3.3 V.

## 1. One-time software setup on the Jetson (terminal)

Open a terminal on the Jetson (Ctrl+Alt+T) and run:

```bash
sudo apt update
sudo apt install -y i2c-tools python3-smbus
python3 -c "import Jetson.GPIO; print('Jetson.GPIO OK')"     # preinstalled on JetPack 4.6
```

If `Jetson.GPIO` is missing: `sudo pip3 install Jetson.GPIO`.
GPIO access needs root (simplest: run the commands below with `sudo`) or the
gpio group (see NVIDIA jetson-gpio README, udev rule 99-gpio.rules).

## 2. Check the I2C bus and the MAX30100

```bash
sudo i2cdetect -y -r 1
```

You must see **57** in the table (I2C address 0x57 = MAX30100). If the table is
all `--` while power is 3.3 V at the module, the two signal wires are the problem:
- **SDA / SCL swapped at the module.** Boards differ: some print `VIN GND SCL SDA
  INT`, others print `VIN GND SDA SCL INT`. Go by the module's own silkscreen. If
  the module has SDA before SCL, move the Jetson **pin 3 (SDA)** jumper to the SDA
  leg's column and the **pin 5 (SCL)** jumper to the SCL leg's column. The two
  4.7 k pull-ups are identical - one in each signal column, both to + rail.
- **VIN / GND**: the VIN leg's column wired to + rail, the GND leg's column to -
  rail. Module VIN leg to GND leg must read **+3.3 V** (not -3.3 V).
- **Continuity (power off)**: module SDA leg/column to Jetson pin 3, module SCL
  leg/column to Jetson pin 5. A jumper one column off or in the wrong row looks
  fitted but is open.
- `sudo i2cdetect -y -r 0` too - just to see every bus; pins 3/5 are bus 1 on the
  Jetson Nano.

## 3. Run the selftest

Copy this `jetson/` folder to the Jetson (USB stick, scp, git clone...) and run:

```bash
cd jetson
sudo python3 selftest.py
```

The selftest does not assume a pin or bus: it runs `i2cdetect` on every
`/dev/i2c-N` for the MAX30100, and if pin 7 (BCM 4) is stuck low it checks the
other 40-pin GPIOs for a pulled-up line that answers like a DHT11.

Expected output:

```
[1/3] MAX30100 on I2C ... MAX30100 found on /dev/i2c-1  PART_ID = 0x11  REV_ID = 0x11
      FIFO: ~100 samples in 2 s ... MAX30100: PASS (bus /dev/i2c-1)
[2/3] DHT11 ... reading 1: 26.0 C, 55.0 %RH ... DHT11: PASS (pin 7, BCM 4)
[3/3] DS18B20 ... (see section 6)
Summary: 2 / 3 sensors ready
```

If the DHT11 answers on another pin (for example pin 13 = BCM 27) the selftest
prints the BCM number and `autopilot.py` starts the dashboard on that pin.

Notes:
- **MAX30100 and MAX30102 are both supported automatically**: `PART_ID 0x11` uses
  `max30100.py`, `PART_ID 0x15` uses `max30102.py` (same 0x57 address, 6-byte FIFO
  sample; the selftest, autopilot and dashboard pick the driver from the chip ID).
  Many GY-MAX30100 boards actually carry the MAX30102 chip.
- DHT11 needs ~1-2 s between reads; the selftest waits for it.
- DS18B20: see section 6 (needs a 1-Wire master; everything else works without it).

## 4. Start the dashboard (readings on the college PC monitor)

First try the UI without hardware (any PC, or the Jetson):

```bash
python3 poc_app.py --demo        # then open http://127.0.0.1:8080
```

On the Jetson with the real sensors, one command auto-detects everything and starts
the dashboard:

```bash
sudo python3 autopilot.py        # scan sensors, then start the dashboard on port 8080
```

or, with the full-screen Chromium kiosk on the HDMI monitor:

```bash
sudo bash start_poc.sh           # autopilot.py + Chromium kiosk (waits until the page is up)
```

`autopilot.py` scans all I2C buses for 0x57 and all GPIO pins for the DHT11, then
passes the detected bus / pin to the app. If a sensor is missing it still starts
the dashboard; the sensor threads keep re-trying every few seconds, so a wire can
be fixed while the page stays open. Manual start still works:

```bash
sudo python3 poc_app.py [--i2c-bus N] [--dht-pin BCM]
```

What you should see on the monitor:
- **Room temperature / Room humidity** - DHT11, updates every ~2 s.
- **Heart rate / SpO2** - put your fingertip gently on the MAX30100 window (the
  red/IR LEDs must be covered, no strong light leaking in). Wait ~10-15 s while
  the page says "finger detected" until HR (bpm) and SpO2 (%) appear. The IR AC
  waveform is drawn live; a clean pulsating wave = good signal. Remove the finger
  and it goes back to "--".
- **Skin temperature** - the DS18B20 value (section 6). Press "Capture current
  skin T" with the probe on the lesion, on the perilesional skin and on the
  contralateral skin to fill the three tiles.
- **Body temperature** - type the reading of your own thermometer and press Enter.
- Footer pills show MAX30100 / DHT11 / DS18B20 status (green = working) - errors
  are printed there too.

## 5. What is measured, and what is a prototype

- HR: median inter-beat interval of the IR AC peaks. SpO2: ratio-of-ratios
  R = (ACred/DCred)/(ACir/DCir), SpO2 = 110 - 25 R (standard empirical
  calibration, uncalibrated here). This is a **prototype optical path, not a
  certified medical oximeter**.
- The green LED on the MAX30100 module and the red/IR glow at the window are
  normal.
- If HR is noisy: keep the finger still, cover the window fully, avoid direct
  light; the quality pill on the page shows the beat quality.

## 6. DS18B20 (skin temperature) - the 1-Wire part

The Jetson Nano has **no usable user-space 1-Wire master on a plain GPIO**: a
1-Wire bit-bang needs < 10 us timing (sysfs/cdev GPIO cannot do it) and the stock
JetPack 4.6 kernel has no active `w1-gpio` driver. That is why the dashboard's
DS18B20 tile says "not ready" until you pick one of these two routes:

### A) UART route (recommended, reported working on Jetson Nano with pydigitemp)

1. Rewire only the DS18B20 data line: **DQ -> Jetson pin 8 (TXD) AND pin 10
   (RXD) joined together** (remove the wire from pin 11; the 4.7 k pull-up R_DQ
   to 3V3 stays as it is). VDD -> 3V3, GND -> GND stay.
2. Stop the serial console on that UART (it would fight the 1-Wire signal):
   ```bash
   sudo systemctl stop nvgetty
   sudo systemctl disable nvgetty
   ```
3. Install the library and test:
   ```bash
   sudo pip3 install pydigitemp
   python3 - <<'EOF'
   from digitemp.master import UART_Adapter
   from digitemp.device import DS18B20
   bus = UART_Adapter('/dev/ttyTHS1')          # 40-pin UART (pins 8/10)
   print('ROMs:', bus.get_connected_ROMs())
   print('T =', DS18B20(bus).get_temperature(), 'C')
   EOF
   ```
4. `sudo python3 selftest.py` then shows `backend: pydigitemp UART ... DS18B20: PASS`
   and the dashboard fills the skin-temperature tile + capture buttons.

### B) Kernel w1-gpio with a device-tree overlay (advanced)

Needs kernel w1 modules (CONFIG_W1, CONFIG_W1_GPIO, CONFIG_W1_THERM) and a
`w1-gpio` device-tree entry for the DQ gpio (tegra-gpio line 50 for pin 11). Once
active, `/sys/bus/w1/devices/28-*/w1_slave` appears and the app picks it up
automatically (backend `w1 sysfs`).

## 7. Troubleshooting

### "0 / 3 sensors ready" - the shared power rail (check this first)

All three sensors share only two wires: the **+ rail (3V3, Jetson pin 1)** and the
**- rail (GND, Jetson pin 6)**. If all three fail, the problem is almost always those
rails - or a missing `sudo`.

1. **Did you run it with sudo?**  `sudo python3 selftest.py`. Without root the
   MAX30100 fails with `[Errno 13] Permission denied` and Jetson.GPIO raises a
   permission error -> 0 / 3 even though the hardware is fine.
2. **Multimeter, Jetson powered (adapter plugged in):**

   | Measure between | Expected | If wrong |
   |---|---|---|
   | Jetson pin 1 and pin 6 | 3.3 V | 5 V -> you are on pin 2 (off by one / counted from the wrong end) |
   | + rail hole and - rail hole | 3.3 V | 0 V -> feed jumper missing, in the wrong row, or a dead contact |
   | Jetson pin 1 and + rail hole | 3.3 V | 0 V -> the wire is in a column strip, not in the + rail row (along the red line) |
   | Jetson pin 6 and - rail hole | 0 V (connected) | floating -> the GND wire is misplaced |
   | + rail col 3 and + rail col 50 | 0 V (continuity) | open -> the board has split rails: fit the bridge jumpers col 31 <-> 33 on both rails |

3. **Pin layout reminder** (40-pin header, 2 rows of 20):
   ```
   pin 1  3V3    ●  ●  pin 2  5V
   pin 3  SDA    ●  ●  pin 4  5V
   pin 5  SCL    ●  ●  pin 6  GND
   pin 7  GPIO9  ●  ●  pin 8  UART TX
   pin 9  GND    ●  ●  pin 10 UART RX
   pin 11 GPIO   ●  ●  pin 12 ...
   ```
   Pin 1 is the 3V3 corner pin; the pin directly opposite it is 5 V (pin 2).
4. **Polarity:** 3V3 wire (pin 1) on the **+ rail** (red line), pin 6 wire on the
   **- rail** (blue line). If they were swapped, correct them - reverse polarity can
   damage the modules.
5. **Contacts:** the two feed wires must sit in the rail hole rows (along the
   red/blue lines), pushed in fully; try fresh jumpers; fit the col 31 <-> 33 rail
   bridges on both rails.
6. **Still 0 / 3 with 3.3 V on the rails?** Run the diagnostic report and paste it:
   ```bash
   sudo python3 diag.py
   sudo i2cdetect -y -r 1
   ```
   `diag.py` scans every `/dev/i2c-N` for 0x57, prints PART_ID (0x11 = MAX30100,
   0x15 = MAX30102 - both drivers included), the idle level of pin 7 and the full
   error texts.
   - 0x57 ACKs on bus 1 -> the chip is alive; the selftest/dashboard pick the
     MAX30100 (0x11) or MAX30102 (0x15) driver automatically. If it still fails,
     the problem is software/permission (run with `sudo python3`).
   - no 0x57 anywhere -> SDA/SCL wiring: pin 3 -> the column strip that has SDA, pin 5
     -> the strip that has SCL; module pins matched by its own silkscreen (VIN, GND,
     SCL, SDA); R_SDA / R_SCL 4.7 k in the SDA / SCL strips to + rail. Measure SDA and
     SCL (col 28 / col 27) to GND: expect 2.5-3.3 V idle (0 V = shorted).

### Power is 3.3 V but the Jetson detects nothing (the 2026-12-29 amrita-desktop case)

Observed there: 3.3 V power was present, `i2cdetect -y -r 1` was all `--`, pin 7 read
`0` (DHT stuck low). That is a **signal-side** failure, not a power failure. Check
in this order:

1. **Match the modules' own printed pin labels, not their left-to-right position.**
   - MAX30100: some GY-MAX30100 boards print `VIN GND SCL SDA INT` (guide layout),
     others `VIN GND SDA SCL INT`. On the second type the guide's columns put the
     module SDA on pin 5 and SCL on pin 3 = **SDA/SCL swapped -> no ACK**. Fix: put
     Jetson **pin 3 (SDA)** in the column of the module's **SDA** leg and **pin 5
     (SCL)** in the column of its **SCL** leg (the two 4.7 k pull-ups can stay, one
     per signal column).
   - DHT11: the module's `VCC`/`+` leg must be in the column wired to **+ rail**,
     `GND`/`-` in the column wired to **- rail**, `DATA`/`OUT` in the pin-7 column.
     A module printed `GND DATA VCC` (reverse of the guide) has **reversed power**
     -> DATA is held low. Re-seat the module the right way round and swap the two
     power jumpers accordingly. Module VCC leg to GND leg must read **+3.3 V**, not
     -3.3 V. (4-pin module: leave NC empty and put GND in a spare column wired to
     - rail.)
2. **Continuity from the sensor column to the Jetson header (power off).** Beep
   from the module's SDA leg to **pin 3**, SCL leg to **pin 5**, DHT DATA leg to
   **pin 7**. If the sensor side idles high but the Jetson pin reads low / no ACK,
   this jumper is open or on the wrong header pin (odd pins 1,3,5,7 are on one row;
   pin 1 is the 3.3 V corner pin).
3. **Idle levels on the sensor columns (power on):** DHT DATA column to GND = **3.3 V**;
   MAX SDA and SCL columns to GND = **2.5-3.3 V**. About 1.8 V on SDA/SCL = only the
   module's internal pull-up works (your R_SDA / R_SCL is not connected). 0 V on the
   DATA column = R_DHT rail leg in the - rail, R_DHT leg 1 not in that column, or
   the pin-7 jumper landed in the DHT11 GND column.
4. Ignore raw smbus values such as `PART_ID 0x-79` or "0x57 ACKS on every bus":
   this Jetson's python smbus returns junk instead of raising on a NACK.
   `i2cdetect` is authoritative.

### Selftest looks stuck at `[1/3] MAX30100 on I2C`

That is the I2C scan, not the code hanging. After rewiring, SDA and/or SCL is usually
**shorted to GND, shorted to each other, or tied to a rail**, so the kernel I2C
transfer blocks. The current `selftest.py` puts a 3 s timeout on every bus and prints
`TIMEOUT - bus held low or shorted!`; older copies had no timeout.

1. `Ctrl+C`, then:
   ```bash
   sudo timeout 5 i2cdetect -y -r 1 ; echo "exit=$?"
   ```
   `exit=124` or no table = bus stuck.
2. Power off. Check the two signal columns:
   - **SDA and SCL must be two separate columns** - never the same 5-hole strip.
   - `SDA <-> SCL`, `SDA <-> GND`, `SCL <-> GND` must NOT read 0 ohm / beep.
   - SDA/SCL touch the + rail **only through their 4.7 k resistors**; only VIN and
     GND wires sit directly on the rails.
3. Power on, measure SDA-to-GND and SCL-to-GND at the columns: **2.5-3.3 V** each.
   `0 V` = the line is shorted/low; `~1.8 V` = the external 4.7 k pull-up is not in
   that column.
4. Check the MAX module: VIN leg to GND leg = **+3.3 V**; no wire from SDA/SCL/INT to
   a rail; the GND pin on a 7-pin board is wired.

### Other problems

| Symptom | Check |
|---|---|
| `selftest.py` hangs at `[1/3]` / `i2cdetect` TIMEOUT | bus held low: SDA/SCL shorted to GND, to each other, or to a rail. Ctrl+C; `sudo timeout 5 i2cdetect -y -r 1`; power off and check separate columns, no 0 ohm shorts, only VIN/GND on rails; power on SDA-GND and SCL-GND = 2.5-3.3 V |
| `i2cdetect -y -r 1` shows no 57 | SDA = pin 3, SCL = pin 5; VIN = col 25, GND = col 26; R_SDA/R_SCL 4.7 k to + rail; 3V3 on the rail; breadboard contacts |
| MAX30100 `PART_ID 0x15` | module has the MAX30102 chip - supported automatically since `max30102.py` (same dashboard, pill says MAX30102) |
| MAX30100 FIFO empty / no LED glow | mode register write failed - re-run `selftest.py`; make sure VIN is on the 3V3 rail (not 5 V) |
| DHT11 FAIL "no response" | DATA in col 7; R_DHT leg 1 col 7 row D, leg 2 + rail col 9; jumper pin 7 -> col 7 row A; run with sudo; wait 2 s after power |
| DHT11 checksum mismatch | loose jumper; short wires; retry (selftest retries 5x) |
| `RuntimeError: The current user does not have permissions ... gpiochip0` | run with `sudo`, or add your user to the gpio group (jetson-gpio README, 99-gpio.rules) |
| DS18B20 "no backend" | use route A (UART) or B (overlay) - section 6 |
| Dashboard does not open | `poc_app.py` still running? port 8080 taken? `python3 poc_app.py --port 8081` |

## 8. Run the dashboard off the Jetson (demo)

`python3 poc_app.py --demo` runs anywhere with Python 3 (standard library only):
simulated DHT11/DS18B20/MAX30100 feed the same page, so you can preview the UI on
the laptop. `--no-ds` skips the DS18B20 backend; `--ds-port /dev/ttyTHS1`
selects the UART port.
