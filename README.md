# IOT Sensor Bridge Demo

A multi-protocol IoT gateway that collects sensor data over **BLE** and **CoAP**, bridges everything through **MQTT**, and feeds it into a time-series stack (Telegraf → InfluxDB).

```
┌─────────────────┐     BLE GATT      ┌──────────────────┐
│  nRF52 / Zephyr │ ────────────────► │                  │
│  BLE Peripheral │  temp, humidity,  │  Raspberry Pi    │
│  (HTS221 sensor)│  battery          │  BLE Central     │
└─────────────────┘                   │  (ble.py)        │
                                      │                  │
┌─────────────────┐     CoAP PUT      │                  │      MQTT
│  ESP32          │ ────────────────► │  CoAP Server     │ ──────────────► Telegraf → InfluxDB
│  CoAP Client    │  JSON payload     │  (coap-server.py)│
│  (Arduino/PIO)  │                   │                  │
└─────────────────┘                   └──────────────────┘
```

## Components

| Directory | Description |
|---|---|
| `ble-peripheral/` | Zephyr RTOS firmware for nRF52 — reads HTS221 over I²C, exposes BLE GATT (Battery + Environmental Sensing services) |
| `ble-central/` | Python script (Raspberry Pi) — scans for BLE peripherals, reads characteristics, publishes to MQTT |
| `coap-client/` | Arduino/PlatformIO sketch for ESP32 — connects to WiFi, POSTs sensor JSON to CoAP server |
| `coap-server/` | Python CoAP server — receives PUT requests, forwards payloads to MQTT |
| `service-scripts/` | systemd unit files for deploying bridge services on the gateway host |

## MQTT Topics

| Source | Topic pattern | Payload |
|---|---|---|
| BLE | `sensors/BLE/<mac>/temperature` | float (°C × 100) |
| BLE | `sensors/BLE/<mac>/humidity` | float (% × 100) |
| BLE | `sensors/BLE/<mac>/battery` | int (%) |
| CoAP | `sensors/CoAP/esp32/<measurement>` | raw value |

## Setup

### BLE Peripheral (nRF52 / Zephyr)

Requires the [Zephyr SDK](https://docs.zephyrproject.org/latest/develop/getting_started/index.html) and `west`.

```bash
cd ble-peripheral
west build -b <your-board>
west flash
```

The device name is set in `prj.conf` via `CONFIG_BT_DEVICE_NAME`. Match it to `BLE_DEVICE_NAME` in the central.

### BLE Central (Raspberry Pi)

```bash
cd ble-central
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Configuration via environment variables (or export in shell)
export MQTT_BROKER_ADDR=127.0.0.1
export MQTT_BROKER_PORT=1883
export BLE_DEVICE_NAME=IoT_Sensor_Device   # must match prj.conf
export DEBUG=false

python3 ble.py
```

### CoAP Server (Raspberry Pi / gateway)

```bash
cd coap-server
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

export MQTT_BROKER=127.0.0.1
export COAP_BIND_IP=0.0.0.0    # or a specific interface IP
export COAP_PORT=5683

python3 coap-server.py
```

A test client is included:

```bash
python3 test.py   # sends a test PUT to localhost:5683/sensor-data
```

### CoAP Client (ESP32 / PlatformIO)

```bash
cd coap-client

# Create your local config (never commit this file)
cp src/config.h.example src/config.h
# Edit src/config.h with your WiFi credentials and CoAP server IP

pio run --target upload
```

### Deploying as systemd Services

Copy the unit files to `/etc/systemd/system/`, adjust the `WorkingDirectory` and `User` fields, then:

```bash
sudo systemctl daemon-reload
sudo systemctl enable --now coap-publisher.service mqtt-publisher.service
```

Environment overrides (broker address, ports, etc.) go in `/etc/default/iot-coap-server` and `/etc/default/iot-ble-central` as `KEY=value` lines.

## Configuration Reference

### BLE Central (`ble.py`)

| Variable | Default | Description |
|---|---|---|
| `MQTT_BROKER_ADDR` | `127.0.0.1` | MQTT broker hostname or IP |
| `MQTT_BROKER_PORT` | `1883` | MQTT broker port |
| `MQTT_TOPIC_BASE` | `sensors/BLE/` | Topic prefix |
| `BLE_DEVICE_NAME` | `IoT_Sensor_Device` | BLE advertised name to scan for |
| `DEBUG` | `false` | Print verbose BLE discovery output |

### CoAP Server (`coap-server.py`)

| Variable | Default | Description |
|---|---|---|
| `MQTT_BROKER` | `127.0.0.1` | MQTT broker hostname or IP |
| `MQTT_PORT` | `1883` | MQTT broker port |
| `COAP_BIND_IP` | `0.0.0.0` | Interface to bind CoAP server on |
| `COAP_PORT` | `5683` | CoAP UDP port |

### CoAP Client (`src/config.h`)

| Macro | Description |
|---|---|
| `WIFI_SSID` | WiFi network name |
| `WIFI_PASSWORD` | WiFi password |
| `COAP_SERVER_IP` | CoAP server IP address |
| `COAP_SERVER_PORT` | CoAP server port (default 5683) |

## Dependencies

- **BLE Peripheral**: Zephyr RTOS, HTS221 driver
- **BLE Central**: `bleak`, `asyncio-mqtt`
- **CoAP Server**: `aiocoap`, `paho-mqtt`
- **CoAP Client**: Arduino framework, [`CoAP simple library`](https://github.com/hirotakaster/CoAP-simple-library) via PlatformIO
- **Data pipeline**: Mosquitto MQTT broker, Telegraf, InfluxDB (not included — configure separately)
