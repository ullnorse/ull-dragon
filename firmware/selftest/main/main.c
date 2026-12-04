// ull-dragon board self-test. Prints one line per step and a PASS/FAIL summary
// on the USB Serial/JTAG console, then shows the result on the eyes.
#include <inttypes.h>
#include <stdarg.h>
#include <stdio.h>
#include <string.h>
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "driver/gpio.h"
#include "driver/i2c_master.h"
#include "esp_chip_info.h"
#include "esp_event.h"
#include "esp_flash.h"
#include "esp_idf_version.h"
#include "esp_mac.h"
#include "esp_netif.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "nvs_flash.h"
#include "board.h"
#include "leds.h"
#include "sensors.h"

#define LED_LEVEL 16 // out of 255: low brightness

typedef enum { PASS, FAIL, SKIP, VISUAL } status_t;
static const char *const STATUS_NAME[] = {"PASS", "FAIL", "SKIP", "VISUAL"};

typedef struct {
    const char *name;
    status_t status;
    char detail[120];
} result_t;

static result_t s_results[12];
static int s_count;

// Record a step result and print its line.
static void report(const char *name, status_t status, const char *fmt, ...)
{
    result_t *r = &s_results[s_count++];
    r->name = name;
    r->status = status;
    va_list args;
    va_start(args, fmt);
    vsnprintf(r->detail, sizeof(r->detail), fmt, args);
    va_end(args);
    printf("[%-6s] %-10s %s\n", STATUS_NAME[status], name, r->detail);
}

// ---- 1. Chip info --------------------------------------------------------

static const char *reset_reason_name(esp_reset_reason_t reason)
{
    switch (reason) {
    case ESP_RST_POWERON:  return "power-on";
    case ESP_RST_EXT:      return "external pin";
    case ESP_RST_SW:       return "software";
    case ESP_RST_PANIC:    return "panic";
    case ESP_RST_INT_WDT:  return "interrupt watchdog";
    case ESP_RST_TASK_WDT: return "task watchdog";
    case ESP_RST_WDT:      return "other watchdog";
    case ESP_RST_BROWNOUT: return "brownout";
    case ESP_RST_USB:      return "USB";
    case ESP_RST_JTAG:     return "JTAG";
    default:               return "other";
    }
}

static void test_chip(void)
{
    esp_chip_info_t chip;
    esp_chip_info(&chip);
    uint32_t flash_bytes = 0;
    esp_err_t flash_err = esp_flash_get_size(NULL, &flash_bytes);
    uint8_t mac[6] = {0};
    esp_err_t mac_err = esp_efuse_mac_get_default(mac);
    esp_reset_reason_t reason = esp_reset_reason();

    printf("  chip model    : %s\n", chip.model == CHIP_ESP32C6 ? "ESP32-C6" : "unknown");
    printf("  chip revision : v%d.%d\n", chip.revision / 100, chip.revision % 100);
    printf("  flash size    : %" PRIu32 " MB\n", flash_bytes / (1024 * 1024));
    printf("  MAC           : %02X:%02X:%02X:%02X:%02X:%02X\n",
           mac[0], mac[1], mac[2], mac[3], mac[4], mac[5]);
    printf("  IDF version   : %s\n", esp_get_idf_version());
    printf("  reset reason  : %s (%d)\n", reset_reason_name(reason), (int)reason);

    bool ok = chip.model == CHIP_ESP32C6 && flash_err == ESP_OK && mac_err == ESP_OK &&
              flash_bytes == 4 * 1024 * 1024;
    report("Chip", ok ? PASS : FAIL, "ESP32-C6 v%d.%d, %" PRIu32 " MB flash%s",
           chip.revision / 100, chip.revision % 100, flash_bytes / (1024 * 1024),
           ok ? "" : " (expected ESP32-C6 with 4 MB)");
}

// ---- 2. I2C scan ---------------------------------------------------------

