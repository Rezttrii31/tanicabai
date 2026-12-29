"""Buat daftar sumber foto: jalankan setelah semua foto masuk ke static/foto/Gxx/.
Menambahkan baris kosong ke static/sumber_manual.csv untuk setiap foto yang belum punya sumber.
Lalu buka file itu di Excel/VS Code dan isi: judul, penulis, lisensi, halaman (alamat web asli)."""
import csv
from pathlib import Path

STATIC = Path(__file__).parent / "static"
KOLOM = ["kode", "file", "judul", "penulis", "lisensi", "halaman"]

def baca(nama):
    p = STATIC / nama
    if not p.exists():
        return []
    with open(p, encoding="utf-8-sig") as f:
        return list(csv.DictReader(f))

ada = {r["file"] for nama in ("sumber_foto.csv", "sumber_manual.csv") for r in baca(nama)}
manual = baca("sumber_manual.csv")
baru = 0
for folder in sorted((STATIC / "foto").glob("G*")):
    for f in sorted(folder.iterdir()):
        if f.suffix.lower() in (".jpg", ".jpeg", ".png") and f.name not in ada:
            manual.append(dict(zip(KOLOM, [folder.name, f.name, "", "Sumber: belum diisi", "lisensi belum diperiksa", ""])))
            baru += 1
with open(STATIC / "sumber_manual.csv", "w", newline="", encoding="utf-8") as h:
    w = csv.DictWriter(h, KOLOM); w.writeheader(); w.writerows(manual)
print(baru, "foto ditambahkan ke static/sumber_manual.csv")