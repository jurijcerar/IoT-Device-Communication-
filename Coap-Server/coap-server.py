import asyncio
from aiocoap import *
from aiocoap.resource import Resource, Site
import paho.mqtt.client as mqtt
import json



# MQTT broker configuration
MQTT_BROKER = "MQTT_IP"  # Localhost
MQTT_PORT = 1883           # Default MQTT port
COAP_IP = "COAP_IP"

# Initialize MQTT client
mqtt_client = mqtt.Client()

# Connect to the MQTT broker
mqtt_client.connect(MQTT_BROKER, MQTT_PORT)
mqtt_client.loop_start()  # Start the MQTT loop in a separate thread

class CoAPServer(Resource):
    async def render_put(self, request):
        data = request.payload.decode('utf-8')
        print(f"Received data: {data}")

        try:
            payload = json.loads(data)
            measurement = payload.get("measurement", "unknown")
            
            topic = f"sensors/esp32/esp32/{measurement}"
            mqtt_client.publish(topic, json.dumps(payload))
            print(f"Data forwarded to MQTT topic '{topic}'")
        except json.JSONDecodeError:
            print("Error: Invalid JSON format")
            return Message(code=BAD_REQUEST, payload="Invalid JSON format".encode('utf-8'))
        except Exception as e:
            print(f"Error forwarding data to MQTT: {e}")
            return Message(code=INTERNAL_SERVER_ERROR, payload="Error forwarding data".encode('utf-8'))

        return Message(code=CHANGED, payload="Data received and forwarded.".encode('utf-8'))

async def main():
    root = Site()
    root.add_resource(('sensor-data',), CoAPServer())

    try:
        context = await Context.create_server_context(root, bind=(COAP_IP, 5683))
        print("CoAP server is running on " +  COAP_IP+ ":5683")
    except Exception as e:
        print(f"Error creating server context: {e}")
        return

    await asyncio.get_running_loop().create_future()

if __name__ == "__main__":
    asyncio.run(main())
