#include <WiFi.h>
#include <WiFiClientSecure.h>
#include <PubSubClient.h>
#include <ESP32Servo.h>
#include <ArduinoJson.h>
#include <time.h>

// --- IDENTIFIANTS WI-FI & EMQX CLOUD (TLS 8883) ---
const char* ssid = "Wokwi-GUEST";
const char* password = "";

const char* mqtt_server = "ge11fedf.aka.eu-central-1.emqxsl.com";
const int mqtt_port = 8883;
const char* mqtt_user = "esp32_user";
const char* mqtt_pass = "esp3232";

const char* TOPIC_APPROACH = "smartdoorbell/uca/home/door/approach";
const char* TOPIC_CMD      = "smartdoorbell/uca/home/door/cmd";

// --- BROCHES MATERIELLES ---
const int PIR_PIN    = 13;
const int SERVO_PIN  = 18;
const int LED_GREEN  = 26;
const int LED_RED    = 27;
const int BUZZER_PIN = 25;

WiFiClientSecure espClient;
PubSubClient client(espClient);
Servo doorServo;

int lastPirState = LOW;
unsigned long lastTriggerTime = 0;
const unsigned long COOLDOWN_MS = 5000;

// --- VERROUILLAGE FAIL-SECURE (0 DEGRE) ---
void lockDoorFailSecure(const char* reason) {
  doorServo.write(0);
  digitalWrite(LED_GREEN, LOW);
  Serial.print("[FAIL-SECURE] Porte verrouillee (0 deg) : ");
  Serial.println(reason);
}

// --- RECEPTION DES COMMANDES AVEC ANTI-REJEU NTP ---
void callback(char* topic, byte* payload, unsigned int length) {
  String message;
  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }

  Serial.print("Message recu [");
  Serial.print(topic);
  Serial.print("] : ");
  Serial.println(message);

  if (String(topic) != TOPIC_CMD) return;

  StaticJsonDocument<192> doc;
  DeserializationError err = deserializeJson(doc, message);

  if (err) {
    Serial.println("[SECURITE] Commande rejetee : JSON invalide.");
    return;
  }

  const char* action = doc["action"] | "";
  long msgTs = doc["ts"] | 0;
  time_t currentTs = time(nullptr);
  long delta = abs((long)currentTs - msgTs);

  // Vérification anti-rejeu : écart maximal de 5 secondes
  if (msgTs == 0 || delta > 5) {
    Serial.print("[ANTI-REJEU] Commande rejetee ! Ecart horaire = ");
    Serial.print(delta);
    Serial.println("s (max 5s)");
    return;
  }

  if (strcmp(action, "OPEN") == 0) {
    Serial.println("[OK] Timestamp valide -> Ouverture porte (90 deg)");
    doorServo.write(90);
    digitalWrite(LED_GREEN, HIGH);
    digitalWrite(LED_RED, LOW);
    delay(4000);
    lockDoorFailSecure("Fermeture automatique apres passage");
  } else if (strcmp(action, "ALARM") == 0) {
    lockDoorFailSecure("Alerte intrus");
    digitalWrite(LED_RED, HIGH);
    tone(BUZZER_PIN, 1000, 2000);
    delay(2000);
    digitalWrite(LED_RED, LOW);
  }
}

void reconnect() {
  while (!client.connected()) {
    lockDoorFailSecure("Attente reconnexion broker MQTT");
    Serial.print("Connexion MQTTS EMQX Cloud...");
    String clientId = "ESP32-SmartDoorbell-" + String(random(0xffff), HEX);

    if (client.connect(clientId.c_str(), mqtt_user, mqtt_pass)) {
      Serial.println(" Connecte !");
      client.subscribe(TOPIC_CMD, 1);
    } else {
      Serial.print(" Echec rc=");
      Serial.print(client.state());
      Serial.println(" nouvelle tentative dans 2s");
      delay(2000);
    }
  }
}

void setup() {
  Serial.begin(115200);

  pinMode(PIR_PIN, INPUT);
  pinMode(LED_GREEN, OUTPUT);
  pinMode(LED_RED, OUTPUT);
  pinMode(BUZZER_PIN, OUTPUT);

  doorServo.attach(SERVO_PIN);
  lockDoorFailSecure("Demarrage initial");

  Serial.print("Connexion Wi-Fi");
  WiFi.begin(ssid, password);
  while (WiFi.status() != WL_CONNECTED) {
    delay(300);
    Serial.print(".");
  }
  Serial.println(" Connecte !");

  // Synchronisation NTP pour l'horodatage anti-rejeu
  configTime(0, 0, "pool.ntp.org", "time.nist.gov");
  Serial.print("Synchronisation NTP");
  time_t now = time(nullptr);
  while (now < 1700000000) {
    delay(300);
    Serial.print(".");
    now = time(nullptr);
  }
  Serial.println(" OK !");

  espClient.setInsecure();
  client.setServer(mqtt_server, mqtt_port);
  client.setCallback(callback);
}

void loop() {
  if (WiFi.status() != WL_CONNECTED || !client.connected()) {
    lockDoorFailSecure("Liaison reseau interrompue");
    reconnect();
  }
  client.loop();

  int pirState = digitalRead(PIR_PIN);
  unsigned long nowMs = millis();

  if (pirState == HIGH && lastPirState == LOW && (nowMs - lastTriggerTime > COOLDOWN_MS)) {
    lastTriggerTime = nowMs;
    Serial.println("Mouvement PIR detecte -> Publication approach");
    client.publish(TOPIC_APPROACH, "{\"event\":\"approach\",\"source\":\"esp32_pir\",\"status\":1}");
  }

  lastPirState = pirState;
  delay(50);
}