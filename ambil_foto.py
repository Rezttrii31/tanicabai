"""Unduh kandidat foto berlisensi terbuka dari Wikimedia Commons (butuh internet).
Hasil: foto_kandidat/G01..G16, static/sumber_foto.csv, dan foto_kandidat/pilih.html."""
import csv, html, json, re, time, urllib.error, urllib.parse, urllib.request
from pathlib import Path

BASE = Path(__file__).parent
API = "https://commons.wikimedia.org/w/api.php"
# Wikimedia meminta kontak pada User-Agent: ganti dengan email Anda.
UA = {"User-Agent": "TaniCabai/2.0 (tugas kuliah; kontak: reztrilestari5243@gmail.com)"}
JEDA = 4  # detik antarpermintaan
MAKS = 8  # foto per gejala
CARI = {
 "G01": ["anthracnose pepper", "Colletotrichum capsici", "anthracnose chili"],
 "G02": ["Colletotrichum acervuli", "anthracnose fruit lesion", "Colletotrichum fruit"],
 "G03": ["dried chili rot", "mummified pepper fruit", "rotten chili"],
 "G04": ["Fusarium wilt yellow leaves pepper", "Fusarium wilt yellowing"],
 "G05": ["bacterial wilt pepper plant", "Ralstonia wilt"],
 "G06": ["vascular browning stem wilt", "Fusarium vascular discoloration stem"],
 "G07": ["pepper leaf curl virus", "chili yellow leaf curl"],
 "G08": ["stunted pepper plant virus", "leaf curl virus stunting"],
 "G09": ["Cercospora capsici", "frogeye leaf spot pepper"],
 "G10": ["pepper defoliation leaf spot", "Cercospora defoliation"],
 "G11": ["root rot pepper", "Fusarium root rot"],
 "G12": ["bacterial streaming test Ralstonia", "bacterial ooze stem water"],
 "G13": ["yellow vein leaf virus pepper", "begomovirus yellow vein"],
 "G14": ["pepper leaf curling", "Capsicum leaf curl"],
 "G15": ["wilting pepper plant", "Fusarium wilt plant"],
 "G16": ["Cercospora leaf spot yellowing", "leaf spot chlorosis pepper"],
}

class Dibatasi(Exception):
    pass

def ambil(url):
    for tunggu in (30, 60, 120, None):
        time.sleep(JEDA)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
                return r.read()
        except urllib.error.HTTPError as e:
            if e.code not in (429, 503):
                raise
            if tunggu is None:
                raise Dibatasi()
            saran = e.headers.get("Retry-After", "") if e.headers else ""
            lama = max(tunggu, int(saran)) if saran.isdigit() else tunggu
            print(f"  dibatasi server, menunggu {lama} detik...")
            time.sleep(lama)

def bersih(meta, kunci):
    return html.unescape(re.sub("<[^>]+>", "", meta.get(kunci, {}).get("value", ""))).strip()

def cari(q):
    p = {"action": "query", "format": "json", "generator": "search", "gsrnamespace": 6,
         "gsrsearch": q, "gsrlimit": 10, "prop": "imageinfo",
         "iiprop": "url|extmetadata|mime", "iiurlwidth": 500}
    data = json.loads(ambil(API + "?" + urllib.parse.urlencode(p)))
    return data.get("query", {}).get("pages", {}).values()

KOLOM = ["kode", "file", "judul", "penulis", "lisensi", "halaman"]

def simpan(baris):
    with open(BASE / "static" / "sumber_foto.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, KOLOM); w.writeheader(); w.writerows(baris)
    galeri = []
    for kode, q in CARI.items():
        galeri.append(f"<h2>{kode}: {q[0]}</h2>")
        for r in baris:
            if r["kode"] == kode:
                galeri.append(f'<figure><img src="{kode}/{r["file"]}"><figcaption>{r["file"]}<br>'
                              f'<a href="{r["halaman"]}">{html.escape(r["judul"])}</a></figcaption></figure>')
    (BASE / "foto_kandidat" / "pilih.html").write_text(
        "<meta charset='utf-8'><style>figure{display:inline-block;width:260px;vertical-align:top}img{width:100%}</style>"
        + "".join(galeri), encoding="utf-8")

def main():
    (BASE / "static").mkdir(exist_ok=True)
    daftar_lama = BASE / "static" / "sumber_foto.csv"
    baris = []
    if daftar_lama.exists():  # lanjutkan hasil sebelumnya
        with open(daftar_lama, encoding="utf-8") as f:
            baris = list(csv.DictReader(f))
    for kode, daftar in CARI.items():
        folder = BASE / "foto_kandidat" / kode
        folder.mkdir(parents=True, exist_ok=True)
        (BASE / "static" / "foto" / kode).mkdir(parents=True, exist_ok=True)
        sudah = {r["judul"] for r in baris if r["kode"] == kode}
        n = len(sudah)
        try:
            for q in daftar:
                if n >= MAKS:
                    break
                try:
                    halaman = list(cari(q))
                except Dibatasi:
                    raise
                except Exception as e:
                    print(kode, "gagal mencari:", e); continue
                for h in halaman:
                    info = h.get("imageinfo", [{}])[0]
                    meta = info.get("extmetadata", {})
                    lisensi = bersih(meta, "LicenseShortName")
                    if (n >= MAKS or h["title"] in sudah
                            or info.get("mime") not in ("image/jpeg", "image/png")
                            or not lisensi.lower().startswith(("cc", "public domain"))):
                        continue
                    nama = f"{kode}_{n+1}" + (".png" if info["mime"] == "image/png" else ".jpg")
                    try:
                        (folder / nama).write_bytes(ambil(info.get("thumburl") or info["url"]))
                    except Dibatasi:
                        raise
                    except Exception as e:
                        print(kode, "gagal unduh:", e); continue
                    sudah.add(h["title"]); n += 1
                    baris.append(dict(zip(KOLOM, [kode, nama, h["title"],
                                 bersih(meta, "Artist") or "tidak disebutkan",
                                 lisensi, info.get("descriptionurl", "")])))
        except Dibatasi:
            simpan(baris)
            print("Server masih membatasi. Tunggu sekitar 1 jam, lalu jalankan lagi: hasil tersimpan.")
            return
        simpan(baris)
        print(kode, n, "foto")

if __name__ == "__main__":
    main()