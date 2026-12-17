import argparse
import csv
import os
import sys
import time
from datetime import datetime

import serial


def satir_cozumle(satir):
    parcalar = satir.strip().split(",")
    if len(parcalar) < 2:
        return None
    try:
        aci = int(round(float(parcalar[0])))
        mesafe = float(parcalar[1])
        sicaklik = float(parcalar[2]) if len(parcalar) >= 3 else 20.0
    except ValueError:
        return None
    if not (0 <= aci <= 180):
        return None
    return aci, mesafe, sicaklik


def main():
    parser = argparse.ArgumentParser(description="Arduino seri portundan CSV veri kaydi")
    parser.add_argument("--port", type=str, default="COM3", help="Seri port (orn. COM3)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud hizi (varsayilan 9600)")
    parser.add_argument("--sure", type=int, default=30, help="Kayit suresi, saniye (varsayilan 30)")
    parser.add_argument("--aci", type=int, default=None, help="Sadece belirli bir aciyi kaydet (orn. 90)")
    parser.add_argument("--tolerans", type=int, default=2, help="Hedef aci toleransi (+/- derece, varsayilan 2)")
    parser.add_argument("--cikti", type=str, default=None, help="CSV dosya yolu")
    args = parser.parse_args()

    os.makedirs("test_verileri", exist_ok=True)
    if args.cikti:
        dosya_yolu = args.cikti
    else:
        zaman_etiketi = datetime.now().strftime("%Y%m%d_%H%M%S")
        aci_eki = f"_aci{args.aci}" if args.aci is not None else ""
        dosya_yolu = os.path.join("test_verileri", f"olcum{aci_eki}_{zaman_etiketi}.csv")

    try:
        ser = serial.Serial(args.port, args.baud, timeout=0.2)
    except Exception as exc:
        print(f"Seri port acilamadi ({args.port}): {exc}")
        print("Ipucu: Radar arayuzu ve Arduino IDE Serial Monitor kapali olmali.")
        sys.exit(1)

    print(f"{args.port} baglandi. Arduino hazirlaniyor...")
    time.sleep(2.0)  # Arduino Uno seri port acilinca resetlenir
    ser.reset_input_buffer()

    aci_bilgi = f"{args.aci} +/- {args.tolerans} derece" if args.aci is not None else "Tum acilar"
    print(f"Kayit basladi | Sure: {args.sure} sn | Filtre: {aci_bilgi}")
    print(f"Dosya: {dosya_yolu}")

    baslangic = time.time()
    kayit_sayisi = 0

    try:
        with open(dosya_yolu, "w", newline="", encoding="utf-8") as f:
            yazici = csv.writer(f)
            yazici.writerow(["zaman", "aci_derece", "mesafe_cm", "sicaklik_c", "ses_hizi_ms"])

            while (time.time() - baslangic) < args.sure:
                ham = ser.readline().decode("utf-8", errors="ignore")
                cozulen = satir_cozumle(ham)
                if cozulen is None:
                    continue

                aci, mesafe, sicaklik = cozulen
                if args.aci is not None and abs(aci - args.aci) > args.tolerans:
                    continue

                ses_hizi = round(331.3 + 0.606 * sicaklik, 2)
                yazici.writerow([
                    datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                    aci,
                    mesafe,
                    sicaklik,
                    ses_hizi,
                ])
                kayit_sayisi += 1
                print(f"[{kayit_sayisi:3d}] Aci: {aci:3d}° | Mesafe: {mesafe:5.1f} cm | Sicaklik: {sicaklik:4.1f} °C")
    except KeyboardInterrupt:
        print("\nKayit kullanici tarafindan durduruldu.")
    finally:
        ser.close()

    print(f"\nTamamlandi. Toplam {kayit_sayisi} olcum kaydedildi -> {dosya_yolu}")


if __name__ == "__main__":
    main()