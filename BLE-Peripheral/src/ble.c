#include "ble.h"
#include "sensor.h"

static void bt_ready(int err);
static int init_ble(void);

ssize_t read_temperature(struct bt_conn* conn, const struct bt_gatt_attr* attr, void* buff, uint16_t len, uint16_t offset);
ssize_t read_humidity(struct bt_conn* conn, const struct bt_gatt_attr* attr, void* buff, uint16_t len, uint16_t offset);

volatile bool ble_ready = false;

static const struct bt_data ad[] = {
  BT_DATA_BYTES(BT_DATA_FLAGS, (BT_LE_AD_GENERAL | BT_LE_AD_NO_BREDR)), // Use general advertising and BLE
  BT_DATA_BYTES(BT_DATA_UUID16_ALL, BT_UUID_16_ENCODE(BT_UUID_BAS_VAL), BT_UUID_16_ENCODE(BT_UUID_ESS_VAL)) // Add UUIDs here
};

BT_GATT_SERVICE_DEFINE(ess_srv,
  BT_GATT_PRIMARY_SERVICE(BT_UUID_ESS),
  BT_GATT_CHARACTERISTIC(BT_UUID_TEMPERATURE, BT_GATT_CHRC_READ, BT_GATT_PERM_READ, read_temperature, NULL, NULL),
  BT_GATT_CHARACTERISTIC(BT_UUID_HUMIDITY, BT_GATT_CHRC_READ, BT_GATT_PERM_READ, read_humidity, NULL, NULL)
);

static void bt_ready(int err)
{
  if (err)
  {
    printk("bt enable return %d", err);
  }
  printk("bt_ready");
  ble_ready = true;
}

static int init_ble(void)
{
  printk("Init BLE");
  int err;
  err = bt_enable(bt_ready);
  if (err) {
    printk("init_ble failed (err %d)", err);
    return err;
  }
  return 0;
}

ssize_t read_temperature(struct bt_conn* conn, const struct bt_gatt_attr* attr, void* buf, uint16_t len, uint16_t offset)
{
    uint16_t value = 0;

    sensor_get(eTemperature, &value);

    return bt_gatt_attr_read(conn, attr, buf, len, offset, &value, sizeof(value));
}

ssize_t read_humidity(struct bt_conn* conn, const struct bt_gatt_attr* attr, void* buf, uint16_t len, uint16_t offset)
{
    uint16_t value = 0;

    sensor_get(eHumidity, &value);

    return bt_gatt_attr_read(conn, attr, buf, len, offset, &value, sizeof(value));
}

int BLE_init(void)
{
    int err;

    init_ble();

    while (!ble_ready) {
        printk("Waiting for BLE to be ready");
        k_msleep(100);
    }

    printk("BLE stack ready");

    // AS long as no connection, we advertise something
    err = bt_le_adv_start(BT_LE_ADV_CONN_NAME, ad, ARRAY_SIZE(ad), NULL, 0);
    if (err)
    {
        printk("Advertising error");
        return err;
    }

    return 0;
}