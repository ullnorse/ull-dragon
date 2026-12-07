# ull-dragon

A small ESP32-C6 dev board for learning: Wi-Fi 6, Bluetooth LE and Thread/Zigbee, four sensors on board, two RGB LEDs as eyes, and a dragon on the back.

<p align="center">
  <img src="docs/img/angle-front.png" alt="ull-dragon, front" width="48%">
  <img src="docs/img/angle-back.png" alt="ull-dragon, back" width="48%">
</p>

> **Status: rev 0.1, designed and checked, not built yet.** The pictures are 3D renders from KiCad. Nothing here has been powered up, so treat it as untested until a first batch has been brought up.

- 22.86 x 43.18 mm, 4 layers, blue solder mask, white silkscreen
- USB-C for power and programming, no external programmer needed
- Two 12-pin headers on a 2.54 mm grid, 20.32 mm apart (breadboard friendly)
- Every pin labelled on both sides, with the I2C addresses printed on the back

## What is on it

| Block | Part |
|---|---|
| MCU | ESP32-C6-MINI-1-N4 (Wi-Fi 6, BLE 5, 802.15.4, 4 MB flash) |
| USB | USB-C, native USB Serial/JTAG, SRV05-4 ESD protection, 0.5 A resettable fuse and 5 V TVS on VBUS, Schottky diode to the 5V pin |
| 3.3 V | RT9080-33 regulator (600 mA, 2 uA quiescent), output through solder jumper JP3 (bridged; cut it to measure 3.3 V current) |
| Power LED | Red, lit only when USB is plugged in, so it draws nothing on battery power |
| 5V sense | 1M/1M divider on the 5V pin, to IO4 through solder jumper JP4 (open; see below) |
| Temperature / humidity | Sensirion SHT40, I2C `0x44`, on a copper-free, slotted corner to keep board heat away |
| Accelerometer + gyroscope | Bosch BMI270, I2C `0x68`, INT1 to IO3 through solder jumper JP1 |
| Magnetometer | MEMSIC MMC5603NJ, I2C `0x30`, at the left edge away from the regulator |
| Pressure | Bosch BMP580, I2C `0x46`, INT to IO4 through solder jumper JP2 (bridged) |
| LEDs | 2x WS2812B-2020 chained on IO8, chain output on test pad TP1 |
| Buttons | RESET (EN) and BOOT (IO9) |
| Mounting | 4x M2 holes (2.2 mm) |

I2C is on IO6 (SDA) and IO7 (SCL) with 4.7k pull-ups, shared by all sensors and the left header.

<p align="center">
  <img src="docs/img/front.png" alt="Front" width="36%">
  &nbsp;&nbsp;&nbsp;
  <img src="docs/img/back.png" alt="Back" width="36%">
</p>

## Pinout

Top to bottom, USB connector at the bottom:

| Left header (J3) | Right header (J4) |
|---|---|
| RST | TX |
| IO2 | RX |
| IO3 | IO23 |
| IO4 | IO22 |
| IO5 | IO21 |
| IO0 | IO20 |
| IO1 | IO19 |
| IO6 / SDA | IO18 |
| IO7 / SCL | IO9 / BOOT |
| IO14 | GND |
| IO15 | 3V3 |
| GND | 5V |

Power pins, read before wiring:

- **5V** is USB VBUS after the fuse and a Schottky diode, so it reads about 0.3-0.45 V below the USB voltage. You can feed 5.0 V into it (5.5 V absolute maximum, set by the regulator); the diode stops that current flowing back into the computer when USB is plugged in too. The pin has no reverse-polarity or surge protection, so check polarity before connecting a supply.
- **3V3** is the regulator output (after JP3). Do not power the board through this pin: current can flow backwards through the regulator into the 5V side. If you must, cut JP3 first, and never feed it while USB or the 5V pin is also powered.
- **Reading the 5V pin voltage.** Cut JP2 (the pressure sensor interrupt) and bridge JP4. IO4 then reads half the 5V pin voltage (ADC with 12 dB attenuation). Both jumpers share IO4, so use one or the other.

Test pad: TP1, the LED chain output (front). Everything else worth probing is on a header pin; LED data in (IO8) can be probed at R6 or the left LED.

## Good to know

