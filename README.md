# Ultrasonik Radar Projesi

HC-SR04 ultrasonik mesafe sensörü, SG90 servo motor ve LM35 sıcaklık sensörü kullanarak tarama yapan Arduino tabanlı radar sistemi; Python (Pygame) ile gerçek zamanlı radar arayüzü, CSV veri kaydı ve doğruluk analizi içerir.

## Teknik Özellikler ve Donanım Kuralları

* **Mikrodenetleyici:** Arduino UNO
* **Pin Bağlantıları:**
  * HC-SR04 `TRIG` → `D7`
  * HC-SR04 `ECHO` → `D8`
  * SG90 Servo Sinyal → `D9`
  * Buzzer Kontrolü → `D6` (1 kΩ direnç ve BC337 transistör üzerinden)
  * LM35 Sıcaklık Sensörü → `A0`
  * Güç ve Topraklama: Servo motor harici `5V 2A` adaptör ile beslenir; adaptör eksi (`-`) hattı ile Arduino `GND` pini breadboard üzerinde ortaktır.
* **Sıcaklık Telafisi:** Ses hızı LM35 okumasına göre dinamik hesaplanır ($v = 331.3 + 0.606 \times T$).
* **Gürültü Filtreleme:** Her açı adımında 3 ölçümün medyanı alınır.
* **Seri Haberleşme:** `9600 baud`, veri formatı `aci,mesafe,sicaklik\n` (`0` = menzil dışı / nesne yok).
* **Uyarı Eşiği:** `20 cm` ve altında buzzer ile arayüz uyarısı aktif olur.

## Klasör Yapısı

| Klasör | İçerik |
| :--- | :--- |
| `arduino/radar` | Ana Arduino radar kodu (LM35 telafili ve medyan filtreli) |
| `arduino/test_donanim` | HC-SR04, LM35 ve buzzer birim test kodu |
| `arduino/test_servo` | SG90 servo motor birim test kodu |
| `arayuz` | Pygame ile gerçek zamanlı radar arayüzü (`radar_arayuz.py`) |
| `veri_kayit` | Seri port CSV kayıt (`veri_kayit.py`) ve analiz/grafik (`analiz.py`) scriptleri |
| `test_verileri` | Deneylerde kaydedilen CSV ölçüm dosyaları |
| `devre` | Devre şeması ve bağlantı görselleri |
| `rapor` | Analiz grafikleri ve proje raporu |

## Kurulum ve Çalıştırma

```bash
# 1. Gerekli Python kütüphanelerini kurun
python -m pip install -r requirements.txt

# 2. Arayüzü Arduino olmadan simülasyon modunda deneyin
python arayuz/radar_arayuz.py --sahte

# 3. Gerçek donanım ile radar ekranını başlatın (isteğe bağlı --csv ile kaydedin)
python arayuz/radar_arayuz.py --port COM3
python arayuz/radar_arayuz.py --port COM3 --csv

# 4. Belirli açıda sabit süre CSV ölçüm kaydı alın
python veri_kayit/veri_kayit.py --port COM3 --aci 90 --sure 30

# 5. Kaydedilen CSV verisini analiz edin ve grafik üretin
python veri_kayit/analiz.py test_verileri/olcum.csv --gercek 20
```

> **Not:** Python arayüzünü veya veri kayıt scriptini çalıştırmadan önce Arduino IDE'deki Serial Monitor'ü kapatın; seri port aynı anda yalnızca tek bir uygulama tarafından kullanılabilir.