
#include <ESP32Servo.h>
#include <WiFi.h>
#include <PubSubClient.h>

#define PIN_PIR       13
#define PIN_SERVO     18
#define PIN_BUZZER    25
#define PIN_LED_GREEN 26
#define PIN_LED_RED   27

// Configuration Wi-Fi
const char* ssid = "Wokwi-GUEST";
const char* password = "";

// Configuration MQTT
const char* mqtt_server = "broker.hivemq.com";
const int mqtt_port = 1883;

// Objet de connexion
WiFiClient espClient;
PubSubClient client(espClient);

Servo doorServo;

// Fonction de connexion Wi-Fi
void setup_wifi() {
  Serial.println("Connexion au WiFi...");

  WiFi.begin(ssid, password);

  while (WiFi.status() != WL_CONNECTED) {
    delay(500);
    Serial.print(".");
  }

  Serial.println();
  Serial.println("WiFi Connecte !");
  Serial.print("Adresse IP : ");
  Serial.println(WiFi.localIP());
}

// Fonction de reconnexion MQTT
void reconnect() {
  while (!client.connected()) {
    Serial.println("Connexion au broker MQTT...");

    if (client.connect("SmartDoorbell_ESP32")) {
      Serial.println("Broker MQTT Connecte !");

      client.subscribe("smartdoorbell/uca/home/door/cmd");

      Serial.println("Abonnement au topic reussi !");
    } else {
      Serial.print("Echec MQTT, code : ");
      Serial.println(client.state());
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

  Serial.println("Systeme SmartDoorbell pret !");

  setup_wifi();
  client.setServer(mqtt_server, mqtt_port);
}

void loop() {
  if (!client.connected()) {
    reconnect();
  }

  client.loop();

  if (digitalRead(PIN_PIR) == HIGH) {
    Serial.println("Mouvement detecte !");

    digitalWrite(PIN_LED_GREEN, HIGH);
    doorServo.write(90);
    tone(PIN_BUZZER, 1000, 200);

    delay(2000);

    doorServo.write(0);
    digitalWrite(PIN_LED_GREEN, LOW);
  }

  delay(100);
}