static void test_i2c_scan(i2c_master_bus_handle_t bus)
{
    static const struct { uint8_t addr; const char *name; } expected[] = {
        {ADDR_MMC5603, "MMC5603NJ"}, {ADDR_SHT40, "SHT40"},
        {ADDR_BMP580, "BMP580"},     {ADDR_BMI270, "BMI270"},
    };
    bool found[4] = {false};
    int total = 0, unexpected = 0, missing = 0;

    for (uint8_t addr = 0x08; addr <= 0x77; addr++) {
        if (i2c_master_probe(bus, addr, 50) != ESP_OK) continue;
        total++;
        const char *name = NULL;
        for (int i = 0; i < 4; i++) {
            if (expected[i].addr == addr) {
                found[i] = true;
                name = expected[i].name;
            }
        }
        if (!name) unexpected++;
        printf("  0x%02X  %s\n", addr, name ? name : "UNEXPECTED (not an on-board sensor)");
    }
    for (int i = 0; i < 4; i++) {
        if (!found[i]) {
            missing++;
            printf("  0x%02X  %s MISSING\n", expected[i].addr, expected[i].name);
        }
    }
    // An unexpected address is flagged but does not fail: it may be a Qwiic device.
    report("I2C scan", missing ? FAIL : PASS, "%d found, %d of 4 expected missing, %d unexpected",
           total, missing, unexpected);
}

// ---- 4. LEDs -------------------------------------------------------------

static void test_leds(void)
{
    static const struct { const char *name; uint8_t r, g, b; } steps[] = {
        {"red", LED_LEVEL, 0, 0},   {"green", 0, LED_LEVEL, 0}, {"blue", 0, 0, LED_LEVEL},
        {"white", LED_LEVEL, LED_LEVEL, LED_LEVEL},             {"off", 0, 0, 0},
    };
    esp_err_t err = leds_init();
    printf("  Watch the eyes: both should show red, green, blue, white, then off (dim).\n");
    for (int i = 0; i < 5 && err == ESP_OK; i++) {
        printf("  both eyes %s\n", steps[i].name);
        err = leds_set(steps[i].r, steps[i].g, steps[i].b);
        vTaskDelay(pdMS_TO_TICKS(400));
    }
    if (err == ESP_OK) {
        report("LEDs", VISUAL, "sequence sent; check by eye: red, green, blue, white, off on both");
    } else {
        report("LEDs", FAIL, "LED driver error: %s", esp_err_to_name(err));
    }
}

// ---- 5. BOOT button ------------------------------------------------------

static void test_button(void)
{
    gpio_config_t cfg = {
        .pin_bit_mask = 1ULL << PIN_BOOT_BUTTON,
        .mode = GPIO_MODE_INPUT, // external 10k pull-up on the board
    };
    gpio_config(&cfg);

    printf("  Press the BOOT button within 10 s...\n");
    bool seen_high = false, pressed = false;
    for (int i = 0; i < 1000 && !pressed; i++) { // 1000 x 10 ms
        if (gpio_get_level(PIN_BOOT_BUTTON)) {
            seen_high = true;
        } else if (seen_high) {
            pressed = true;
        }
        vTaskDelay(pdMS_TO_TICKS(10));
    }
    if (pressed) {
        report("Button", PASS, "BOOT press seen on IO%d", PIN_BOOT_BUTTON);
    } else if (!seen_high) {
        report("Button", FAIL, "IO%d low for the whole 10 s (stuck or held, pull-up missing?)",
               PIN_BOOT_BUTTON);
    } else {
        report("Button", SKIP, "no press within 10 s");
    }
}

// ---- 6. Wi-Fi scan -------------------------------------------------------

static void test_wifi(void)
{
    static wifi_ap_record_t aps[32];
    uint16_t count = 0, fetched = 32;

    esp_err_t err = nvs_flash_init();
    if (err == ESP_ERR_NVS_NO_FREE_PAGES || err == ESP_ERR_NVS_NEW_VERSION_FOUND) {
        nvs_flash_erase();
        err = nvs_flash_init();
    }
    if (err == ESP_OK) err = esp_netif_init();
    if (err == ESP_OK) err = esp_event_loop_create_default();
    if (err == ESP_OK) {
        esp_netif_create_default_wifi_sta();
        wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
        err = esp_wifi_init(&init);
    }
    if (err == ESP_OK) err = esp_wifi_set_mode(WIFI_MODE_STA);
    if (err == ESP_OK) err = esp_wifi_start();
    printf("  Scanning 2.4 GHz, takes a few seconds...\n");
    if (err == ESP_OK) err = esp_wifi_scan_start(NULL, true); // blocks until done
    if (err == ESP_OK) err = esp_wifi_scan_get_ap_num(&count);
    if (err == ESP_OK) err = esp_wifi_scan_get_ap_records(&fetched, aps);
    esp_wifi_stop();

    if (err != ESP_OK) {
        report("Wi-Fi", FAIL, "scan error: %s", esp_err_to_name(err));
    } else if (count == 0 || fetched == 0) {
        report("Wi-Fi", FAIL, "no access points found");
    } else {
        int8_t best = aps[0].rssi;
        for (int i = 1; i < fetched; i++) {
            if (aps[i].rssi > best) best = aps[i].rssi;
        }
        report("Wi-Fi", PASS, "%d access points, strongest %d dBm", count, best);
    }
}

