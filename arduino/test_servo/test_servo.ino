// Parca testi: Yalnizca SG90 Servo Motor (D9)
#include <Servo.h>

const int BUZZER_PIN = 6;
const int SERVO_PIN  = 9;

Servo radarServo;

void setup() {
  Serial.begin(9600);
  pinMode(BUZZER_PIN, OUTPUT);
  digitalWrite(BUZZER_PIN, LOW); // Test boyunca buzzer sessiz

  radarServo.attach(SERVO_PIN);
  radarServo.write(90);          // Once orta konuma (90 derece) gel
  Serial.println("Servo testi basladi - Orta konum (90 derece)");
  delay(1500);
}

void loop() {
  // 0'dan 180'e yavasca don (kablolari sarsmamak icin yumusak hareket)
  for (int aci = 0; aci <= 180; aci += 2) {
    radarServo.write(aci);
    Serial.print("Aci: ");
    Serial.println(aci);
    delay(35);
  }
  delay(500);

  // 180'den 0'a yavasca geri don
  for (int aci = 180; aci >= 0; aci -= 2) {
    radarServo.write(aci);
    Serial.print("Aci: ");
    Serial.println(aci);
    delay(35);
  }
  delay(500);
}