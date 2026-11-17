
#include <ESP32Servo.h>
#include <WiFi.h>
#include <PubSubClient.h>
#include <ArduinoJson.h>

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
// Variables pour la detection du PIR
int lastPirState = LOW;
unsigned long lastTriggerTime = 0;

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




//---------------------------------------//
// Fonction callback : recevoir les commandes MQTT
void callback(char* topic, byte* payload, unsigned int length) { // cette fct travaille lorsque le ESP32 reçoit un message envoyé par l MQTT
// topic : Le nom du canal depuis lequel le message a été reçu.
//payload : Le contenu du message reçu.
//length : Le nombre d’octets (Bytes) du message.

  // 1. Convertir les octets recus en chaine String
  String message = "";

  for (unsigned int i = 0; i < length; i++) {
    message += (char)payload[i];
  }

  Serial.println("Message recu : " + message);


  // 2. Creer un document JSON
  StaticJsonDocument<128> doc;  // c'est pour créer une espace dans la mémoire pour stocker les données JSON

  // Lire et extraire les donnees JSON
  DeserializationError error = deserializeJson(doc, message);

  // Verifier si le JSON est valide
  if (error) {
    Serial.println("Erreur JSON !");
    return;
  }

  // 3. Recuperer la valeur de la cle action
  String action = doc["action"].as<String>();


  // 4. Si la commande est OPEN
  if (action == "OPEN") {

    Serial.println("Ouverture de la porte");

    // Eteindre la LED rouge
    digitalWrite(PIN_LED_RED, LOW);

    // Allumer la LED verte
    digitalWrite(PIN_LED_GREEN, HIGH);

    // Ouvrir la porte a 90 degres
    doorServo.write(90);

    // Emettre un bip court
    tone(PIN_BUZZER, 1000, 200);

    // Attendre 4 secondes
    delay(4000);

    // Refermer la porte
    doorServo.write(0);

    // Eteindre la LED verte
    digitalWrite(PIN_LED_GREEN, LOW);
  }


  // 5. Si la commande est ALARM
  else if (action == "ALARM") {

    Serial.println("Activation de l'alarme");

    // Garder la porte fermee
    doorServo.write(0);

    // Eteindre la LED verte
    digitalWrite(PIN_LED_GREEN, LOW);

    // Repeter 6 fois
    for (int i = 0; i < 6; i++) {

      // Allumer la LED rouge
      digitalWrite(PIN_LED_RED, HIGH);

      // Emettre un son aigu de 2000 Hz
      tone(PIN_BUZZER, 2000, 250);

      delay(250);

      // Eteindre la LED rouge
      digitalWrite(PIN_LED_RED, LOW);

      // Arreter le buzzer
      noTone(PIN_BUZZER);

      delay(250);
    }
  }

  // 6. Si la commande n'est ni OPEN ni ALARM
  else {
    Serial.println("Commande inconnue !");
  }
}



//----------------------------------------//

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
  
  // Associer la fonction callback aux messages MQTT
client.setCallback(callback);
}
///////////////////////////////////////
void loop() {
  // Maintenir la connexion MQTT
  if (!client.connected()) {
    reconnect();
  }

  client.loop();

  // Lire l'etat du capteur PIR
  int pirState = digitalRead(PIN_PIR);
  unsigned long currentTime = millis();

  // Detecter le passage LOW -> HIGH
  // et respecter un intervalle de plus de 5 secondes
  if (pirState == HIGH &&
      lastPirState == LOW &&
      currentTime - lastTriggerTime > 5000UL) {

    lastTriggerTime = currentTime;

    // Construire le document JSON
    StaticJsonDocument<128> doc;
    doc["event"] = "approach";
    doc["source"] = "esp32_pir";
    doc["status"] = 1;

    // Convertir le JSON en texte
    char buffer[128] = {};
    serializeJson(doc, buffer, sizeof(buffer));

    Serial.print("Approche detectee : ");
    Serial.println(buffer);

    // Envoyer le message au broker MQTT
    bool published = client.publish(
      "smartdoorbell/uca/home/door/approach",
      buffer
    );

    if (published) {
      Serial.println("Publication MQTT reussie !");
    } else {
      Serial.println("Echec de publication MQTT.");
    }
  }

  // Memoriser l'etat pour la prochaine lecture
  lastPirState = pirState;

  delay(50);
}
