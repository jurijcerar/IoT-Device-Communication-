import asyncio
import os

from bleak import BleakScanner, BleakClient
import bleak
import asyncio_mqtt as aiomqtt

MQTT_BROKER_ADDR = os.getenv("MQTT_BROKER_ADDR", "127.0.0.1")
MQTT_BROKER_PORT = int(os.getenv("MQTT_BROKER_PORT", "1883"))
MQTT_TOPIC_BASE = os.getenv("MQTT_TOPIC_BASE", "sensors/BLE/")
MQTT_QOS = 0
MQTT_RETAIN = True

DEBUG = os.getenv("DEBUG", "false").lower() == "true"

BLE_DEVICE_NAME = os.getenv("BLE_DEVICE_NAME", "IoT_Sensor_Device")
BLE_SERVICES = [
    "0000180f-0000-1000-8000-00805f9b34fb",  # Battery Service
    "0000181a-0000-1000-8000-00805f9b34fb"   # Environmental Sensing
]
BLE_CHARACTERISTICS = {
    "0000180f-0000-1000-8000-00805f9b34fb": [
        "00002a19-0000-1000-8000-00805f9b34fb"   # Battery level
    ],
    "0000181a-0000-1000-8000-00805f9b34fb": [
        "00002a6e-0000-1000-8000-00805f9b34fb",  # Temperature
        "00002a6f-0000-1000-8000-00805f9b34fb"   # Humidity
    ]
}
CHARACTERISTIC_TO_NAME = {
    "00002a19-0000-1000-8000-00805f9b34fb": "battery",
    "00002a6e-0000-1000-8000-00805f9b34fb": "temperature",
    "00002a6f-0000-1000-8000-00805f9b34fb": "humidity"
}

device_dict = {}
connection_monitor = {}


def on_device_discovery_callback(device, advertisement_data):
    if device.name == BLE_DEVICE_NAME and device.address not in device_dict:
        if DEBUG:
            print(f'------------------------------------')
            print(f'Registered new device:')
            print(f'\tAddress: {device.address}')
            print(f'\tName: {device.name}')
            print(f'\tRSSI: {advertisement_data.rssi}')
        device_dict[device.address] = {
            "device": device,
            "valid": False,
            "battery": 0,
            "temperature": 0,
            "humidity": 0
        }
        connection_monitor[device.address] = False


async def task_handler_mqtt():
    while True:
        try:
            async with aiomqtt.Client(MQTT_BROKER_ADDR) as client:
                for device_addr in device_dict.keys():
                    if device_dict[device_addr]["valid"]:
                        await client.publish(MQTT_TOPIC_BASE + device_addr + "/battery",   qos=MQTT_QOS, retain=MQTT_RETAIN, payload=float(device_dict[device_addr]["battery"]))
                        await client.publish(MQTT_TOPIC_BASE + device_addr + "/temperature", qos=MQTT_QOS, retain=MQTT_RETAIN, payload=float(device_dict[device_addr]["temperature"] / 100))
                        await client.publish(MQTT_TOPIC_BASE + device_addr + "/humidity",   qos=MQTT_QOS, retain=MQTT_RETAIN, payload=float(device_dict[device_addr]["humidity"] / 100))
                        device_dict[device_addr]["valid"] = False
        except aiomqtt.MqttError as error:
            print(f'MQTT error "{error}". Reconnecting in 5 seconds.')

        await asyncio.sleep(5)


async def task_handler_ble():
    scanner = BleakScanner(on_device_discovery_callback)

    while True:
        try:
            await scanner.start()
            await asyncio.sleep(1.0)
            await scanner.stop()

            for key in device_dict.keys():
                device = device_dict[key]["device"]
                async with BleakClient(device) as client:
                    if client.is_connected:
                        if DEBUG:
                            print(f"Active connection with device {key} ...")
                        connection_monitor[key] = True
                    for service in client.services:
                        if str(service.uuid) in BLE_SERVICES:
                            for char in service.characteristics:
                                if "read" in char.properties and char.uuid in BLE_CHARACTERISTICS[service.uuid]:
                                    try:
                                        value = await client.read_gatt_char(char.uuid)
                                        value_int = int.from_bytes(value, byteorder='little')
                                        device_dict[key][CHARACTERISTIC_TO_NAME[char.uuid]] = value_int
                                    except Exception as e:
                                        print(f"Error reading characteristic {char.uuid}: {e}")
                            device_dict[key]["valid"] = True
        except (bleak.exc.BleakError, TimeoutError) as error:
            print(f'BLE connection error: {error}')
        except Exception as e:
            print(f'Unexpected error: {type(e).__name__}: {e}')
            return

        # Remove unreachable BLE devices
        for key in list(connection_monitor.keys()):
            if not connection_monitor[key] and key in device_dict:
                print(f"Removing unreachable device {key}.")
                del device_dict[key]
                break
            else:
                connection_monitor[key] = False


async def main():
    loop = asyncio.get_event_loop()
    mqtt_task = loop.create_task(task_handler_mqtt())
    ble_task = loop.create_task(task_handler_ble())

    await asyncio.gather(mqtt_task, ble_task)


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("Shutting down BLE central.")