// ---- 7. Summary and result on the eyes -----------------------------------

static bool print_summary(void)
{
    bool pass = true;
    printf("\n================ SUMMARY ================\n");
    for (int i = 0; i < s_count; i++) {
        printf("  %-10s %-6s  %s\n", s_results[i].name, STATUS_NAME[s_results[i].status],
               s_results[i].detail);
        if (s_results[i].status == FAIL) pass = false;
    }
    printf("=========================================\n");
    printf("OVERALL: %s\n", pass ? "PASS" : "FAIL");
    printf("Eyes: %s. Press RESET to run again.\n\n",
           pass ? "slow blue breathing" : "blinking red");
    return pass;
}

static void show_result_forever(bool pass)
{
    for (int step = 0;; step++) {
        if (pass) {
            int phase = step % 64; // 64 x 50 ms = 3.2 s per breath
            leds_set(0, 0, (uint8_t)(1 + (phase < 32 ? phase : 63 - phase)));
            vTaskDelay(pdMS_TO_TICKS(50));
        } else {
            leds_set(step % 2 ? 0 : LED_LEVEL, 0, 0);
            vTaskDelay(pdMS_TO_TICKS(300));
        }
    }
}

void app_main(void)
{
    // Give the PC time to open the USB serial port after reset.
    vTaskDelay(pdMS_TO_TICKS(2000));
    printf("\n===== ull-dragon self-test =====\n");

    printf("\n[1/6] Chip info\n");
    test_chip();

    i2c_master_bus_config_t bus_cfg = {
        .i2c_port = I2C_NUM_0,
        .sda_io_num = PIN_I2C_SDA,
        .scl_io_num = PIN_I2C_SCL,
        .clk_source = I2C_CLK_SRC_DEFAULT,
        .glitch_ignore_cnt = 7,
        // 4.7k pull-ups are on the board, internal ones stay off
    };
    i2c_master_bus_handle_t bus = NULL;
    esp_err_t err = i2c_new_master_bus(&bus_cfg, &bus);

    printf("\n[2/6] I2C scan (SDA IO%d, SCL IO%d)\n", PIN_I2C_SDA, PIN_I2C_SCL);
    if (err != ESP_OK) {
        report("I2C scan", FAIL, "bus init error: %s", esp_err_to_name(err));
    } else {
        test_i2c_scan(bus);
    }

    printf("\n[3/6] Sensors\n");
    static const struct {
        const char *name;
        bool (*test)(i2c_master_bus_handle_t, char *, size_t);
    } sensors[] = {
        {"SHT40", sht40_test}, {"BMP580", bmp580_test},
        {"BMI270", bmi270_test}, {"MMC5603NJ", mmc5603_test},
    };
    for (int i = 0; i < 4; i++) {
        char detail[120] = "I2C bus not available";
        bool ok = bus && sensors[i].test(bus, detail, sizeof(detail));
        report(sensors[i].name, ok ? PASS : FAIL, "%s", detail);
    }
    printf("  (BMI270 INT1 on IO%d and BMP580 INT on IO%d are not tested.)\n",
           PIN_BMI270_INT1, PIN_BMP580_INT);

    printf("\n[4/6] LEDs\n");
    test_leds();

    printf("\n[5/6] BOOT button\n");
    test_button();

    printf("\n[6/6] Wi-Fi scan\n");
    test_wifi();

    show_result_forever(print_summary());
}
