// Two WS2812B-2020 on one data line, driven by the RMT peripheral.
#include "leds.h"
#include "board.h"
#include "driver/rmt_tx.h"
#include "esp_rom_sys.h"

#define LED_COUNT 2

static rmt_channel_handle_t s_chan;
static rmt_encoder_handle_t s_encoder;

esp_err_t leds_init(void)
{
    rmt_tx_channel_config_t chan_cfg = {
        .gpio_num = PIN_LEDS,
        .clk_src = RMT_CLK_SRC_DEFAULT,
        .resolution_hz = 10 * 1000 * 1000, // 1 tick = 100 ns
        .mem_block_symbols = 64,
        .trans_queue_depth = 1,
    };
    esp_err_t err = rmt_new_tx_channel(&chan_cfg, &s_chan);
    if (err != ESP_OK) return err;

    // WS2812B-2020 V6 datasheet: T0H 220-380 ns, T1H 580-1000 ns, T0L/T1L 580-1000 ns.
    rmt_bytes_encoder_config_t enc_cfg = {
        .bit0 = {.level0 = 1, .duration0 = 3, .level1 = 0, .duration1 = 9},
        .bit1 = {.level0 = 1, .duration0 = 7, .level1 = 0, .duration1 = 6},
        .flags.msb_first = 1,
    };
    err = rmt_new_bytes_encoder(&enc_cfg, &s_encoder);
    if (err != ESP_OK) return err;
    return rmt_enable(s_chan);
}

esp_err_t leds_set(uint8_t r, uint8_t g, uint8_t b)
{
    if (!s_chan) return ESP_ERR_INVALID_STATE;
    uint8_t grb[LED_COUNT * 3];
    for (int i = 0; i < LED_COUNT; i++) {
        grb[i * 3 + 0] = g; // wire order is G, R, B
        grb[i * 3 + 1] = r;
        grb[i * 3 + 2] = b;
    }
    rmt_transmit_config_t tx_cfg = {0};
    esp_err_t err = rmt_transmit(s_chan, s_encoder, grb, sizeof(grb), &tx_cfg);
    if (err != ESP_OK) return err;
    err = rmt_tx_wait_all_done(s_chan, 100);
    esp_rom_delay_us(300); // latch: line low for >= 280 us
    return err;
}
