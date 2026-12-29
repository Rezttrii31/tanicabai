"""Sistem pakar TaniCabai v2. Inferensi forward chaining dan CF positif.
Skor adalah dukungan aturan, BUKAN probabilitas. Tidak terkalibrasi.
"""
import json
import math
from pathlib import Path

KB_PATH = Path(__file__).parent / "data" / "knowledge.json"


def load_kb(path=KB_PATH):
    with open(path, encoding="utf-8") as f:
        return json.load(f)


def forward_chaining(initial_facts, rules):
    facts = set(initial_facts)
    trace = []
    putaran=0
    while True:
        putaran+=1
        # Setiap putaran menggunakan fakta sejak awal putaran (level inference).
        before = set(facts)
        for rule in rules:
            consequence = rule["then"]
            if set(rule["if"]) <= before and consequence not in facts:
                facts.add(consequence)
                trace.append({"id":rule["id"],"if":list(rule["if"]),
                              "then":consequence,"putaran":putaran})
        if facts == before:
            break
    return facts, trace


def _validate(input_user, kb):
    if not isinstance(input_user, dict):
        raise ValueError("Masukan harus berupa objek gejala.")
    if any(g not in kb["gejala"] for g in input_user):
        raise ValueError("Kode gejala tidak dikenal.")
    data = {g:input_user.get(g) for g in kb["gejala"]}
    for val in data.values():
        if val is None:
            continue
        if isinstance(val, bool) or not isinstance(val,(float,int)) or not math.isfinite(val) or not 0 <= val <= 1:
            raise ValueError("Keyakinan harus berupa angka 0–1 atau belum diperiksa.")
    return data


def _score(p,data,kb):
    detail = []
    best = {}
    for g, w in p["gejala"].items():
        u = data[g]
        if u is None or u <= 0:
            continue
        meta = p["bukti_bobot"][g]
        group = meta["kelompok"]
        contribution = w*u
        item={"kode":g,"gejala":kb["gejala"][g],"bobot":w,"cf_user":u,
              "kontribusi":contribution,"kelompok":group,"sumber":meta["sumber"],
              "alasan":meta["alasan"],"dipakai":False}
        detail.append(item)
        if group not in best or contribution > best[group]["kontribusi"]:
            best[group]=item
    cf=0.0
    for item in best.values():
        item["dipakai"]=True
        cf += item["kontribusi"]*(1-cf)
    return {"kode":p["kode"],"nama":p["nama"],"cf":cf,"persen":round(cf*100,2),
            "cocok":[x["gejala"] for x in detail],"rincian":detail,
            "jumlah_kelompok":len(best),"solusi":p["solusi"]}


def diagnosa(input_user,kb=None):
    kb=load_kb() if kb is None else kb
    data=_validate(input_user,kb)
    policy=kb["kebijakan"]
    initial={g for g,u in data.items() if u is not None and u>0}
    initial.update("Y_"+g for g in list(initial) if data[g]>=policy["minimal_keyakinan_pola"])
    facts, trace = forward_chaining(initial,kb["aturan"])
    candidates=[]
    for p in kb["penyakit"]:
        if "KANDIDAT_"+p["kode"] not in facts:
            continue
        c=_score(p,data,kb)
        if not c["rincian"]:
            continue
        c["pola_cukup"]="BUKTI_CUKUP_"+p["kode"] in facts
        candidates.append(c)
    candidates.sort(key=lambda c:(-c["cf"],c["kode"]))
    unknown=[g for g,u in data.items() if u is None]
    absent=[g for g,u in data.items() if u==0]
    status="tidak_teridentifikasi"; primary=None; focus=[]; gap=None
    reason="Belum ada bukti positif dalam basis pengetahuan. Tanaman belum tentu sehat."
    if candidates:
        top=candidates[0]
        if len(candidates)>1:
            gap=(top["cf"]-candidates[1]["cf"])*100
        qualified=[c for c in candidates if c["pola_cukup"] and c["cf"]>=policy["minimal_cf"]]
        close=[c for c in candidates if top["cf"]-c["cf"]<=policy["margin_cf"]+1e-12]
        wilt=[c for c in candidates if c["kode"] in ("P02","P03")]
        wilt_unresolved=(top["kode"] in ("P02","P03") and len(wilt)==2
                         and not any(c["pola_cukup"] for c in wilt))
        if len(qualified)>1:
            status="ambigu"; focus=[c["kode"] for c in qualified]
            reason="Lebih dari satu pola mendapat dukungan cukup. Kemungkinan kombinasi penyebab atau kesalahan pengamatan; belum dapat menetapkan satu penyakit."
        elif len(close)>1:
            status="ambigu"; focus=[c["kode"] for c in close]
            reason="Skor kandidat berdekatan atau sama. Perlu pemeriksaan gejala pembeda."
        elif wilt_unresolved:
            status="ambigu"; focus=[c["kode"] for c in wilt]
            reason="Pola layu tumpang tindih dan gejala pembeda belum cukup; selisih skor saja tidak menetapkan penyakit."
        elif top["cf"]<policy["minimal_cf"] or not top["pola_cukup"]:
            status="bukti_minim"; focus=[top["kode"]]
            reason="Bukti atau pola gejala pembeda belum cukup. Skor tertinggi tidak menetapkan diagnosis."
        else:
            status="indikasi"; primary=top["kode"]; focus=[primary]
            reason="Pola dan skor memenuhi aturan penyaringan prototipe. Ini indikasi awal, bukan diagnosis pasti."
    by_code={p["kode"]:p for p in kb["penyakit"]}
    suggested=[]
    for code in focus:
        for g in by_code[code]["gejala_pembeda"]:
            if g in unknown and g not in suggested:
                suggested.append(g)
    if not focus:
        suggested=unknown[:]
    # Hanya indikasi awal mendapat saran penanganan khusus; kandidat lainnya diberi pemeriksaan lanjutan.
    for c in candidates:
        if c["kode"] != primary:
            c["solusi"]=[]
    return {"versi":kb["versi"],"status":status,"utama":primary,"fokus":focus,
            "alasan":reason,"kandidat":candidates,"selisih_pp":round(gap,2) if gap is not None else None,
            "fakta":sorted(facts),"jejak":trace,"belum_diperiksa":unknown,"tidak_ada":absent,
            "saran_gejala":suggested,"input":data}
