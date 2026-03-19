import asyncio
import json
import os

from aiocoap import *
from aiocoap.resource import Resource, Site
import paho.mqtt.client as mqtt

MQTT_BROKER = os.getenv("MQTT_BROKER", "127.0.0.1")
MQTT_PORT = int(os.getenv("MQTT_PORT", "1883"))
COAP_BIND_IP = os.getenv("COAP_BIND_IP", "0.0.0.0")
COAP_PORT = int(os.getenv("COAP_PORT", "5683"))

mqtt_client = mqtt.Client()
mqtt_client.connect(MQTT_BROKER, MQTT_PORT)
mqtt_client.loop_start()


class SensorDataResource(Resource):
    async def render_put(self, request):
        data = request.payload.decode("utf-8")
        print(f"Received CoAP data: {data}")

        try:
            payload = json.loads(data)
            measurement = payload.get("measurement", "unknown")
            value = payload.get("value", "unknown")
            topic = f"sensors/CoAP/esp32/{measurement}"
            mqtt_client.publish(topic, value)
            print(f"Forwarded to MQTT topic '{topic}': {value}")
        except json.JSONDecodeError:
            print("Error: Invalid JSON payload")
            return Message(code=BAD_REQUEST, payload=b"Invalid JSON format")
        except Exception as e:
            print(f"Error forwarding to MQTT: {e}")
            return Message(code=INTERNAL_SERVER_ERROR, payload=b"Error forwarding data")

        return Message(code=CHANGED, payload=b"Data received and forwarded.")


async def main():
    root = Site()
    root.add_resource(("sensor-data",), SensorDataResource())

    try:
        context = await Context.create_server_context(root, bind=(COAP_BIND_IP, COAP_PORT))
        print(f"CoAP server listening on {COAP_BIND_IP}:{COAP_PORT}")
    except Exception as e:
        print(f"Failed to start CoAP server: {e}")
        return

    await asyncio.get_running_loop().create_future()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except KeyboardInterrupt:
        print("CoAP server stopped.")
