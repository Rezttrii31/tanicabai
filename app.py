"""Aplikasi Flask TaniCabai. Riwayat analisis disimpan di browser pengguna (localStorage), bukan di server."""
import csv
import hmac
import os
import secrets
from pathlib import Path

from flask import Flask, abort, render_template, request, session, url_for

from engine import diagnosa, load_kb

BASE=Path(__file__).parent
LABELS={"indikasi":"Indikasi awal","ambigu":"Diagnosis ambigu",
        "bukti_minim":"Bukti belum cukup","tidak_teridentifikasi":"Tidak teridentifikasi"}


def create_app(database=None):  # parameter dipertahankan agar kompatibel; tidak dipakai
    app=Flask(__name__)
    app.config.update(SECRET_KEY=os.environ.get("TANICABAI_SECRET") or secrets.token_hex(32),
                      SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax",
                      SESSION_COOKIE_SECURE=bool(os.environ.get("RENDER")),
                      MAX_CONTENT_LENGTH=64*1024)
    @app.after_request
    def security_headers(response):
        response.headers.setdefault("X-Content-Type-Options","nosniff")
        response.headers.setdefault("X-Frame-Options","DENY")
        response.headers.setdefault("Referrer-Policy","same-origin")
        response.headers.setdefault("Content-Security-Policy",
            "default-src 'self'; img-src 'self' data:; style-src 'self' 'unsafe-inline'; "
            "base-uri 'none'; form-action 'self'; frame-ancestors 'none'")
        return response

    def csrf_token():
        if "csrf" not in session:
            session["csrf"]=secrets.token_urlsafe(32)
        return session["csrf"]

    def verify_csrf():
        provided=request.form.get("csrf","")
        expected=session.get("csrf","")
        if not expected or not hmac.compare_digest(provided.encode("utf-8"),expected.encode("utf-8")):
            abort(400,description="Token formulir tidak valid. Muat ulang halaman.")

    def read_input(kb):
        verify_csrf()
        if set(request.form)-set(kb["gejala"])-{"csrf"}:
            abort(400,description="Kode gejala tidak dikenal.")
        data={}
        allowed={float(s["nilai"]) for s in kb["skala"] if s["nilai"] is not None}
        for g in kb["gejala"]:
            values=request.form.getlist(g)
            if len(values)>1:
                abort(400,description="Input gejala duplikat.")
            raw=values[0] if values else ""
            if raw=="":
                data[g]=None
                continue
            try:
                val=float(raw)
            except ValueError:
                abort(400,description="Nilai keyakinan tidak valid.")
            if val not in allowed:
                abort(400,description="Gunakan pilihan keyakinan yang tersedia.")
            data[g]=val
        return data

    @app.context_processor
    def context_vars():
        return {"csrf":csrf_token,"labels":LABELS}

    @app.template_global()
    def foto(kode):
        """Hanya foto yang sudah dipilih manual di static/foto/<kode>/."""
        kredit={}
        for nama in ("sumber_foto.csv","sumber_manual.csv"):
            daftar=Path(app.static_folder)/nama
            if daftar.exists():
                with open(daftar,encoding="utf-8-sig") as f:
                    kredit.update({r["file"]:r for r in csv.DictReader(f)})
        folder=Path(app.static_folder)/"foto"/kode
        return [(url_for("static",filename=f"foto/{kode}/{p.name}"),kredit.get(p.name))
                for p in sorted(folder.glob("*")) if p.suffix.lower() in (".jpg",".jpeg",".png")]

    @app.route("/",methods=["GET","POST"])
    def index():
        kb=load_kb()
        result=None; selected={}; item=None
        if request.method=="POST":
            selected=read_input(kb)
            result=diagnosa(selected,kb)
            active=[kb["gejala"].get(g,g) for g,v in selected.items() if v is not None and v>0]
            absent=[kb["gejala"].get(g,g) for g,v in selected.items() if v==0]
            if active or absent:  # hanya hasil dengan pengamatan yang dapat disimpan ke riwayat browser
                item={"versi":result["versi"],"status":result["status"],"alasan":result["alasan"],
                      "utama":result["utama"],
                      "kandidat":[{"kode":h["kode"],"nama":h["nama"],"persen":h["persen"]} for h in result["kandidat"]],
                      "belum":len(result["belum_diperiksa"]),"gejala":active,"tidak_ada":absent}
        return render_template("index.html",kb=kb,hasil=result,dipilih=selected,item=item)

    @app.get("/riwayat")
    def riwayat():
        return render_template("riwayat.html")

    @app.get("/pustaka")
    def pustaka():
        return render_template("pustaka.html",kb=load_kb())

    @app.errorhandler(400)
    def bad_request(error):
        return render_template("error.html",pesan=error.description),400
    return app


app=create_app()

if __name__=="__main__":
    app.run(host="127.0.0.1",port=5000,debug=False)
