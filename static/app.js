(function () {
  var KUNCI = "tanicabai.riwayat.v1";
  var MAKS = 100;

  function bacaRiwayat() {
    try {
      var data = JSON.parse(window.localStorage.getItem(KUNCI) || "[]");
      return Array.isArray(data) ? data : [];
    } catch (e) { return []; }
  }
  function tulisRiwayat(daftar) {
    try { window.localStorage.setItem(KUNCI, JSON.stringify(daftar.slice(0, MAKS))); return true; }
    catch (e) { return false; }
  }

  // ---- penghitung gejala pada halaman diagnosis
  var kartu = document.querySelectorAll(".gejala");
  var hitung = document.getElementById("jumlah-terisi");
  function perbarui() {
    var n = 0;
    kartu.forEach(function (k) {
      var s = k.querySelector("select");
      var isi = s && s.value !== "";
      k.classList.toggle("terisi", isi);
      if (isi) n++;
    });
    if (hitung) hitung.textContent = n;
  }
  kartu.forEach(function (k) {
    var s = k.querySelector("select");
    if (s) s.addEventListener("change", perbarui);
  });
  perbarui();

  // ---- simpan hasil ke riwayat (di browser pengguna)
  var tombolSimpan = document.getElementById("simpan-riwayat");
  var dataEl = document.getElementById("data-riwayat");
  var statusEl = document.getElementById("status-simpan");
  if (tombolSimpan && dataEl) {
    tombolSimpan.addEventListener("click", function () {
      var item;
      try { item = JSON.parse(dataEl.textContent); } catch (e) { return; }
      item.waktu = new Date().toISOString();
      var daftar = bacaRiwayat();
      daftar.unshift(item);
      if (tulisRiwayat(daftar)) {
        tombolSimpan.disabled = true;
        statusEl.textContent = "Tersimpan di riwayat browser ini.";
      } else {
        statusEl.textContent = "Riwayat tidak dapat disimpan karena penyimpanan browser dinonaktifkan.";
      }
    });
  }

  // ---- halaman riwayat
  var wadah = document.getElementById("riwayat-daftar");
  if (wadah) {
    var labels = {};
    try { labels = JSON.parse(wadah.getAttribute("data-labels") || "{}"); } catch (e) {}
    var kontrol = document.getElementById("kontrol-hapus");
    var cek = document.getElementById("konfirmasi-hapus");
    var hapus = document.getElementById("hapus-semua");

    function el(tag, kelas, teks) {
      var e = document.createElement(tag);
      if (kelas) e.className = kelas;
      if (teks !== undefined) e.textContent = teks;
      return e;
    }
    function persen(n) { return (Math.round(Number(n) * 100) / 100).toFixed(2).replace(".", ","); }
    function waktu(iso) {
      var d = new Date(iso);
      return isNaN(d) ? "" : d.toLocaleString("id-ID", { dateStyle: "medium", timeStyle: "short" });
    }
    function gambar() {
      var daftar = bacaRiwayat();
      wadah.textContent = "";
      kontrol.hidden = daftar.length === 0;
      if (!daftar.length) {
        wadah.appendChild(el("div", "kosong", "Belum ada riwayat. Lakukan analisis dan simpan hasil pengamatan."));
        return;
      }
      daftar.forEach(function (d) {
        var k = el("section", "kartu");
        k.appendChild(el("div", "kecil", waktu(d.waktu) + " \u00b7 basis pengetahuan v" + d.versi));
        k.appendChild(el("h3", "", labels[d.status] || d.status));
        k.appendChild(el("p", "", d.alasan || ""));
        (d.kandidat || []).forEach(function (h) {
          var t = h.nama + ": " + persen(h.persen) + "%" + (h.kode === d.utama ? " (indikasi awal)" : "");
          k.appendChild(el("p", "kecil", t));
        });
        k.appendChild(el("div", "kecil", "Gejala positif: " + ((d.gejala || []).join("; ") || "Tidak ada")));
        k.appendChild(el("div", "kecil", "Diperiksa dan tidak ada: " + ((d.tidak_ada || []).join("; ") || "Tidak ada")));
        k.appendChild(el("div", "kecil", "Belum diperiksa: " + (d.belum || 0) + " gejala."));
        wadah.appendChild(k);
      });
    }
    cek.addEventListener("change", function () { hapus.disabled = !cek.checked; });
    hapus.addEventListener("click", function () {
      if (!cek.checked) return;
      try { window.localStorage.removeItem(KUNCI); } catch (e) {}
      cek.checked = false; hapus.disabled = true;
      gambar();
    });
    gambar();
  }
})();
