# Catatan teknis TaniCabai v2.0

Tanggal 14 Desember 2026. Pembaruan kode untuk proyek UAS Kecerdasan Buatan. Catatan ini menjelaskan implementasi dan hasil pengujian aktual; bukan revisi final laporan akademik.

## 1. Perubahan basis pengetahuan

| Komponen | v1 | v2 |
|---|---:|---:|
| Penyakit | 5 | 5 |
| Gejala | 14 | 16 |
| Relasi gejala–penyakit berbobot | 17 | 18 |
| Aturan IF–THEN eksplisit | Belum terpisah | 41 |
| Referensi yang dipetakan | Per penyakit | 10 sumber, dipetakan ke setiap relasi |
| Skenario utama | 24 | 60 (24 lama + 36 tambahan) |
| Kasus sulit lama | 2 | Tetap 2, diuji terpisah |
| Tes otomatis | Tidak tersedia | 28 metode unittest (1 metode memeriksa 36 subkasus) |

Perubahan penting berbasis literatur:

* G15 ditambahkan: layu berkembang secara bertahap. Sumber World Vegetable Center membedakan perkembangan relatif bertahap pada Fusarium dari layu permanen mendadak pada layu bakteri. Gejala G05 (layu mendadak) tidak lagi diberi bobot Fusarium. Ini penyederhanaan konservatif, bukan aturan eksklusi mutlak.
* G11 (akar membusuk) menjadi bukti bersama pada Fusarium dan layu bakteri; sumber World Vegetable Center menyatakan akar pada layu bakteri dapat rusak akibat bakteri sekunder. Pencokelatan pembuluh G06 juga merupakan bukti bersama.
* G16 ditambahkan: daun menguning ketika bercak daun banyak, sesuai panduan Cercospora. G04 (daun bawah menguning) tetap untuk Fusarium; relasi G04–Cercospora dihapus karena sumber tidak menetapkan posisi daun bawah sebagai ciri khas.
* G07 (daun kuning, mengecil, keriting) dan G14 (daun menggulung) pada virus kuning dimasukkan dalam satu kelompok bukti bentuk daun. Kedua pilihan saja tidak cukup memenuhi pola pembeda. G13 (tulang daun) atau G08 (kerdil) bersama ciri lain membantu menguatkan pola.
* Gejala G01/G02 pada antraknosa dan G10/G16 pada Cercospora memiliki kelompok yang sama agar dua laporan terkait tidak secara otomatis menambah skor secara ganda.

## 2. Mekanisme inferensi

Algoritma bottom-up mengikuti uraian Poole dan Mackworth (2023), §5.3. Fakta awal berasal dari gejala positif yang pengguna laporkan; contoh G01 dan G03. Bila keyakinan pengguna minimal 0,6, sistem juga menambahkan fakta Y_G01 dan Y_G03. Nilai 0,6 adalah kebijakan prototipe, bukan batas empiris.

Aturan berwujud konjungsi IF–THEN. OR direpresentasikan dengan beberapa aturan berkepala sama. Pada setiap putaran sistem menggunakan fakta awal putaran, menjalankan seluruh aturan yang premisnya terpenuhi, lalu menambah kesimpulan yang belum terdapat dalam working memory. Sistem berhenti saat tidak ada kesimpulan baru, termasuk bila ada siklus yang telah tercapai.

Contoh alur G01 dan G03:

1. Putaran 1: G01 → POLA_BUAH_BERCAK; G03 → POLA_BUAH_KERING.
2. Putaran 2: POLA_BUAH_BERCAK → KANDIDAT_P01. Aturan kedua dapat menuju fakta kandidat yang sama tanpa duplikasi.
3. Putaran 3: KANDIDAT_P01 AND Y_G01 AND Y_G03 → BUKTI_CUKUP_P01.
4. CF dihitung hanya untuk kandidat yang telah diturunkan. Status akhir mengevaluasi pola dan skor.

Fakta pola dan kandidat tidak dihitung sebagai bukti CF tambahan. CF hanya memakai nilai observasi pengguna. Rule BUKTI_CUKUP bukan konfirmasi penyakit, melainkan gerbang seleksi rancangan yang perlu divalidasi pakar.

## 3. Certainty Factor

CF_i = bobot relasi_i × keyakinan pengguna_i.

Untuk gejala dalam satu kelompok, versi ini memakai maksimum CF_i, lalu menggabungkan nilai antarkelompok:

CF_gabungan = CF_lama + CF_kelompok × (1 − CF_lama).

