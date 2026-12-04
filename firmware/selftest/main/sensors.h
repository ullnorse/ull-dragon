#pragma once
#include <stdbool.h>
#include <stddef.h>
#include "driver/i2c_master.h"

// Each test fills `detail` with a one-line result and returns true on PASS.
bool sht40_test(i2c_master_bus_handle_t bus, char *detail, size_t len);
bool bmp580_test(i2c_master_bus_handle_t bus, char *detail, size_t len);
bool bmi270_test(i2c_master_bus_handle_t bus, char *detail, size_t len);
bool mmc5603_test(i2c_master_bus_handle_t bus, char *detail, size_t len);
