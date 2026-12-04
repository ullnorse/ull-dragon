// One ID check and one measurement per sensor. Register addresses and values are
// from the datasheets in datasheets/ (SHT40, BMP580, BMI270, MMC5603NJ).
#include "sensors.h"
#include "board.h"
#include <math.h>
#include <stdio.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"

#define I2C_HZ         100000
#define I2C_TIMEOUT_MS 100

static void delay_ms(int ms)
{
    vTaskDelay(pdMS_TO_TICKS(ms) + 1);
}

static i2c_master_dev_handle_t open_dev(i2c_master_bus_handle_t bus, uint8_t addr)
{
    i2c_device_config_t cfg = {
        .dev_addr_length = I2C_ADDR_BIT_LEN_7,
        .device_address = addr,
        .scl_speed_hz = I2C_HZ,
    };
    i2c_master_dev_handle_t dev = NULL;
    i2c_master_bus_add_device(bus, &cfg, &dev);
    return dev;
}

static esp_err_t reg_read(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t *buf, size_t len)
{
    return i2c_master_transmit_receive(dev, &reg, 1, buf, len, I2C_TIMEOUT_MS);
}

static esp_err_t reg_write(i2c_master_dev_handle_t dev, uint8_t reg, uint8_t value)
{
    uint8_t buf[2] = {reg, value};
    return i2c_master_transmit(dev, buf, sizeof(buf), I2C_TIMEOUT_MS);
}

// ---- SHT40 ---------------------------------------------------------------

// CRC-8, polynomial 0x31, init 0xFF (datasheet: CRC(0xBEEF) = 0x92).
static uint8_t sht_crc(const uint8_t *data)
{
    uint8_t crc = 0xFF;
    for (int i = 0; i < 2; i++) {
        crc ^= data[i];
        for (int bit = 0; bit < 8; bit++) {
            crc = (crc & 0x80) ? (uint8_t)((crc << 1) ^ 0x31) : (uint8_t)(crc << 1);
        }
    }
    return crc;
}

// Send a command, wait, read two 16-bit words (each followed by a CRC).
static bool sht_command(i2c_master_dev_handle_t dev, uint8_t cmd, uint16_t *w0, uint16_t *w1)
{
    uint8_t rx[6];
    if (i2c_master_transmit(dev, &cmd, 1, I2C_TIMEOUT_MS) != ESP_OK) return false;
    delay_ms(10); // high-precision measurement takes up to 8.3 ms
    if (i2c_master_receive(dev, rx, sizeof(rx), I2C_TIMEOUT_MS) != ESP_OK) return false;
    if (sht_crc(&rx[0]) != rx[2] || sht_crc(&rx[3]) != rx[5]) return false;
    *w0 = (uint16_t)(rx[0] << 8 | rx[1]);
    *w1 = (uint16_t)(rx[3] << 8 | rx[4]);
    return true;
}

bool sht40_test(i2c_master_bus_handle_t bus, char *detail, size_t len)
{
    i2c_master_dev_handle_t dev = open_dev(bus, ADDR_SHT40);
    uint16_t a, b;
    bool ok = false;

    if (!dev || !sht_command(dev, 0x89, &a, &b)) { // read serial number
        snprintf(detail, len, "serial number read failed (no ACK or bad CRC)");
    } else {
        uint32_t serial = (uint32_t)a << 16 | b;
        if (!sht_command(dev, 0xFD, &a, &b)) { // measure T and RH, high precision
            snprintf(detail, len, "serial 0x%08lX ok, measurement failed", (unsigned long)serial);
        } else {
            float t = -45.0f + 175.0f * a / 65535.0f;
            float rh = -6.0f + 125.0f * b / 65535.0f;
            ok = t > -10 && t < 60 && rh >= 0 && rh <= 100;
            snprintf(detail, len, "serial 0x%08lX (CRC ok), %.2f C, %.1f %%RH%s",
                     (unsigned long)serial, t, rh, ok ? "" : " (out of range)");
        }
    }
    if (dev) i2c_master_bus_rm_device(dev);
    return ok;
}

// ---- BMP580 --------------------------------------------------------------

