import argparse
import csv
import math
import os
import random
import sys
import time
from datetime import datetime

import pygame

try:
    import serial
except ImportError:
    serial = None

# Ekran ve radar ayarlari
GENISLIK = 1000
YUKSEKLIK = 640
MERKEZ_X = GENISLIK // 2
MERKEZ_Y = YUKSEKLIK - 105
YARICAP = 430
MAX_MENZIL_CM = 150.0
UYARI_MESAFE_CM = 20.0
IZ_SURESI_SN = 3.5

# Renkler (R, G, B)
ARKA_PLAN = (8, 16, 12)
IZGARA_YESIL = (25, 110, 55)
PARLAK_YESIL = (50, 235, 110)
UYARI_KIRMIZI = (255, 65, 65)
NESNE_SARI = (255, 210, 50)
METIN_ACIK = (210, 245, 220)
PANEL_ARKA = (14, 28, 20)


def kutupsal_to_ekran(aci_derece, mesafe_cm):
    rad = math.radians(aci_derece)
    oran = min(max(mesafe_cm / MAX_MENZIL_CM, 0.0), 1.0)
    r = oran * YARICAP
    x = MERKEZ_X + r * math.cos(rad)
    y = MERKEZ_Y - r * math.sin(rad)
    return int(x), int(y)


def radar_izgarasi_ciz(ekran, font_kucuk):
    # Mesafe halkalari (30, 60, 90, 120, 150 cm)
    for mesafe in (30, 60, 90, 120, 150):
        r = int((mesafe / MAX_MENZIL_CM) * YARICAP)
        dikdortgen = pygame.Rect(MERKEZ_X - r, MERKEZ_Y - r, r * 2, r * 2)
        kalinlik = 2 if mesafe == 150 else 1
        pygame.draw.arc(ekran, IZGARA_YESIL, dikdortgen, 0, math.pi, kalinlik)
        etiket = font_kucuk.render(f"{mesafe} cm", True, IZGARA_YESIL)
        ekran.blit(etiket, (MERKEZ_X + r - 38, MERKEZ_Y + 6))

    # 20 cm uyari esigi halkasi (kirmizi ince yay)
    r_uyari = int((UYARI_MESAFE_CM / MAX_MENZIL_CM) * YARICAP)
    dikdortgen_uyari = pygame.Rect(
        MERKEZ_X - r_uyari, MERKEZ_Y - r_uyari, r_uyari * 2, r_uyari * 2
    )
    pygame.draw.arc(ekran, (140, 40, 40), dikdortgen_uyari, 0, math.pi, 1)

    # Aci cizgileri (0, 30, 60, 90, 120, 150, 180 derece)
    for aci in range(0, 181, 30):
        x_son, y_son = kutupsal_to_ekran(aci, MAX_MENZIL_CM)
        pygame.draw.line(ekran, IZGARA_YESIL, (MERKEZ_X, MERKEZ_Y), (x_son, y_son), 1)

        rad = math.radians(aci)
        tx = MERKEZ_X + (YARICAP + 22) * math.cos(rad)
        ty = MERKEZ_Y - (YARICAP + 22) * math.sin(rad)
        etiket = font_kucuk.render(f"{aci}°", True, PARLAK_YESIL)
        rect = etiket.get_rect(center=(int(tx), int(ty)))
        ekran.blit(etiket, rect)

    # Taban cizgisi
    pygame.draw.line(
        ekran,
        PARLAK_YESIL,
        (MERKEZ_X - YARICAP, MERKEZ_Y),
        (MERKEZ_X + YARICAP, MERKEZ_Y),
        2,
    )


def tarama_izi_ciz(ekran, tarama_gecmisi):
    toplam = len(tarama_gecmisi)
    if toplam == 0:
        return
    for i, aci in enumerate(tarama_gecmisi):
        oran = (i + 1) / toplam
        renk = (int(20 * oran), int(235 * oran), int(95 * oran))
        x_son, y_son = kutupsal_to_ekran(aci, MAX_MENZIL_CM)
        kalinlik = 3 if i == toplam - 1 else 1
        pygame.draw.line(ekran, renk, (MERKEZ_X, MERKEZ_Y), (x_son, y_son), kalinlik)


