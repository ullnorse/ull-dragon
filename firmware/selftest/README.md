# ull-dragon self-test firmware

Checks a freshly assembled ull-dragon board and prints a PASS/FAIL report on the USB console.

**Status: build-tested only.** It compiles for `esp32c6`, but no board exists yet, so it has never been flashed or run. The expected output below is what the code prints, with example values.

## What it tests

| Step | Check | Result |
|---|---|---|
| Chip | model, revision, flash size, MAC, IDF version, reset reason | FAIL if not an ESP32-C6 with 4 MB flash |
| I2C scan | all addresses 0x08-0x77 on IO6 (SDA) / IO7 (SCL) | FAIL if 0x30, 0x44, 0x46 or 0x68 is missing; other addresses are flagged only (could be a Qwiic device) |
| SHT40 | serial number (command 0x89) with CRC, one temperature/humidity reading | FAIL outside -10..60 C or 0..100 %RH |
| BMP580 | chip id (reg 0x01 = 0x50), NVM status, one forced pressure/temperature reading | FAIL outside 300..1100 hPa or -10..60 C |
| BMI270 | chip id (reg 0x00 = 0x24), soft reset, chip id again | acceleration is **not** measured: that needs Bosch's 8 kB config file upload, left out to keep this small |
| MMC5603NJ | product id (reg 0x39 = 0x10), one field reading | FAIL if the magnitude is outside 0.1..2.0 G |
| LEDs | both eyes red, green, blue, white, off, 400 ms each, dim | VISUAL: check by eye; FAIL only on a driver error |
| Button | press BOOT (IO9) within 10 s | SKIP on timeout; FAIL if the pin is low the whole time |
| Wi-Fi | one scan | PASS with at least one access point; prints the count and strongest RSSI, no names |

Overall is FAIL if any step is FAIL. SKIP and VISUAL do not fail it. Afterwards the eyes breathe blue slowly (PASS) or blink red (FAIL) until reset. The interrupt lines (BMI270 INT1 on IO3, BMP580 INT on IO4) are not tested.

## Build, flash, monitor

Needs ESP-IDF v5.5.1 with the `esp32c6` toolchain. On this machine it is in `/mnt/data/espressif`, and `build.sh` sets it up and runs `idf.py`:

```sh
./build.sh                                   # build
./build.sh -p /dev/ttyACM0 flash monitor     # flash and open the console
```

With your own ESP-IDF shell (`. $IDF_PATH/export.sh`):

```sh
idf.py build
idf.py -p /dev/ttyACM0 flash monitor
```

Plug in USB-C; the board shows up as a USB serial port (`/dev/ttyACM0` on Linux) and flashes with no buttons. If it does not, hold BOOT, tap RESET, release BOOT, and flash again. Leave the monitor with `Ctrl+]`. Press RESET to run the test again.

## Expected output

```
===== ull-dragon self-test =====

[1/6] Chip info
  chip model    : ESP32-C6
  chip revision : v0.2
  flash size    : 4 MB
  MAC           : 40:4C:CA:12:34:56
  IDF version   : v5.5.1
  reset reason  : power-on (1)
[PASS  ] Chip       ESP32-C6 v0.2, 4 MB flash

[2/6] I2C scan (SDA IO6, SCL IO7)
  0x30  MMC5603NJ
  0x44  SHT40
  0x46  BMP580
  0x68  BMI270
[PASS  ] I2C scan   4 found, 0 of 4 expected missing, 0 unexpected

[3/6] Sensors
[PASS  ] SHT40      serial 0x1234ABCD (CRC ok), 23.41 C, 45.2 %RH
[PASS  ] BMP580     chip id 0x50, 1008.52 hPa, 24.10 C
[PASS  ] BMI270     chip id 0x24, soft reset ok (accel not measured: needs config upload)
[PASS  ] MMC5603NJ  product id 0x10, X 0.210 Y -0.105 Z 0.402 G, |B| 0.466 G
  (BMI270 INT1 on IO3 and BMP580 INT on IO4 are not tested.)

[4/6] LEDs
  Watch the eyes: both should show red, green, blue, white, then off (dim).
  both eyes red
  both eyes green
  both eyes blue
  both eyes white
  both eyes off
[VISUAL] LEDs       sequence sent; check by eye: red, green, blue, white, off on both

[5/6] BOOT button
  Press the BOOT button within 10 s...
[PASS  ] Button     BOOT press seen on IO9

[6/6] Wi-Fi scan
  Scanning 2.4 GHz, takes a few seconds...
[PASS  ] Wi-Fi      7 access points, strongest -48 dBm

================ SUMMARY ================
  Chip       PASS    ESP32-C6 v0.2, 4 MB flash
  I2C scan   PASS    4 found, 0 of 4 expected missing, 0 unexpected
  ...
=========================================
OVERALL: PASS
Eyes: slow blue breathing. Press RESET to run again.
```

A missing sensor also prints an I2C error line from the ESP-IDF driver before its `[FAIL  ]` line.
