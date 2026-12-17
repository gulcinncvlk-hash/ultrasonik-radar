import argparse
import csv
import os
import statistics
import sys

import matplotlib
matplotlib.use("Agg")  # Pencere acmadan dogrudan PNG grafik kaydeder
import matplotlib.pyplot as plt


def main():
    parser = argparse.ArgumentParser(description="Radar CSV olcum analizi ve grafik uretimi")
    parser.add_argument("csv_dosya", type=str, help="Analiz edilecek CSV dosya yolu")
    parser.add_argument(
        "--gercek",
        type=float,
        default=None,
        help="Cetvel/metre ile olculen gercek mesafe (cm), orn. --gercek 20",
    )
    parser.add_argument(
        "--grafik",
        type=str,
        default=None,
        help="Grafik cikti yolu (varsayilan: rapor/<dosya_adi>_grafik.png)",
    )
    args = parser.parse_args()

    if not os.path.exists(args.csv_dosya):
        print(f"Hata: Dosya bulunamadi -> {args.csv_dosya}")
        sys.exit(1)

    toplam_satir = 0
    mesafeler = []
    sicakliklar = []
    ses_hizlari = []

    with open(args.csv_dosya, "r", encoding="utf-8") as f:
        okuyucu = csv.DictReader(f)
        for satir in okuyucu:
            toplam_satir += 1
            try:
                m = float(satir["mesafe_cm"])
                s = float(satir["sicaklik_c"])
                v = float(satir["ses_hizi_ms"])
            except (KeyError, ValueError):
                continue

            sicakliklar.append(s)
            ses_hizlari.append(v)
            if m > 0:
                mesafeler.append(m)

    if not mesafeler:
        print("Analiz edilecek gecerli (0'dan buyuk) mesafe olcumu bulunamadi.")
        sys.exit(1)

    ort_mesafe = statistics.mean(mesafeler)
    medyan_mesafe = statistics.median(mesafeler)
    std_mesafe = statistics.stdev(mesafeler) if len(mesafeler) >= 2 else 0.0
    min_mesafe = min(mesafeler)
    max_mesafe = max(mesafeler)
    ort_sicaklik = statistics.mean(sicakliklar)
    ort_ses_hizi = statistics.mean(ses_hizlari)

    print("\n=== RADAR OLCUM ANALIZ RAPORU ===")
    print(f"Dosya               : {args.csv_dosya}")
    print(f"Toplam / Gecerli    : {toplam_satir} / {len(mesafeler)} olcum")
    print(f"Ortalama Mesafe     : {ort_mesafe:.2f} cm")
    print(f"Medyan Mesafe       : {medyan_mesafe:.2f} cm")
    print(f"Standart Sapma      : {std_mesafe:.2f} cm")
    print(f"Min / Max Mesafe    : {min_mesafe:.1f} cm / {max_mesafe:.1f} cm")
    print(f"Ortalama Sicaklik   : {ort_sicaklik:.1f} C")
    print(f"Ortalama Ses Hizi   : {ort_ses_hizi:.1f} m/s")

    if args.gercek is not None and args.gercek > 0:
        sapma = ort_mesafe - args.gercek
        mae = statistics.mean(abs(m - args.gercek) for m in mesafeler)
        medyan_hata = abs(medyan_mesafe - args.gercek)
        bagil_hata = (mae / args.gercek) * 100.0

        print("--- Dogruluk Analizi ---")
        print(f"Gercek Mesafe       : {args.gercek:.2f} cm")
        print(f"Ortalama Sapma      : {sapma:+.2f} cm")
        print(f"Ort. Mutlak Hata    : {mae:.2f} cm (MAE)")
        print(f"Medyan Mutlak Hata  : {medyan_hata:.2f} cm")
        print(f"Bagil Hata (MAE %)  : %{bagil_hata:.2f}")

    # Grafik olustur ve rapor/ klasorune kaydet
    os.makedirs("rapor", exist_ok=True)
    if args.grafik:
        grafik_yolu = args.grafik
    else:
        taban_ad = os.path.splitext(os.path.basename(args.csv_dosya))[0]
        grafik_yolu = os.path.join("rapor", f"{taban_ad}_grafik.png")

    indeksler = list(range(1, len(mesafeler) + 1))
    plt.figure(figsize=(9, 4.8))
    plt.plot(indeksler, mesafeler, marker="o", linewidth=1.8, label="Olculen Mesafe (cm)")
    plt.axhline(ort_mesafe, linestyle="--", linewidth=1.5, color="orange", label=f"Ortalama ({ort_mesafe:.2f} cm)")
    plt.axhline(medyan_mesafe, linestyle=":", linewidth=1.5, color="purple", label=f"Medyan ({medyan_mesafe:.2f} cm)")

    if args.gercek is not None:
        plt.axhline(args.gercek, linestyle="-", linewidth=1.8, color="green", label=f"Gercek Mesafe ({args.gercek:.1f} cm)")

    plt.title(f"Ultrasonik Radar Mesafe Olcum Analizi (Ort. Sicaklik: {ort_sicaklik:.1f} C)")
    plt.xlabel("Olcum Sirasi")
    plt.ylabel("Mesafe (cm)")
    plt.grid(True, alpha=0.3)
    plt.legend()
    plt.tight_layout()
    plt.savefig(grafik_yolu, dpi=150)
    plt.close()

    print(f"\nGrafik kaydedildi   : {grafik_yolu}\n")


if __name__ == "__main__":
    main()