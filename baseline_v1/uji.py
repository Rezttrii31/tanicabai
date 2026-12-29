"""Pengujian prototipe: akurasi top-1 dan confusion matrix.
Jalankan: python uji.py   (menulis hasil_uji.csv untuk tabel laporan)
          python uji.py --cf   (cetak dasar penentuan CF)
"""
import csv
import json
import sys
from pathlib import Path

from engine import diagnosa, load_kb

BASE = Path(__file__).parent


def koma(x):
    return str(x).replace(".", ",")


def main():
    kb = load_kb()
    if "--cf" in sys.argv:
        for p in kb["penyakit"]:
            print(p["nama"])
            for g, cf in p["gejala"].items():
                print(f"  {g} ({koma(cf)}): {p['dasar_cf'][g]}")
        return
    data = json.load(open(BASE / "data" / "kasus_uji.json", encoding="utf-8"))
    nama = {p["kode"]: p["nama"] for p in kb["penyakit"]}
    nama["-"] = "Tidak teridentifikasi"
    labels = list(nama)
    cm = {a: {b: 0 for b in labels} for a in labels}
    baris, benar = [], 0
    for k in data["kasus"]:
        hasil = diagnosa(k["input"], kb)
        pred = hasil[0]["kode"] if hasil else "-"
        cm[k["acuan"]][pred] += 1
        ok = pred == k["acuan"]
        benar += ok
        gejala = ", ".join(f"{g} ({koma(v)})" for g, v in k["input"].items()) or "(kosong)"
        sistem = "; ".join(f"{h['nama']} {koma(h['persen'])}%" for h in hasil) or "Tidak teridentifikasi"
        baris.append([k["id"], gejala, sistem, nama[k["acuan"]], "Ya" if ok else "Tidak"])

    n = len(data["kasus"])
    print(f"Akurasi top-1: {benar}/{n} = {benar / n * 100:.2f}%\n")
    print("Confusion matrix (baris = acuan literatur, kolom = prediksi sistem)")
    print("      " + " ".join(f"{b:>4}" for b in labels))
    for a in labels:
        print(f"{a:>5} " + " ".join(f"{cm[a][b]:>4}" for b in labels))
    print("\nKelas   Presisi  Recall   F1")
    for c in labels:
        tp = cm[c][c]
        fp = sum(cm[a][c] for a in labels if a != c)
        fn = sum(cm[c][b] for b in labels if b != c)
        pr = tp / (tp + fp) if tp + fp else None
        rc = tp / (tp + fn) if tp + fn else None
        f1 = 2 * pr * rc / (pr + rc) if pr and rc else None
        fm = lambda v: f"{v:.2f}" if v is not None else "  - "
        print(f"{c:>5}   {fm(pr)}     {fm(rc)}    {fm(f1)}")

    print("\nKasus sulit (tidak dihitung dalam akurasi):")
    for s in data["kasus_sulit"]:
        hasil = diagnosa(s["input"], kb)
        print(" -", s["input"], "->", [(h["nama"], h["persen"]) for h in hasil])
        print("   ", s["catatan"])

    with open(BASE / "hasil_uji.csv", "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["No", "Gejala dipilih (CF pengguna)", "Hasil sistem", "Acuan literatur", "Sesuai?"])
        w.writerows(baris)
    print("\nTabel pengujian ditulis ke hasil_uji.csv")


if __name__ == "__main__":
    main()
