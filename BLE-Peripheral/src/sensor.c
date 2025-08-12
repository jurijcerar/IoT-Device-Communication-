#include "sensor.h"

#define MY_TEMPERATURE DT_PATH(soc, i2c_40003000, hts221_5f)
#define MY_TEMPERATURE_LABEL DT_NODELABEL(hts221)

const struct device* sensor_device = DEVICE_DT_GET(MY_TEMPERATURE);
struct sensor_value value;

int sensor_sample(void)
{    
    int err;
    err = sensor_sample_fetch_chan(sensor_device, SENSOR_CHAN_AMBIENT_TEMP);
    if(err) {
        printk("Cannot read temperature channel (err: %d)", err);
    }
    
    err = sensor_sample_fetch_chan(sensor_device, SENSOR_CHAN_HUMIDITY);
	  if (err) {
		    printf("Cannot read humidity channel (err: %d)", err);
	  }
    return 0;
}

int sensor_get(t_Sensor sensor, uint16_t* measurement)
{
  int err = 0;

  switch (sensor)
  {
    case eTemperature:
      err = sensor_channel_get(sensor_device, SENSOR_CHAN_AMBIENT_TEMP, &value);
      break;
    case eHumidity:
      err = sensor_channel_get(sensor_device, SENSOR_CHAN_HUMIDITY, &value);
      break;
    default:
      printk("Invalid sensor parameter");
      break;
  }
  if (err) {
    printk("Error obtaining sensor value (err: %d)", err);
    return err;
  } else {
      *measurement = value.val1 * 100 + value.val2 / 10000;
  }
  return 0;
}