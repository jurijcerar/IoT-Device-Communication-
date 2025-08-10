#include <WiFi.h>
#include <coap-simple.h>

// WiFi credentials
const char* ssid = "SSID_FOR_WIFI";
const char* password = "WIFI_PASSWORD";

// CoAP server details
IPAddress coapServer(192, 168, 00, 00); // Replace with your CoAP server's IP
const int coapPort = 5683;              // Standard CoAP port

// CoAP class
WiFiUDP udp;
Coap coap(udp);

// CoAP client response callback
void callback_response(CoapPacket &packet, IPAddress ip, int port) {
  Serial.println("[CoAP Response received]");

  char response[packet.payloadlen + 1];
  memcpy(response, packet.payload, packet.payloadlen);
  response[packet.payloadlen] = '\0';

  Serial.print("Response: ");
  Serial.println(response);
}

void setup() {
  Serial.begin(9600);

  // Connect to WiFi
  Serial.print("Connecting to WiFi");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(1000);
    Serial.print(".");
  }
  Serial.println("\nConnected to WiFi!");
  Serial.print("IP Address: ");
  Serial.println(WiFi.localIP());

  // Set up CoAP client response callback
  Serial.println("Setting up Response Callback");
  coap.response(callback_response);

  // Start CoAP client
  coap.start();
}

void loop() {
  // Generate random data
  int randomData = random(20, 31); // Generate a random number between 20 and 30
  String payload = "{\"measurement\":\"temperature\",\"value\":" + String(randomData) + "}";

  // Send PUT request with JSON data
  Serial.println("Sending CoAP Request with Random Data...");
  Serial.print("Payload: ");
  Serial.println(payload);
  coap.put(coapServer, coapPort, "sensor-data", payload.c_str());

  // Handle incoming CoAP responses
  coap.loop();

  // Wait for the next request
  delay(5000);
}
