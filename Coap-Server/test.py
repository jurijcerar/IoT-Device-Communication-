import asyncio
from aiocoap import *

async def send_data():
    # Specify the server URI
    uri = 'coap://127.0.0.1:5683/sensor-data'

    # Create a CoAP message
    message = Message(code=PUT, payload=b"Hello, CoAP Server!")
    message.set_request_uri(uri)

    # Send the message
    context = await Context.create_client_context()
    response = await context.request(message).response

    print(f"Response Code: {response.code}")
    print(f"Response Payload: {response.payload.decode()}")

if __name__ == "__main__":
    asyncio.run(send_data())