- **Temperature readings.** The SHT40 sits in the bottom-left corner on an island with no copper and two milled slots, fed by thin tracks. That keeps most board heat away, but for the best reading still measure right after wake, before Wi-Fi and the LEDs come on.
- **Magnetometer.** It sits at the left edge, away from the regulator, the 3.3 V jumper and the USB power path, but the board still adds a fixed offset; calibrate it out in software.
- **USB.** D+ and D- run straight from the module to the connector with no series resistors (full-speed USB only; there was no room for the footprints).
- **Low power.** In deep sleep with the board fed from the 5V pin or a battery, the regulator takes about 2 uA, the two eye LEDs about 1 uA each when dark, the sensors a few uA in their sleep modes the 5V-sense divider about 2.5 uA, and the USB ESD chip (its supply pin sits on the 5V net) up to 5 uA. The power LED stays off without USB. Expect roughly 15-25 uA in total, not measured yet.
- **Revision mark.** The revision and date are etched on an inner copper layer, so both outer sides stay clean.
- **Headers** are not fitted by the fab; solder them yourself.

## Firmware

`firmware/selftest/` is a bring-up self-test for ESP-IDF: chip info, I2C scan, sensor IDs and one reading from each, LED colours, BOOT button, Wi-Fi scan and a PASS/FAIL summary over the USB console. It builds for the ESP32-C6 but has not run on hardware yet. See its README for build and flash commands.

## Manufacturing

The module and three of the sensors need the fab's standard assembly service, which takes panels of at least 70 x 70 mm with rails. So the board is ordered as a panel of two, with tooling holes, three panel fiducials and mouse-bite tabs on the long edges.

<p align="center">
  <img src="docs/img/panel.png" alt="Assembly panel with two boards" width="55%">
</p>

- `extra/panel/build_panel.sh` rebuilds the panel with KiKit, exports Gerbers, drill, BOM and placement files into `mfg/<date>/`, and runs the order checks (board DRC with schematic parity, ERC, panel DRC, exports against a fresh export).
- Placement rotations and origins are converted to the fab's footprints with `extra/panel/rotations.csv`. They have not been confirmed in the fab's assembly preview yet; check it when ordering.

## Files

| Path | Contents |
|---|---|
| `boards/ull-dragon/` | KiCad project (schematic and board), with project symbols, footprints and 3D models in `lib/` |
| `boards/ull-dragon-kicad10/` | The same design in KiCad 10.0 format, generated by `extra/export_released_kicad.sh`; do not edit by hand |
| `boards/ull-dragon-kicad9/` | The same design in KiCad 9.0 format (also the copy for Altium Designer), generated by the same script; do not edit by hand |
| `boards/ull-dragon-panel/` | The assembly panel, generated; do not edit by hand |
| `extra/art/` | `make_silk.py`, which writes the silk labels and back artwork into the board (the source picture it reads is not in the repository) |
| `extra/panel/` | Panel build, export and check scripts |
| `extra/export_released_kicad.sh` | Writes the KiCad 10.0 and 9.0 copies of the design |
| `mfg/` | Exported panel Gerbers, drill, BOM (`bom.csv`), placement (`cpl.csv`) and check results (`checks.md`) |
| `firmware/selftest/` | Bring-up self-test firmware |
| `docs/img/` | The renders on this page |

## Opening the design

The design is kept in a **KiCad 10.99 development build** (the 10.99.0 build that ships with Backplane). Its files in `boards/ull-dragon/` use a newer file format than any released KiCad, so **KiCad 10.0 and older cannot open them**. An official KiCad nightly may not open them either.

**With a released KiCad, use the copy for your version:**

| KiCad | Open |
|---|---|
| 10.0 (checked with 10.0.8) | `boards/ull-dragon-kicad10/ull-dragon.kicad_pro` |
| 9.0 | `boards/ull-dragon-kicad9/ull-dragon.kicad_pro` |

