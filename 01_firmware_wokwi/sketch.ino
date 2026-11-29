#include <WiFi.h>
#include <PubSubClient.h>
#include <ESP32Servo.h>

#define PIN_PIR       13
#define PIN_SERVO     18
#define PIN_BUZZER    25
#define PIN_LED_GREEN 26
#define PIN_LED_RED   27

const char* ssid = "Wokwi-GUEST";
const char* password = "";
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

const char* TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const char* TOPIC_CMD      = "smartdoorbell/uca/home/door/cmd";

WiFiClient espClient;
PubSubClient client(espClient);
Servo doorServo;

int lastPirState = LOW;
unsigned long lastTriggerTime = 0;

void setup_wifi() {
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.println("\nWiFi connecte !");
}

void callback(char* topic, byte* payload, unsigned int length) {
  String message = "";
  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }
  message.trim();
  Serial.println("Commande MQTT recue : " + message);

  if (String(topic) == TOPIC_CMD) {
    if (message == "OPEN" || message.indexOf("\"OPEN\"") >= 0) {
      digitalWrite(PIN_LED_RED, LOW);
      digitalWrite(PIN_LED_GREEN, HIGH);
      doorServo.write(90);
      tone(PIN_BUZZER, 1200, 150);
      delay(4000);
      doorServo.write(0);
      digitalWrite(PIN_LED_GREEN, LOW);
    } else if (message == "ALARM" || message.indexOf("\"ALARM\"") >= 0) {
      doorServo.write(0);
      digitalWrite(PIN_LED_GREEN, LOW);
      digitalWrite(PIN_LED_RED, HIGH);
      for (int i = 0; i < 3; i++) {
        tone(PIN_BUZZER, 2000, 300);
        delay(400);
      }
      digitalWrite(PIN_LED_RED, LOW);
    }
  }
}

void reconnect() {
  while (!client.connected()) {
    String clientId = "ESP32-SmartDoorbell-" + String(random(0xffff), HEX);
    if (client.connect(clientId.c_str())) {
      Serial.println("Connecte au broker HiveMQ !");
      client.subscribe(TOPIC_CMD);
    } else {
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  doorServo.attach(PIN_SERVO);
  doorServo.write(0);

  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
  Serial.println("Systeme SmartDoorbell pret !");
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }
  client.loop();

  int pirState = digitalRead(PIN_PIR);
  if (pirState == HIGH && lastPirState == LOW && (millis() - lastTriggerTime > 5000)) {
    lastTriggerTime = millis();
    String jsonPayload = "{\"event\":\"approach\",\"source\":\"esp32_pir\",\"status\":1}";
    client.publish(TOPIC_APPROACH, jsonPayload.c_str());
    Serial.println("Approche PIR publiee : " + jsonPayload);
  }
  lastPirState = pirState;
  delay(50);
}