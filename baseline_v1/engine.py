"""Mesin inferensi: forward chaining + certainty factor."""
import json
from pathlib import Path

KB_PATH = Path(__file__).parent / "data" / "knowledge.json"


def load_kb():
    with open(KB_PATH, encoding="utf-8") as f:
        return json.load(f)


def diagnosa(input_user, kb=None):
    """input_user: {kode_gejala: CF_pengguna (0-1)}.
    Forward chaining: fakta (gejala) -> cocokkan aturan -> kesimpulan (penyakit).
    CF gejala  = CF pakar x CF pengguna
    CF gabung  = CF1 + CF2 x (1 - CF1)
    """
    kb = kb or load_kb()
    hasil = []
    for p in kb["penyakit"]:
        cf_total, cocok = 0.0, []
        for g, cf_pakar in p["gejala"].items():
            cf_user = input_user.get(g, 0)
            if cf_user > 0:  # fakta cocok dengan aturan
                cf = cf_pakar * cf_user
                cf_total = cf_total + cf * (1 - cf_total)
                cocok.append(g)
        if cocok:
            hasil.append({
                "kode": p["kode"], "nama": p["nama"],
                "persen": round(cf_total * 100, 2),
                "cocok": [kb["gejala"][g] for g in cocok],
                "solusi": p["solusi"],
            })
    return sorted(hasil, key=lambda x: -x["persen"])


if __name__ == "__main__":
    # Kasus uji dari laporan (bagian 6.4)
    kasus = [
        {"G01": 0.8, "G02": 0.6},
        {"G05": 0.8, "G06": 0.6, "G12": 1.0},
        {"G04": 0.4, "G07": 1.0, "G08": 0.8},
        {"G09": 0.8, "G10": 0.6},
    ]
    for i, k in enumerate(kasus, 1):
        print(i, [(h["nama"], h["persen"]) for h in diagnosa(k)])