def nesneleri_ciz(ekran, tespitler, simdi):
    silinecekler = []
    for aci, (mesafe, zaman) in tespitler.items():
        gecen = simdi - zaman
        if gecen > IZ_SURESI_SN:
            silinecekler.append(aci)
            continue

        parlaklik = max(0.15, 1.0 - (gecen / IZ_SURESI_SN))
        x, y = kutupsal_to_ekran(aci, mesafe)

        if mesafe <= UYARI_MESAFE_CM:
            renk = (
                int(UYARI_KIRMIZI[0] * parlaklik),
                int(UYARI_KIRMIZI[1] * parlaklik),
                int(UYARI_KIRMIZI[2] * parlaklik),
            )
            nokta_r = 7
        else:
            renk = (
                int(NESNE_SARI[0] * parlaklik),
                int(NESNE_SARI[1] * parlaklik),
                int(NESNE_SARI[2] * parlaklik),
            )
            nokta_r = 5

        pygame.draw.circle(ekran, renk, (x, y), nokta_r)

    for aci in silinecekler:
        del tespitler[aci]


def bilgi_paneli_ciz(ekran, font_orta, font_kucuk, aci, mesafe, sicaklik, mod_bilgi, csv_dosya):
    panel = pygame.Rect(0, YUKSEKLIK - 80, GENISLIK, 80)
    pygame.draw.rect(ekran, PANEL_ARKA, panel)
    pygame.draw.line(ekran, IZGARA_YESIL, (0, YUKSEKLIK - 80), (GENISLIK, YUKSEKLIK - 80), 2)

    ses_hizi = 331.3 + 0.606 * sicaklik
    mesafe_yazi = f"{mesafe:5.1f} cm" if mesafe > 0 else "Nesne Yok"
    uyari = mesafe > 0 and mesafe <= UYARI_MESAFE_CM

    satir1 = (
        f"Aci: {aci:3d}°   |   Mesafe: {mesafe_yazi}   |   "
        f"Sicaklik: {sicaklik:4.1f} °C   |   Ses Hizi: {ses_hizi:5.1f} m/s"
    )
    renk1 = UYARI_KIRMIZI if uyari else METIN_ACIK
    ekran.blit(font_orta.render(satir1, True, renk1), (24, YUKSEKLIK - 66))

    durum = "UYARI: YAKIN NESNE (<= 20 cm)!" if uyari else "DURUM: NORMAL TARAMA"
    kayit_not = f"  |  CSV: {os.path.basename(csv_dosya)}" if csv_dosya else ""
    satir2 = f"{durum}   |   Mod: {mod_bilgi}{kayit_not}   |   Cikis: ESC"
    renk2 = UYARI_KIRMIZI if uyari else PARLAK_YESIL
    ekran.blit(font_kucuk.render(satir2, True, renk2), (24, YUKSEKLIK - 32))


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
    parser = argparse.ArgumentParser(description="Ultrasonik Radar Canli Arayuzu")
    parser.add_argument("--port", type=str, default="COM3", help="Seri port (orn. COM3)")
    parser.add_argument("--baud", type=int, default=9600, help="Baud hizi (varsayilan 9600)")
    parser.add_argument("--sahte", action="store_true", help="Arduino olmadan simulasyon modu")
    parser.add_argument("--csv", action="store_true", help="Olcumleri test_verileri/ altina CSV kaydet")
    args = parser.parse_args()

    ser = None
    if not args.sahte:
        if serial is None:
            print("Hata: pyserial kurulu degil. 'python -m pip install pyserial' calistirin.")
            sys.exit(1)
        try:
            ser = serial.Serial(args.port, args.baud, timeout=0.02)
            print(f"{args.port} ({args.baud} baud) baglandi. Veri bekleniyor...")
        except Exception as exc:
            print(f"Seri port acilamadi ({args.port}): {exc}")
            print("Ipucu: Arduino IDE Serial Monitor kapali olmali.")
            sys.exit(1)

    csv_dosya_yolu = None
    csv_f = None
    csv_yazici = None
    if args.csv:
        os.makedirs("test_verileri", exist_ok=True)
        zaman_damgasi = datetime.now().strftime("%Y%m%d_%H%M%S")
        csv_dosya_yolu = os.path.join("test_verileri", f"radar_{zaman_damgasi}.csv")
        csv_f = open(csv_dosya_yolu, "w", newline="", encoding="utf-8")
        csv_yazici = csv.writer(csv_f)
        csv_yazici.writerow(["zaman", "aci_derece", "mesafe_cm", "sicaklik_c", "ses_hizi_ms"])

    pygame.init()
    ekran = pygame.display.set_mode((GENISLIK, YUKSEKLIK))
    pygame.display.set_caption("Ultrasonik Radar Sistemi (HC-SR04 + LM35)")
    saat = pygame.time.Clock()

    font_baslik = pygame.font.SysFont("consolas", 24, bold=True)
    font_orta = pygame.font.SysFont("consolas", 18, bold=True)
    font_kucuk = pygame.font.SysFont("consolas", 15)

    guncel_aci = 90
    guncel_mesafe = 0.0
    guncel_sicaklik = 20.0
    tespitler = {}
    tarama_gecmisi = []

    # Simulasyon degiskenleri
    sahte_aci = 10
    sahte_yon = 2
    son_sahte_zaman = time.time()

    mod_bilgi = "SIMULASYON" if args.sahte else f"{args.port} @ {args.baud}"
    calisiyor = True

    try:
        while calisiyor:
            simdi = time.time()
            for olay in pygame.event.get():
                if olay.type == pygame.QUIT:
                    calisiyor = False
                elif olay.type == pygame.KEYDOWN and olay.key in (pygame.K_ESCAPE, pygame.K_q):
                    calisiyor = False

            yeni_veriler = []
            if args.sahte:
                if simdi - son_sahte_zaman >= 0.05:
                    son_sahte_zaman = simdi
                    sahte_aci += sahte_yon
                    if sahte_aci >= 170 or sahte_aci <= 10:
                        sahte_yon = -sahte_yon
                    # Simulasyonda iki ornek nesne uret
                    if 40 <= sahte_aci <= 58:
                        m = 16.0 + random.uniform(-0.8, 0.8)
                    elif 115 <= sahte_aci <= 132:
                        m = 82.0 + random.uniform(-1.5, 1.5)
                    else:
                        m = 0.0
                    yeni_veriler.append((sahte_aci, round(m, 1), 21.5))
            else:
                okunan = 0
                while ser.in_waiting > 0 and okunan < 15:
                    ham = ser.readline().decode("utf-8", errors="ignore")
                    cozulen = satir_cozumle(ham)
                    if cozulen is not None:
                        yeni_veriler.append(cozulen)
                    okunan += 1

            for aci, mesafe, sicaklik in yeni_veriler:
                guncel_aci = aci
                guncel_mesafe = mesafe
                guncel_sicaklik = sicaklik

                tarama_gecmisi.append(aci)
                if len(tarama_gecmisi) > 16:
                    tarama_gecmisi.pop(0)

                if mesafe > 0:
                    tespitler[aci] = (mesafe, simdi)
                elif aci in tespitler:
                    del tespitler[aci]

                if csv_yazici is not None:
                    ses_hizi = 331.3 + 0.606 * sicaklik
                    csv_yazici.writerow([
                        datetime.now().strftime("%Y-%m-%d %H:%M:%S.%f")[:-3],
                        aci,
                        mesafe,
                        sicaklik,
                        round(ses_hizi, 2),
                    ])

            ekran.fill(ARKA_PLAN)
            baslik = font_baslik.render("ULTRASONIK RADAR EKRANI", True, PARLAK_YESIL)
            ekran.blit(baslik, (24, 18))

            radar_izgarasi_ciz(ekran, font_kucuk)
            tarama_izi_ciz(ekran, tarama_gecmisi)
            nesneleri_ciz(ekran, tespitler, simdi)
            bilgi_paneli_ciz(
                ekran,
                font_orta,
                font_kucuk,
                guncel_aci,
                guncel_mesafe,
                guncel_sicaklik,
                mod_bilgi,
                csv_dosya_yolu,
            )

            pygame.display.flip()
            saat.tick(60)
    finally:
        if ser is not None and ser.is_open:
            ser.close()
        if csv_f is not None:
            csv_f.close()
            print(f"Veriler kaydedildi: {csv_dosya_yolu}")
        pygame.quit()


if __name__ == "__main__":
    main()