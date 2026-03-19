#include <WiFi.h>
#include <coap-simple.h>

// ── Configuration ────────────────────────────────────────────────────────────
// Copy config.h.example to config.h and fill in your values.
// Never commit config.h to version control.
#include "config.h"

// CoAP resource path on the server
static const char* COAP_RESOURCE = "sensor-data";

// ── Globals ──────────────────────────────────────────────────────────────────
WiFiUDP udp;
Coap coap(udp);

// ── CoAP response handler ────────────────────────────────────────────────────
void callback_response(CoapPacket& packet, IPAddress ip, int port) {
    char response[packet.payloadlen + 1];
    memcpy(response, packet.payload, packet.payloadlen);
    response[packet.payloadlen] = '\0';
    Serial.print("[CoAP] Response: ");
    Serial.println(response);
}

// ── Setup ────────────────────────────────────────────────────────────────────
void setup() {
    Serial.begin(115200);

    Serial.print("Connecting to WiFi");
    WiFi.begin(WIFI_SSID, WIFI_PASSWORD);
    while (WiFi.status() != WL_CONNECTED) {
        delay(500);
        Serial.print(".");
    }
    Serial.println("\nConnected!");
    Serial.print("IP: ");
    Serial.println(WiFi.localIP());

    coap.response(callback_response);
    coap.start();
}

// ── Loop ─────────────────────────────────────────────────────────────────────
void loop() {
    // Simulate a temperature reading; replace with real sensor data
    int temperature = random(20, 31);
    String payload = "{\"measurement\":\"temperature\",\"value\":" + String(temperature) + "}";

    Serial.print("[CoAP] Sending: ");
    Serial.println(payload);
    coap.put(COAP_SERVER_IP, COAP_SERVER_PORT, COAP_RESOURCE, payload.c_str());

    coap.loop();
    delay(5000);
}
