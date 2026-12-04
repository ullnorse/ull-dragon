// ull-dragon rev 0.1 pin map and I2C addresses.
#pragma once

#define PIN_I2C_SDA     6
#define PIN_I2C_SCL     7
#define PIN_LEDS        8   // 2x WS2812B-2020: LED 0 = left eye, LED 1 = right eye
#define PIN_BOOT_BUTTON 9   // active low, external 10k pull-up
// Not used by the self-test (solder jumpers JP1/JP2, bridged by default):
#define PIN_BMI270_INT1 3
#define PIN_BMP580_INT  4

#define ADDR_MMC5603 0x30
#define ADDR_SHT40   0x44
#define ADDR_BMP580  0x46
#define ADDR_BMI270  0x68