bool bmp580_test(i2c_master_bus_handle_t bus, char *detail, size_t len)
{
    i2c_master_dev_handle_t dev = open_dev(bus, ADDR_BMP580);
    uint8_t id = 0, status = 0, d[6];
    bool ok = false;

    if (!dev || reg_read(dev, 0x01, &id, 1) != ESP_OK) { // CHIP_ID
        snprintf(detail, len, "no response");
    } else if (id != 0x50) {
        snprintf(detail, len, "chip id 0x%02X, expected 0x50", id);
    } else if (reg_read(dev, 0x28, &status, 1) != ESP_OK || (status & 0x06) != 0x02) {
        // STATUS: nvm_rdy (bit 1) must be 1, nvm_err (bit 2) must be 0
        snprintf(detail, len, "chip id 0x50 ok, status 0x%02X (NVM not ready or error)", status);
    } else {
        // ODR_CONFIG 0x37: deep_dis | default ODR | pwr_mode. Standby first, then one forced measurement.
        esp_err_t err = reg_write(dev, 0x37, 0xF0);
        delay_ms(5);
        if (err == ESP_OK) err = reg_write(dev, 0x36, 0x40); // OSR_CONFIG: press_en, 1x/1x
        if (err == ESP_OK) err = reg_write(dev, 0x37, 0xF2); // forced mode
        delay_ms(20);
        if (err == ESP_OK) err = reg_read(dev, 0x1D, d, 6); // TEMP xlsb/lsb/msb, PRESS xlsb/lsb/msb
        if (err != ESP_OK) {
            snprintf(detail, len, "chip id 0x50 ok, measurement failed");
        } else {
            int32_t t_raw = (int32_t)((uint32_t)d[2] << 24 | (uint32_t)d[1] << 16 | (uint32_t)d[0] << 8) >> 8;
            uint32_t p_raw = (uint32_t)d[5] << 16 | (uint32_t)d[4] << 8 | d[3];
            float t = t_raw / 65536.0f;
            float p = p_raw / 64.0f;
            ok = t > -10 && t < 60 && p > 30000 && p < 110000;
            snprintf(detail, len, "chip id 0x50, %.2f hPa, %.2f C%s", p / 100.0f, t,
                     ok ? "" : " (out of range)");
        }
    }
    if (dev) i2c_master_bus_rm_device(dev);
    return ok;
}

// ---- BMI270 --------------------------------------------------------------

// The BMI270 gives no accelerometer data until its 8 kB config file is uploaded.
// That is left out here: this test checks the chip id, does a soft reset and
// checks that the chip answers with the same id again.
bool bmi270_test(i2c_master_bus_handle_t bus, char *detail, size_t len)
{
    i2c_master_dev_handle_t dev = open_dev(bus, ADDR_BMI270);
    uint8_t id = 0, id_after = 0;
    bool ok = false;

    if (!dev || reg_read(dev, 0x00, &id, 1) != ESP_OK) { // CHIP_ID
        snprintf(detail, len, "no response");
    } else if (id != 0x24) {
        snprintf(detail, len, "chip id 0x%02X, expected 0x24", id);
    } else if (reg_write(dev, 0x7E, 0xB6) != ESP_OK) { // CMD: softreset
        snprintf(detail, len, "chip id 0x24 ok, soft reset command not acknowledged");
    } else {
        delay_ms(20);
        ok = reg_read(dev, 0x00, &id_after, 1) == ESP_OK && id_after == 0x24;
        snprintf(detail, len, "chip id 0x24, soft reset %s (accel not measured: needs config upload)",
                 ok ? "ok" : "failed");
    }
    if (dev) i2c_master_bus_rm_device(dev);
    return ok;
}

// ---- MMC5603NJ -----------------------------------------------------------

bool mmc5603_test(i2c_master_bus_handle_t bus, char *detail, size_t len)
{
    i2c_master_dev_handle_t dev = open_dev(bus, ADDR_MMC5603);
    uint8_t id = 0, status = 0, d[9];
    bool ok = false;

    if (!dev || reg_read(dev, 0x39, &id, 1) != ESP_OK) { // Product ID
        snprintf(detail, len, "no response");
    } else if (id != 0x10) {
        snprintf(detail, len, "product id 0x%02X, expected 0x10", id);
    } else {
        // Control 0 (0x1B): Auto_SR_en (bit 5) | Take_meas_M (bit 0). Takes 6.6 ms at BW = 00.
        esp_err_t err = reg_write(dev, 0x1B, 0x21);
        delay_ms(20);
        if (err == ESP_OK) err = reg_read(dev, 0x18, &status, 1); // Status1: Meas_m_done = bit 6
        if (err == ESP_OK && (status & 0x40)) err = reg_read(dev, 0x00, d, 9);
        if (err != ESP_OK || !(status & 0x40)) {
            snprintf(detail, len, "product id 0x10 ok, measurement failed (status 0x%02X)", status);
        } else {
            // 20-bit unsigned per axis, zero field = 524288, 16384 counts per gauss.
            float g[3];
            for (int i = 0; i < 3; i++) {
                uint32_t raw = (uint32_t)d[i * 2] << 12 | (uint32_t)d[i * 2 + 1] << 4 | d[6 + i] >> 4;
                g[i] = ((int32_t)raw - 524288) / 16384.0f;
            }
            float mag = sqrtf(g[0] * g[0] + g[1] * g[1] + g[2] * g[2]);
            // Earth's field is 0.25-0.65 G; allow for nearby metal and magnets.
            ok = mag > 0.1f && mag < 2.0f;
            snprintf(detail, len, "product id 0x10, X %.3f Y %.3f Z %.3f G, |B| %.3f G%s",
                     g[0], g[1], g[2], mag, ok ? "" : " (expected 0.1-2.0 G)");
        }
    }
    if (dev) i2c_master_bus_rm_device(dev);
    return ok;
}
