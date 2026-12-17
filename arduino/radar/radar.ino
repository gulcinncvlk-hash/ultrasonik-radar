// Ana Radar Kodu: HC-SR04 + SG90 + LM35 + Buzzer (Medyan Filtreli)
#include <Servo.h>

// Donanim Pinleri
const int BUZZER_PIN = 6;
const int TRIG_PIN   = 7;
const int ECHO_PIN   = 8;
const int SERVO_PIN  = 9;
const int LM35_PIN   = A0;

// Tarama ve Uyari Ayarlari
const int MIN_ACI           = 10;    // Kablolari germemek icin 10-170 arasi
const int MAX_ACI           = 170;
const int ACI_ADIMI         = 2;     // Her adimda 2 derece doner
const float UYARI_MESAFE_CM = 20.0;  // 20 cm alti uyari esigi
const float MAX_MENZIL_CM   = 150.0; // Radar ekraninin ust olcum siniri
const bool BUZZER_AKTIF     = true;  // Sessiz calismak istersen false yap

Servo radarServo;
float guncelSicaklikC = 20.0;

float sicaklikOkuC() {
  long toplam = 0;
  for (int i = 0; i < 10; i++) {
    toplam += analogRead(LM35_PIN);
    delay(3);
  }
  return (toplam / 10.0) * (500.0 / 1024.0);
}

float tekMesafeOkuCm(float sicaklikC) {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  // 12000 us zaman asimi (~200 cm siniri, taramayi yavaslatmaz)
  unsigned long sure = pulseIn(ECHO_PIN, HIGH, 12000UL);
  if (sure == 0) return 0.0;

  float sesHiziCmUs = (331.3 + (0.606 * sicaklikC)) / 10000.0;
  float mesafe = (sure * sesHiziCmUs) / 2.0;

  if (mesafe < 2.0 || mesafe > MAX_MENZIL_CM) {
    return 0.0;
  }
  return mesafe;
}

float medyan3(float a, float b, float c) {
  if (a > b) { float t = a; a = b; b = t; }
  if (b > c) { float t = b; b = c; c = t; }
  if (a > b) { float t = a; a = b; b = t; }
  return b;
}

float filtreliMesafeOkuCm(float sicaklikC) {
  float m1 = tekMesafeOkuCm(sicaklikC);
  delay(8);
  float m2 = tekMesafeOkuCm(sicaklikC);
  delay(8);
  float m3 = tekMesafeOkuCm(sicaklikC);
  return medyan3(m1, m2, m3);
}

void taraVeGonder(int aci) {
  radarServo.write(aci);
  delay(25); // Servonun konuma oturmasi icin bekleme

  float mesafe = filtreliMesafeOkuCm(guncelSicaklikC);

  if (BUZZER_AKTIF && mesafe > 0.0 && mesafe <= UYARI_MESAFE_CM) {
    digitalWrite(BUZZER_PIN, HIGH);
  } else {
    digitalWrite(BUZZER_PIN, LOW);
  }

  // Seri port formati: aci,mesafe,sicaklik (0 = nesne yok)
  Serial.print(aci);
  Serial.print(",");
  if (mesafe == 0.0) {
    Serial.print("0");
  } else {
    Serial.print(mesafe, 1);
  }
  Serial.print(",");
  Serial.println(guncelSicaklikC, 1);
}

void setup() {
  Serial.begin(9600);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  digitalWrite(BUZZER_PIN, LOW);

  radarServo.attach(SERVO_PIN);
  radarServo.write(90);
  delay(500);

  guncelSicaklikC = sicaklikOkuC();
}

void loop() {
  guncelSicaklikC = sicaklikOkuC();
  for (int aci = MIN_ACI; aci <= MAX_ACI; aci += ACI_ADIMI) {
    taraVeGonder(aci);
  }

  guncelSicaklikC = sicaklikOkuC();
  for (int aci = MAX_ACI; aci >= MIN_ACI; aci -= ACI_ADIMI) {
    taraVeGonder(aci);
  }
}