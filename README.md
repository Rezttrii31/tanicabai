# TaniCabai v2.0

Prototipe sistem pakar diagnosis awal penyakit tanaman cabai (lima kandidat), Python 3 dan Flask. Versi ini memperbaiki inferensi, representasi pengetahuan, penanganan ketidakpastian, penelusuran pembobotan dan evaluasi. Tidak memerlukan machine learning.

## Menjalankan

Ekstrak ZIP, buka terminal di dalam folder `TaniCabai_v2` (direktori tempat `app.py`).

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m unittest discover -s tests -v
.\.venv\Scripts\python.exe uji.py
.\.venv\Scripts\python.exe app.py
```

### macOS / Linux

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python -m unittest discover -s tests -v
.venv/bin/python uji.py
.venv/bin/python app.py
```

Buka **http://127.0.0.1:5000**. Riwayat analisis disimpan di browser pengguna (localStorage), bukan di server, sehingga tidak ada basis data yang dibuat. Hentikan server menggunakan Ctrl+C.

Untuk meninjau dasar semua nilai: `python uji.py --cf` (gunakan interpreter virtual environment sesuai OS). Untuk membandingkan dengan versi lama: masuk ke folder `baseline_v1`, jalankan `python uji.py` menggunakan interpreter yang sama; ini menghitung ulang 24 skenario asli dengan kode dan basis pengetahuan asli.

## Struktur direktori

| File/folder | Kegunaan |
|---|---|
| app.py | Flask, parsing input, validasi, CSRF, header keamanan |
| engine.py | Forward Chaining, pengelompokan bukti CF, seleksi status, jejak aturan |
| data/knowledge.json | 16 gejala, 5 penyakit, 18 relasi berbobot, 41 aturan IF–THEN, 10 referensi |
| data/kasus_uji_asli.json | 24 skenario asli + 2 kasus sulit |
| data/kasus_uji_tambahan.json | 36 skenario sintetis tambahan dengan target status |
| templates/ | Form, hasil, riwayat, pustaka, halaman kesalahan |
| uji.py | Evaluasi, metrik per kelas, analisis sensitivitas dan ekspor CSV/JSON |
| tests/ | 28 tes unittest, termasuk 8 pengujian HTTP/Flask dan 36 subkasus kontrak perilaku; skrip browser opsional |
| hasil/ | Hasil evaluasi, log pengujian, tabel asal bobot, sensitivitas, dan ringkasan |
| baseline_v1/ | Kode inferensi, skenario dan KB asli untuk mereplikasi pembanding |
| CATATAN_TEKNIS.md | Penjelasan algoritma, perubahan bobot, sumber dan batas validitas |

## Cara menggunakan

1. Periksa satu tanaman. Pilih gejala pada formulir.
2. Pilih "Belum tahu / belum diperiksa" jika tidak mengetahui gejala, bukan "Tidak ada".
3. Klik Analisis gejala. Sistem menampilkan status, kandidat, skor dukungan CF dan penjelasan. Jejak Forward Chaining dan rincian CF dapat dibuka.
4. Jika ambigu atau bukti belum cukup, amati gejala pembeda yang disarankan atau konsultasikan ke penyuluh. Sistem tidak memberikan saran khusus untuk kandidat yang tidak ditetapkan.
5. Simpan pengamatan jika diperlukan. Pustaka menyediakan tautan referensi untuk setiap relasi.

**Peringatan:** model ini belum divalidasi pakar dan belum diuji pada data lapangan independen. Tidak teridentifikasi bukan berarti tanaman sehat. Skor CF bukan probabilitas penyakit. Gunakan aplikasi sebagai bantuan pembelajaran dan pemeriksaan awal, bukan penentu penggunaan pestisida. Server Flask hanya untuk penggunaan lokal; belum menyediakan autentikasi, multiuser, HTTPS produksi atau keamanan penyebaran publik.

## Pengujian browser opsional

`python -m pip install playwright`, `python -m playwright install chromium`, lalu `python tests/cek_browser.py`. Untuk Chromium sistem, atur variabel lingkungan CHROMIUM_PATH ke binary yang benar. Skrip menguji alur desktop dan mobile dan menyimpan tangkapan layar. Pengujian browser visual belum dapat dijalankan dalam lingkungan pembuatan karena executable Chromium tidak tersedia dan unduhan browser menghasilkan 403. Pengujian HTTP Flask berhasil dijalankan tanpa browser.

Lingkungan tes: Python 3.12.16, Flask 3.1.3. Semua data pengujian berupa skenario sintetis, bukan hasil pemeriksaan laboratorium/lapangan.
