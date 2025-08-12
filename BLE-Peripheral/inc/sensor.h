#include <zephyr/drivers/sensor.h>
#include <zephyr/device.h>
#include <zephyr/devicetree.h>

typedef enum t_Sensor {
    eTemperature = 0,
    eHumidity
} t_Sensor;

int sensor_sample(void);
int sensor_get(t_Sensor sensor, uint16_t* measurement);