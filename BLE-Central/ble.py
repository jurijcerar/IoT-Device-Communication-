import asyncio
from bleak import BleakScanner, BleakClient
import bleak
import asyncio
import asyncio_mqtt as aiomqtt

MQTT_BROKER_ADDR = "127.0.0.1"
MQTT_BROKER_PORT = 1883
MQTT_TOPIC_BASE = "sensors/BLE/"
MQTT_QOS = 0
MQTT_RETAIN = True

DEBUG = True

BLE_DEVICE_NAME = "TU_IoT_Device"
BLE_SERVICES = [
    "0000180f-0000-1000-8000-00805f9b34fb", # Battery Service
    "0000181a-0000-1000-8000-00805f9b34fb"  # Environmental Sensing
]
BLE_CHARACTERISTICS = {
    "0000180f-0000-1000-8000-00805f9b34fb": [
        "00002a19-0000-1000-8000-00805f9b34fb"  # Battery Service char
    ],
    "0000181a-0000-1000-8000-00805f9b34fb": [
        "00002a6e-0000-1000-8000-00805f9b34fb", # Temperature char
        "00002a6f-0000-1000-8000-00805f9b34fb"  # Humidity char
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
        print_found_device(device, advertisement_data)
        device_dict[device.address] = {
            "device": device,
            "valid": False,
            "battery": 0,
            "temperature": 0,
            "humidity": 0
        }
        connection_monitor[device.address] = False

def print_found_device(device, advertisement_data):
    if DEBUG:
        print(f'------------------------------------')
        print(f'Registered new device:')
        print(f'\tAddress: {device.address}')
        print(f'\tName: {device.name}')
        print(f'\tRSSI: {advertisement_data.rssi}')

def print_service(service):
    if DEBUG:
        print(f'------------------------------------')
        print(f'Service')
        print(f'\tDescription: {service.description}')
        print(f'\tService: {service}')

async def task_handler_mqtt():
    while True:
        try:
            async with aiomqtt.Client(MQTT_BROKER_ADDR) as client:
                for device_addr in device_dict.keys():
                    if device_dict[device_addr]["valid"]:
                        await client.publish(MQTT_TOPIC_BASE + device_addr + "/battery", qos=MQTT_QOS, retain=MQTT_RETAIN, payload=float(device_dict[device_addr]["battery"]))
                        await client.publish(MQTT_TOPIC_BASE + device_addr + "/temperature", qos=MQTT_QOS, retain=MQTT_RETAIN, payload=float(device_dict[device_addr]["temperature"]/100))
                        await client.publish(MQTT_TOPIC_BASE + device_addr + "/humidity", qos=MQTT_QOS, retain=MQTT_RETAIN, payload=float(device_dict[device_addr]["humidity"]/100))
                        device_dict[device_addr]["valid"] = False
        except aiomqtt.MqttError as error:
            print(f'Error "{error}". Reconnecting in 5 seconds.')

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
                        print(f"Active connection with device {key} ...")
                        connection_monitor[key] = True
                    for service in client.services:
                        if str(service.uuid) in BLE_SERVICES:
                            #print_service(service)
                            for char in service.characteristics:
                                if "read" in char.properties and char.uuid in BLE_CHARACTERISTICS[service.uuid]:
                                    try:
                                        value = await client.read_gatt_char(char.uuid)
                                        value_int = int.from_bytes(value, byteorder='little')
                                        device_dict[key][CHARACTERISTIC_TO_NAME[char.uuid]] = value_int
                                    except Exception as e:
                                        value = str(e).encode()
                            device_dict[key]["valid"] = True
        except (bleak.exc.BleakError, TimeoutError) as error:
            print(f'Connection error occurred')
        except Exception as e:
            print(type(e))
            return

        # Remove unreachable BLE devices
        for key in connection_monitor.keys():
            if not connection_monitor[key] and key in device_dict.keys():
                print(f"Removing device {key} from list of active communications.")
                del device_dict[key]
                break
            else:
                connection_monitor[key] = False

async def main():
    loop = asyncio.get_event_loop()
    mqtt_task = loop.create_task(task_handler_mqtt())
    ble_task = loop.create_task(task_handler_ble())

    await mqtt_task
    await ble_task

try:
    asyncio.run(main())
except:
    exit()
