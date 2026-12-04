#pragma once
#include <stdint.h>
#include "esp_err.h"

esp_err_t leds_init(void);
// Same colour on both eyes.
esp_err_t leds_set(uint8_t r, uint8_t g, uint8_t b);
