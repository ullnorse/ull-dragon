# ull-dragon

A small ESP32-C6 dev board for learning: USB-C, on-board sensors and two RGB LEDs as eyes, with dragon artwork planned for the back silkscreen. For personal use, not for sale.

Status: schematic first draft (rev 0.1). Board layout and artwork not started.

## Hardware

| Block | Part |
|---|---|
| MCU | ESP32-C6-MINI-1-N4 (Wi-Fi 6, BLE, 802.15.4, 4 MB flash) |
| USB | USB-C, native USB Serial/JTAG, USBLC6-2SC6 ESD protection |
| 3.3 V | AP2112K-3.3 LDO |
| Temperature / humidity | Sensirion SHT40, I2C 0x44 |
| Accelerometer + gyroscope | Bosch BMI270, I2C 0x68, INT1 to IO3 through solder jumper JP1 |
| Magnetometer | MEMSIC MMC5603NJ, I2C 0x30 |
| Pressure | Bosch BMP580, I2C 0x46, INT to IO4 through solder jumper JP2 |
| LEDs | 2x WS2812B-2020 chained on IO8, chain output on test pad TP1 |
| Buttons | RESET (EN), BOOT (IO9) |
| Connectors | Qwiic (JST-SH 4-pin), 2x 12-pin 2.54 mm headers |

I2C: IO6 = SDA, IO7 = SCL, 4.7k pull-ups, shared by all sensors and the Qwiic connector.

Headers, top to bottom:

- Left (J3): RST, IO2, IO3, IO4, IO5, IO0, IO1, IO6/SDA, IO7/SCL, IO14, IO15, GND
- Right (J4): TX, RX, IO23, IO22, IO21, IO20, IO19, IO18, IO9/BOOT, GND, 3V3, 5V

## Files

| Path | Contents |
|---|---|
| `boards/ull-dragon/` | KiCad project (schematic; board to come) |
| `boards/ull-dragon/lib/` | Project symbols, footprints and 3D models |
| `datasheets/` | Local datasheet copies (not in git) |
