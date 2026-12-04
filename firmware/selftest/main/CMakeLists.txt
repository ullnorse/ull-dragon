idf_component_register(
    SRCS "main.c" "sensors.c" "leds.c"
    INCLUDE_DIRS "."
    PRIV_REQUIRES esp_driver_i2c esp_driver_rmt esp_driver_gpio esp_wifi esp_netif
                  esp_event nvs_flash spi_flash esp_hw_support)
