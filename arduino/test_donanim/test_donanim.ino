// Parca testi: HC-SR04 + LM35 + Buzzer (Servo bu testte kapali)
const int BUZZER_PIN = 6;
const int TRIG_PIN   = 7;
const int ECHO_PIN   = 8;
const int LM35_PIN   = A0;

const int UYARI_MESAFESI_CM = 20;

void setup() {
  Serial.begin(9600);
  pinMode(BUZZER_PIN, OUTPUT);
  pinMode(TRIG_PIN, OUTPUT);
  pinMode(ECHO_PIN, INPUT);
  digitalWrite(BUZZER_PIN, LOW);

  // Acilista kisa buzzer testi (yaklasik 0.2 saniye)
  digitalWrite(BUZZER_PIN, HIGH);
  delay(200);
  digitalWrite(BUZZER_PIN, LOW);

  Serial.println("Test basladi (HC-SR04 + LM35 + Buzzer)");
}

float sicaklikOkuC() {
  long toplam = 0;
  for (int i = 0; i < 10; i++) {
    toplam += analogRead(LM35_PIN);
    delay(5);
  }
  float ortalama = toplam / 10.0;
  // 5V referans, 1024 adim, LM35 = 10 mV / C
  return ortalama * (500.0 / 1024.0);
}

float mesafeOkuCm(float sicaklikC) {
  digitalWrite(TRIG_PIN, LOW);
  delayMicroseconds(2);
  digitalWrite(TRIG_PIN, HIGH);
  delayMicroseconds(10);
  digitalWrite(TRIG_PIN, LOW);

  // 30000 us zaman asimi (yaklasik 500 cm gidis-donus siniri)
  unsigned long sure = pulseIn(ECHO_PIN, HIGH, 30000UL);
  if (sure == 0) {
    return 0;
  }

  // Sicakliga gore ses hizi (m/s -> cm/us)
  float sesHiziCmUs = (331.3 + (0.606 * sicaklikC)) / 10000.0;
  float mesafe = (sure * sesHiziCmUs) / 2.0;

  if (mesafe < 2.0 || mesafe > 400.0) {
    return 0;
  }
  return mesafe;
}

void loop() {
  float sicaklik = sicaklikOkuC();
  float mesafe = mesafeOkuCm(sicaklik);

  // 20 cm altinda gecerli nesne varsa buzzer calar
  if (mesafe > 0 && mesafe <= UYARI_MESAFESI_CM) {
    digitalWrite(BUZZER_PIN, HIGH);
  } else {
    digitalWrite(BUZZER_PIN, LOW);
  }

  Serial.print("Sicaklik: ");
  Serial.print(sicaklik, 1);
  Serial.print(" C | Mesafe: ");
  if (mesafe == 0) {
    Serial.println("0 (nesne yok)");
  } else {
    Serial.print(mesafe, 1);
    Serial.println(" cm");
  }

  delay(500);
}