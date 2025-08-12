#include <zephyr/kernel.h>
#include <zephyr/logging/log.h>

#include "sensor.h"
#include "ble.h"

LOG_MODULE_REGISTER(ble_module);

int main() {

  if (BLE_init())
  {
    printk("Error while initialising BLE module, exiting ...");
    return 1;
  }

  while (true)
  {
    k_msleep(500);

    sensor_sample();
  }

  return 0;
}