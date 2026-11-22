#include <ESP32Servo.h>

#define PIN_PIR       13
#define PIN_SERVO     18
#define PIN_BUZZER    25
#define PIN_LED_GREEN 26
#define PIN_LED_RED   27

Servo doorServo;

void setup() {
  Serial.begin(115200);
  pinMode(PIN_PIR, INPUT);
  pinMode(PIN_LED_GREEN, OUTPUT);
  pinMode(PIN_LED_RED, OUTPUT);
  pinMode(PIN_BUZZER, OUTPUT);

  doorServo.attach(PIN_SERVO);
  doorServo.write(0); // Porte fermée
  Serial.println("Systeme SmartDoorbell pret !");
}

void loop() {
  if (digitalRead(PIN_PIR) == HIGH) {
    Serial.println("Mouvement detecte !");
    digitalWrite(PIN_LED_GREEN, HIGH);
    doorServo.write(90);         // Ouvre
    tone(PIN_BUZZER, 1000, 200); // Bip
    delay(2000);
    doorServo.write(0);          // Ferme
    digitalWrite(PIN_LED_GREEN, LOW);
  }
  delay(100);
}