Rumus penggabungan positif mengacu pada pemodelan CF klasik dan penerapan Jamaludin et al. (2024). Penggunaan maksimum per kelompok adalah keputusan desain tambahan TaniCabai, **bukan** bagian wajib rumus CF klasik; tujuannya membatasi penghitungan bukti yang bertumpang tindih, bukan mengklaim independensi statistik. Skor disimpan dengan presisi penuh untuk pengurutan, kemudian dibulatkan dua desimal saat ditampilkan.

Contoh P01 jika G01=0,8; G02=0,6; G03=0,6:

- G01: 0,8 × 0,8 = 0,64
- G02: 0,7 × 0,6 = 0,42
- G01 dan G02 berada pada kelompok lesi buah: gunakan 0,64
- G03: 0,6 × 0,6 = 0,36 dari kelompok kerusakan buah
- CF akhir = 0,64 + 0,36 × (1 − 0,64) = 0,7696 atau 76,96%

Nilai 76,96% berarti dukungan model dalam skala tersebut, bukan probabilitas penyakit. Observasi yang tidak ada (0) dan belum diperiksa (null) berbeda pada data serta antarmuka, tetapi keduanya belum memberi CF negatif. Tidak ada dasar untuk mengarang bobot penyangkal.

### Matriks bobot utama dan asalnya

Tabel lengkap dengan URL sumber, bobot v1, alasan, kategori, kelompok dan pembanding numerik berada di hasil/audit_bobot.csv dan data/knowledge.json.

| Penyakit | Bobot v2 per gejala | Sumber utama |
|---|---|---|
| P01 Antraknosa | G01 0,8; G02 0,7; G03 0,6 | ANT, J24 |
| P02 Layu Fusarium | G04 0,5; G06 0,6; G11 0,5; G15 0,8 | FUS, BAK, J24 |
| P03 Layu Bakteri | G05 0,8; G06 0,6; G11 0,5; G12 0,9 | BAK, BAKID, FUS, J24 |
| P04 Virus Kuning | G07 0,8; G08 0,5; G13 0,8; G14 0,6 | VIR |
| P05 Bercak Daun Cercospora | G09 0,9; G10 0,6; G16 0,5 | CER, CER2, J24 |

Rubrik bersifat heuristik: 0,9 untuk gejala pembeda relatif dalam lingkup model; 0,7–0,8 untuk pola menonjol; 0,4–0,6 untuk tanda pendukung/bersama. Tidak ada bobot utama bernilai 1. Gejala G09 P05 memakai padanan pola mata kodok artikel J24 dengan MB 1 dan MD 0,1. Padanan tersebut belum identik secara operasional.

J24 menyajikan MB dan MD (tabel 3–4, halaman jurnal 321). Tabel berikut adalah **pembanding**, bukan transplantasi bobot pakar untuk objek TaniCabai.

| Relasi | Kode J24 dan padanan | MB − MD | Bobot utama v2 |
|---|---|---:|---:|
| P01/G01 | G13, bercak gelap (bukan wajib cekung) | 1,0 | 0,8 |
| P01/G03 | G14, buah keriput | 0,9 | 0,6 |
| P02/G06 | G03, jaringan batang cokelat | 1,0 | 0,6 |
| P02/G11 | G02, akar membusuk | 1,0 | 0,5 |
| P03/G06 | G06, jaringan bawah batang cokelat | 0,7 | 0,6 |
| P05/G09 | G12, bercak menyerupai mata kodok | 0,9 | 0,9 |

Pertimbangan bobot lebih rendah: padanan berbeda definisi, tanda berpotensi umum/bersama, dan bukti tunggal tidak seharusnya langsung memberi dukungan sempurna. Tidak ada wawancara pakar, data frekuensi penyakit, atau estimasi probabilitas dalam proyek. Semua nilai kuantitatif dari rubrik perlu dikalibrasi dan divalidasi sebelum penggunaan lapangan.

## 4. Aturan penanganan ketidakpastian

Sistem menampilkan satu dari empat status, tidak selalu memilih penyakit tertentu.

| Status | Kondisi |
|---|---|
| Tidak teridentifikasi | Tidak ada kandidat dari gejala positif yang diketahui; tidak berarti sehat |
| Ambigu | Skor kandidat berjarak maksimal 10 poin persentase, dua atau lebih pola memenuhi ambang, atau pola layu belum terbedakan |
| Bukti belum cukup | Skor teratas di bawah 60% atau gerbang pola belum cukup |
| Indikasi awal | Kandidat teratas ≥60%, pola memenuhi gerbang, dan tidak terkena pemeriksaan ambiguitas |

