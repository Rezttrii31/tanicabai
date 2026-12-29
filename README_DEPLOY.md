# Menayangkan TaniCabai sebagai link publik (GitHub + Render)

## 1. Unggah ke GitHub
1. Buat repositori baru di github.com (nama bebas, misalnya `tanicabai`, visibilitas Public).
2. Di folder proyek (folder yang berisi `app.py`), jalankan di terminal:
   ```
   git init
   git add .
   git commit -m "TaniCabai"
   git branch -M main
   git remote add origin https://github.com/NAMA-ANDA/tanicabai.git
   git push -u origin main
   ```
3. Pastikan `riwayat_v2.db` dan folder `venv` tidak ikut terunggah (sudah diatur di `.gitignore`).

## 2. Tayangkan di Render (gratis)
1. Buka render.com, daftar dengan akun GitHub.
2. Pilih **New +** lalu **Blueprint** (atau **Web Service**), pilih repositori `tanicabai`.
3. Render membaca `render.yaml`. Isi yang dipakai:
   - Build: `pip install -r requirements.txt`
   - Start: `gunicorn app:app`
   - `TANICABAI_SECRET` dibuat otomatis. Jangan dihapus, sebab dibutuhkan agar sesi dan token CSRF konsisten.
4. Setelah proses selesai, Render menampilkan alamat seperti `https://tanicabai.onrender.com`. Itulah link publiknya.

Catatan layanan gratis: server tidur setelah beberapa menit tanpa pengunjung, sehingga akses pertama bisa memakan waktu sekitar satu menit. Buka link beberapa menit sebelum presentasi.

## 3. Riwayat analisis
Riwayat disimpan di browser masing-masing pengguna (localStorage). Tidak ada data pengguna yang tersimpan di server, dan satu pengguna tidak dapat melihat riwayat pengguna lain.

## 4. Sebelum dipublikasikan
- Isi sumber dan lisensi setiap foto di `static/sumber_manual.csv`.
- Jalankan uji: `python -m unittest discover -s tests`.