Install KiCad from [kicad.org](https://www.kicad.org/download/). Each folder holds the same schematic and board saved in that version's format, with the project's own symbols, footprints and 3D models in `lib/`, so it needs no library setup. Both are generated by `extra/export_released_kicad.sh` from the main design, so changes made there do not flow back. Send changes against `boards/ull-dragon/`, or describe them in an issue. KiCad 8 and older cannot open any of them; to look at the board without KiCad, use the Gerbers in `mfg/` (any Gerber viewer) or the renders on this page.

Using Altium Designer instead? See [Opening the design in Altium Designer](#opening-the-design-in-altium-designer) below.

The assembly panel in `boards/ull-dragon-panel/` is also saved by the 10.99 build.

## Opening the design in Altium Designer

You do not need KiCad or any programming tools for this. Altium can convert the KiCad files into an Altium project. It takes about ten minutes the first time.

> **Before you start:** this conversion has not been tried in Altium yet, and Altium does not say which KiCad versions its converter reads. The files below are the oldest KiCad format the design can be saved in (KiCad 9.0). If the conversion fails, open an issue on this repository and say which Altium version you have.

### Step 1: Download the design

1. On this repository's GitHub page, click the green **Code** button, then **Download ZIP**.
2. Find the downloaded `ull-dragon-main.zip` (usually in your Downloads folder), right-click it and choose **Extract All…**, then **Extract**.
3. Inside the extracted folder, the files you need are in `boards` → `ull-dragon-kicad9`. Use only this folder. The other folders are saved in formats Altium cannot read.

### Step 2: Install Altium's KiCad converter (once)

1. In Altium Designer, click your account name or icon at the top right of the window and choose **Extensions and Updates**.
2. Find **KiCad Importer** in the list. If it shows a download or install button, click it.
3. Restart Altium when it asks you to.

If **KiCad Importer** already shows as installed, skip this step.

### Step 3: Convert the design

1. Click **File » Import Wizard**, then **Next**.
2. On **Select Type of Files to Import**, choose **KiCad Design Files**, then **Next**.
3. On **KiCad Design Files**, click **Add**, go to the `ull-dragon-kicad9` folder and choose `ull-dragon.kicad_pro`. If the list does not then show `ull-dragon.kicad_sch` and `ull-dragon.kicad_pcb` as well, click **Add** again and add those two files from the same folder. Click **Next**.
4. On **Importing KiCad Libraries**, nothing is needed (the parts are stored inside the design files). Click **Next**.
5. On **General Options**, tick **Log All Errors** and **Log All Warnings**, then **Next**.
6. On **Log of Analyzing**, read the list. Warnings are normal; write down any errors. Click **Next**.
7. On **General Import Options**, click the folder icon next to **Output Directory** and pick an empty folder for the new Altium files, for example a new folder called `ull-dragon-altium`. Click **Next**.
8. On the schematic, board and **Current Board Layer Mapping** pages, keep the settings Altium suggests and click **Next**. The board has 4 copper layers, top to bottom: **F.Cu** (top), **In1.Cu** (ground), **In2.Cu** (3.3 V), **B.Cu** (bottom). Each should map to its own Altium copper layer.
9. Wait until the progress bars reach 100%, then click **Finish**.

Altium opens the new project (`.PrjPcb`) in the **Projects** panel. Any problems are listed in the **Messages** panel.

### Step 4: Check the result

The conversion copies parts, wiring and copper, but some settings do not carry over exactly. Before you change or manufacture anything from the Altium copy:

1. **Compare with the original.** Open the schematic and board and compare them with the pictures on this page. All parts should be there, and the back of the board should show the dragon artwork.
2. **Set the design rules.** Open **Design » Rules** and make sure these values are set (all in mm):

   | Rule | Value |
   |---|---|
   | Clearance between copper | 0.15 (0.127 at the tightest spots) |
   | Track width | 0.15 for signals, 0.3 for power (VBUS, +3V3, GND), 0.127 minimum |
   | Vias | 0.5 diameter, 0.3 hole (0.45 / 0.2 minimum) |
   | Copper to board edge | 0.3 |
   | Hole to hole | 0.25 |

3. **Refill the copper areas.** Use **Tools » Polygon Pours » Repour All**. The ground areas on every layer must be refilled after the conversion.
4. **Run the design rule check.** Use **Tools » Design Rule Check**, then **Run Design Rule Check**. The original KiCad design has no errors, so any errors here come from the conversion. Look at them before trusting the Altium copy.

The KiCad files in `boards/ull-dragon/` remain the original. Changes made in Altium do not flow back to them.

## Credits

The form factor follows the Reil Industrial ESP32-C6 dev board. The back artwork is fan art of Blue-Eyes White Dragon from Yu-Gi-Oh!, which belongs to its rights holders; this is a personal project and is not for sale.