Ambang 60%, selisih 10 poin, dan keyakinan pola 0,6 ditetapkan untuk prototipe. Tidak bersumber sebagai ambang klinis yang telah diuji; pengguna dapat meninjau/mengubahnya di knowledge.json. Hasil ambigu dan bukti minim tidak memiliki kandidat utama maupun saran penanganan khusus. Sistem menawarkan gejala belum diperiksa untuk peninjauan berikutnya.

## 5. Pengujian aktual

Python 3.12.16, Flask 3.1.3. Baseline v1 direplikasi dari kode asli tanpa penggantian file. CSV identik byte demi byte dengan lampiran v1.

| Indikator | v1 | v2 (24 skenario lama) |
|---|---:|---:|
| Top-1 berdasarkan ranking | 24/24 (100%) | 21/24 (87,50%) |
| Keputusan akhir sesuai acuan (termasuk hasil kosong) | 24/24 | 19/24 (79,17%) |
| Keputusan abstain | Tidak ada | 5/24 |
| Kesesuaian di antara keputusan yang diberikan | 24/24 | 19/19 (100%) |
| Kasus penyakit saja: keputusan benar / total | 23/23 | 18/23 (78,26%) |

Kasus regresi 6, 8, 9, 10 dan 20 ditahan sebagai ambigu / bukti minim. Pada kasus 6, 8, 9 top ranking v2 juga berbeda dari label lama: definisi layu mendadak serta akar membusuk kini tidak dianggap bukti spesifik Fusarium. Pada kasus 10 terdapat seri antara dua layu. Pada kasus 20 visual daun saja berkelompok sehingga dukungan tidak cukup. Tidak ada klaim bahwa acuan lama salah secara klinis; kasus perlu pemeriksaan independen.

Dua kasus sulit lama:
* S1, G05=0,8 dan G06=0,8: P03 81,28% vs P02 48,00%. **Ambigu** karena tidak ada gerbang pola pembeda layu yang cukup. Tidak dipaksakan menjadi diagnosis P03.
* S2, G04=0,8 saja: P02 40,00%. **Bukti belum cukup**.
* Contoh seri tambahan, G06=0,8 dan G11=0,8: P02 dan P03 sama-sama 68,80%. **Ambigu**, tidak memilih berdasarkan urutan.

### 36 skenario tambahan

| Kategori desain | Jumlah | Hasil perilaku |
|---|---:|---:|
| Pola jelas | 10 | 10 indikasi sesuai |
| Gejala pengganggu | 6 | 6 indikasi sesuai |
| Ambigu | 8 | 8 abstain |
| Bukti minim | 8 | 8 abstain |
| Tanpa bukti positif | 4 | 4 tidak teridentifikasi |
| Total | 36 | 36/36 kontrak kebijakan sesuai |

Gabungan 60 skenario: 34 indikasi, 10 ambigu, 11 bukti minim dan 5 tidak teridentifikasi. Hanya 44 memiliki label acuan operasional (39 label penyakit + 5 tanpa bukti); 16 kasus sengaja tidak memiliki label penyakit tunggal. Ranking mentah cocok 41/44 (93,18%), keputusan akhir cocok 39/44 (88,64%). Untuk kasus berlabel penyakit saja, keputusan diberikan pada 34/39 (87,18%), semuanya cocok dengan label sintetis tersebut. Ini **bukan akurasi diagnosis lapangan**. Angka 100% selektif harus dibaca bersamaan dengan cakupan dan karakter skenario; 21 dari seluruh 60 skenario berstatus ambigu atau bukti minim.

Metrik menggunakan confusion matrix, precision, recall, F1 per kelas, cakupan dan akurasi selektif. F1 dihitung dengan 2TP/(2TP+FP+FN), sehingga nol dilaporkan secara benar jika ada kesalahan, dan N/A jika penyebut nol. Tidak teridentifikasi ("-") merupakan outcome terpisah; ABSTAIN menunjukkan penundaan diagnosis, bukan kelas penyakit. Pada data dengan label penyakit, ABSTAIN masuk sebagai bukan prediksi benar.

### Sensitivitas

41 varian konfigurasi dijalankan pada 60 skenario: 36 perubahan satu bobot ±0,1 (18 relasi × 2); satu profil enam padanan J24 (lima nilai berbeda); dua variasi ambang CF (0,50/0,70); dua variasi margin (0,05/0,15). Per varian, maksimum tiga status dan dua keputusan akhir berubah. Profil J24 mengubah empat ranking mentah, tiga status dan dua keputusan akhir, dan kontrak tambahan menjadi 35/36. Hasil menunjukkan pengaruh pilihan bobot/ambang, bukan bukti generalisasi. Profil utama tidak dipilih karena mengejar akurasi; varian tidak dipasang permanen.

### Pengujian kode dan Flask

28 metode unittest berhasil dijalankan, termasuk 8 metode pengujian HTTP Flask: form/pustaka/riwayat, simpan hasil ambigu, rekomendasi hanya untuk indikasi, penolakan nilai tidak valid, CSRF, kosong, dan hapus dengan persetujuan. Tes inti memeriksa titik tetap/rule cycle, seri, jejak, contoh hitung manual, korelasi, input, asal bobot, metrik nol dan kontrak 36 skenario. Pengujian browser visual terhalang Chromium yang tidak lengkap dan unduhan Playwright yang ditolak. Skrip browser opsional disediakan untuk diulang di komputer pengguna. Tidak ada uji penggunaan petani atau deployment publik.

## 6. Daftar rujukan yang digunakan

Diakses 14 Desember 2026. URL mengarah ke sumber asli/penerbit atau portal pemerintah/institusi.

- **FC.** Poole & Mackworth (2023), Artificial Intelligence: Foundations of Computational Agents, 3e, §5.3, Bottom-Up Proof Procedure. https://artint.info/3e/html/ArtInt3e.Ch5.S3.html
- **CF.** Shortliffe & Buchanan (1975), A model of inexact reasoning in medicine, Mathematical Biosciences 23, 351–379. https://doi.org/10.1016/0025-5564(75)90047-4
- **J24.** Jamaludin, Bhakti & Irawan (2024), Expert System Hama Penyakit Cabai Menggunakan Metode Forward Chaining dan Certainty Factor Berbasis Website, JIKA 8(3), 318–325, tabel 3–4 hal. 321. https://doi.org/10.31000/jika.v8i3.11847
- **ANT.** BPTP Maluku (2016), Hama Penyakit Utama Tanaman Cabai, Bawang Merah dan Pengendaliannya, §3.1 hal. 13. https://repository.pertanian.go.id/server/api/core/bitstreams/9ac2db79-72ed-43ea-bd71-7fb65f64d50b/content#page=19
- **FUS.** Kementerian Pertanian, Si-PERDITAN, Pengendalian Layu Fusarium pada Tanaman Cabai, Gejala Serangan. https://datanonkom.pertanian.go.id/siperditan/media/artikel/32
- **BAK.** AVRDC – The World Vegetable Center, Pepper Diseases: Bacterial Wilt, Symptoms. https://worldveg.tind.io/record/39505/files/f0107.pdf
- **BAKID.** Rosdiana, Asaad & Mantau (2011), Teknologi Budidaya Cabai Rawit, BPTP Gorontalo, ISBN 978-602-95813-9-3, hal. 19. https://repository.pertanian.go.id/server/api/core/bitstreams/dc8bbde1-4867-4355-9f8a-d0d1c5d3e52a/content#page=24
- **VIR.** Kementerian Pertanian, Si-PERDITAN, Pengendalian Virus Kuning pada Tanaman Cabai, Gejala serangan. https://datanonkom.pertanian.go.id/siperditan/media/artikel/53
- **CER.** Pacific Northwest Pest Management Handbooks, Pepper (Capsicum spp.) – Cercospora (Frogeye) Leaf Spot, revisi Maret 2026, Symptoms. https://pnwhandbooks.org/plantdisease/host-disease/pepper-capsicum-spp-cercospora-frogeye-leaf-spot
- **CER2.** AVRDC – The World Vegetable Center, Pepper Diseases: Cercospora Leaf Spot, Symptoms. https://worldveg.tind.io/record/39507/files/f0109.pdf

## 7. Keterbatasan dan tindak lanjut

Pengembangan ini belum membuktikan validitas agronomis. Skenario tambahan dibuat dari deskripsi gejala dan kontrak kebijakan, bukan sampel independen. Model hanya menyediakan lima kandidat, tidak menguji hama, defisiensi hara, stres air, patogen lain, maupun koinfeksi terkonfirmasi. Bobot, kelompok, aturan dan ambang perlu review penyuluh/pakar tanaman, kemudian evaluasi dengan data kasus independen. Pertahankan keputusan abstain agar bukti yang lemah tidak dipaksakan menjadi diagnosis.
