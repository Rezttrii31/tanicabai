"""Evaluasi skenario sintetis, regresi, dan sensitivitas.
python uji.py   -> hasil/{hasil_uji.csv, ringkasan.json, sensitivitas.csv}
python uji.py --cf -> asal pembobotan dan pembanding numerik
"""
import argparse
import csv
import json
from collections import Counter
from copy import deepcopy
from pathlib import Path

from engine import diagnosa,load_kb

BASE=Path(__file__).parent
OUT=BASE/"hasil"
ABSTAIN="ABSTAIN"


def metrics(pairs,labels):
    """Hitung metrik klasifikasi, termasuk abstain sebagai hasil salah jika acuan penyakit.
    Undefined precision/recall -> None; F1 0 jika 2TP+FP+FN>0 tetapi TP=0.
    """
    cm={a:{b:0 for b in labels} for a in labels}
    for a,b in pairs:
        cm[a][b]+=1
    total=len(pairs)
    hit=sum(a==b for a,b in pairs)
    accepted=[(a,b) for a,b in pairs if b!=ABSTAIN]
    per={}
    for c in labels:
        tp=cm[c][c]
        fp=sum(cm[a][c] for a in labels if a!=c)
        fn=sum(cm[c][b] for b in labels if b!=c)
        div=2*tp+fp+fn
        per[c]={"tp":tp,"fp":fp,"fn":fn,"n":tp+fn,
                "precision":tp/(tp+fp) if tp+fp else None,
                "recall":tp/(tp+fn) if tp+fn else None,
                "f1":2*tp/div if div else None}
    return {"n":total,"benar":hit,"akurasi":hit/total if total else None,
            "cakupan":len(accepted)/total if total else None,
            "ditetapkan":len(accepted),"abstain":total-len(accepted),
            "akurasi_selektif":sum(a==b for a,b in accepted)/len(accepted) if accepted else None,
            "confusion_matrix":cm,"per_kelas":per}


def _read(name):
    with open(BASE/"data"/name,encoding="utf-8") as f:
        return json.load(f)


def _predictions(r):
    raw=r["kandidat"][0]["kode"] if r["kandidat"] else "-"
    # "-" only if no candidate; refusal to select is a distinct ABSTAIN class.
    final=r["utama"] or ("-" if r["status"]=="tidak_teridentifikasi" else ABSTAIN)
    # Top-1 is purely a rank even when tied; separate tie reporting.
    return raw,final


def _evaluate(cases,kb):
    rows=[]
    for c in cases:
        r=diagnosa(c["input"],kb)
        raw,final=_predictions(r)
        expected=c.get("status_diharapkan")
        status_ok=r["status"]==expected if expected is not None else None
        primary_expected=c.get("acuan")
        contract=(status_ok and (r["utama"]==(primary_expected if primary_expected not in (None,"-") else None))) if expected is not None else None
        rows.append({"id":c["id"],"kategori":c["kategori"],"input":json.dumps(c["input"],ensure_ascii=False),
                     "acuan":c.get("acuan"),"status_diharapkan":expected,"status":r["status"],
                     "top1_mentah":raw,"prediksi_akhir":final,
                     "kandidat":"; ".join(f"{x['kode']} {x['persen']:.2f}%" for x in r["kandidat"]),
                     "selisih_pp":r["selisih_pp"],"kontrak_sesuai":contract,"dasar":c.get("dasar",""),
                     "sumber":"; ".join(c.get("sumber",[])),"alasan_sistem":r["alasan"]})
    return rows


def _summary(rows,labels):
    known=[r for r in rows if r["acuan"] is not None]
    disease=[r for r in known if r["acuan"]!="-"]
    def met(selected,key):
        return metrics([(r["acuan"],r[key]) for r in selected],labels)
    return {"n_skenario":len(rows),"status":dict(Counter(r["status"] for r in rows)),
            "top1_mentah":met(known,"top1_mentah"),
            "keputusan_akhir":met(known,"prediksi_akhir"),
            "keputusan_penyakit_saja":met(disease,"prediksi_akhir"),
            "seri_mentah":sum(r["selisih_pp"]==0 for r in rows),
            "kontrak_n":sum(r["kontrak_sesuai"] is not None for r in rows),
            "kontrak_sesuai":sum(r["kontrak_sesuai"] is True for r in rows)}


def _sensitive(cases,kb,baseline):
    variants=[]
    # Perubahan satu per satu ±0,1; selain itu satu profil angka pembanding artikel.
    for p in kb["penyakit"]:
        for g,w in p["gejala"].items():
            for delta in (-.1,.1):
                other=deepcopy(kb)
                pp=next(x for x in other["penyakit"] if x["kode"]==p["kode"])
                pp["gejala"][g]=round(max(0,min(1,w+delta)),2)
                variants.append((f"{p['kode']}/{g} {delta:+.1f}",other))
    alt=deepcopy(kb)
    n=0
    for p in alt["penyakit"]:
        for g,proof in p["bukti_bobot"].items():
            if proof["pembanding"] is not None:
                p["gejala"][g]=proof["pembanding"]["nilai"]
                n+=1
    variants.append((f"Profil J24 ({n} padanan, tidak tervalidasi)",alt))
    for threshold in (.5,.7):
        other=deepcopy(kb); other["kebijakan"]["minimal_cf"]=threshold
        variants.append((f"Ambang CF {threshold:.2f}",other))
    for margin in (.05,.15):
        other=deepcopy(kb); other["kebijakan"]["margin_cf"]=margin
        variants.append((f"Margin {margin:.2f}",other))
    output=[]
    for name,other in variants:
        rows=_evaluate(cases,other)
        output.append({"varian":name,"n":len(rows),
                       "perubahan_top1":sum(a["top1_mentah"]!=b["top1_mentah"] for a,b in zip(baseline,rows)),
                       "perubahan_status":sum(a["status"]!=b["status"] for a,b in zip(baseline,rows)),
                       "perubahan_keputusan":sum(a["prediksi_akhir"]!=b["prediksi_akhir"] for a,b in zip(baseline,rows)),
                       "id_status_berubah":",".join(str(b["id"]) for a,b in zip(baseline,rows) if a["status"]!=b["status"]),
                       "id_keputusan_berubah":",".join(str(b["id"]) for a,b in zip(baseline,rows) if a["prediksi_akhir"]!=b["prediksi_akhir"]),
                       "kontrak_tambahan_sesuai":sum(r["kontrak_sesuai"] is True for r in rows)})
    return output


def _write_csv(path,rows):
    with open(path,"w",encoding="utf-8-sig",newline="") as f:
        writer=csv.DictWriter(f,fieldnames=list(rows[0]))
        writer.writeheader(); writer.writerows(rows)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cf",action="store_true")
    args=parser.parse_args()
    kb=load_kb()
    if args.cf:
        for p in kb["penyakit"]:
            print(p["kode"],p["nama"])
            for g,w in p["gejala"].items():
                m=p["bukti_bobot"][g]
                print(f"  {g}: {w} [{m['kelompok']}] sumber {', '.join(m['sumber'])}: {m['alasan']}")
                if m["pembanding"]: print("    Pembanding:",m["pembanding"])
        return
    old=_read("kasus_uji_asli.json")
    base=[{**c,"kategori":"regresi asli"} for c in old["kasus"]]
    additional=_read("kasus_uji_tambahan.json")["kasus"]
    cases=base+additional
    assert len({c["id"] for c in cases})==len(cases)
    labels=[p["kode"] for p in kb["penyakit"]]+["-",ABSTAIN]
    rows=_evaluate(cases,kb)
    difficult=[{"id":f"S{i}","kategori":"kasus sulit asli","input":s["input"],"acuan":None,"dasar":s["catatan"]} for i,s in enumerate(old["kasus_sulit"],1)]
    difficult_rows=_evaluate(difficult,kb)
    sensitivity=_sensitive(cases,kb,rows)
    result={"catatan":"Skenario sintetis; raw top-1 tidak menyatakan diagnosis. Keputusan akhir menggunakan abstain bila bukti tidak cukup/ambigu. Acuan null hanya dinilai dengan kontrak perilaku; tidak dimasukkan ke akurasi penyakit.",
            "regresi_asli":_summary(rows[:len(base)],labels),
            "tambahan":_summary(rows[len(base):],labels),
            "gabungan":_summary(rows,labels),
            "kasus_sulit_asli":difficult_rows,
            "sensitivitas":{"n_varian":len(sensitivity),
                            "maks_perubahan_status":max(s["perubahan_status"] for s in sensitivity),
                            "maks_perubahan_keputusan":max(s["perubahan_keputusan"] for s in sensitivity)}}
    OUT.mkdir(exist_ok=True)
    _write_csv(OUT/"hasil_uji.csv",rows+difficult_rows)
    _write_csv(OUT/"sensitivitas.csv",sensitivity)
    (OUT/"ringkasan.json").write_text(json.dumps(result,ensure_ascii=False,indent=2)+"\n",encoding="utf-8")
    for name in ("regresi_asli","tambahan","gabungan"):
        x=result[name]
        print(name.upper(),f"{x['n_skenario']} skenario", x["status"])
        for met in ("top1_mentah","keputusan_akhir","keputusan_penyakit_saja"):
            m=x[met]
            def fmt(v): return "N/A" if v is None else f"{v*100:.2f}%"
            print(f"  {met}: benar {m['benar']}/{m['n']}, akurasi {fmt(m['akurasi'])}; cakupan {fmt(m['cakupan'])}; akurasi selektif {fmt(m['akurasi_selektif'])}")
        if x["kontrak_n"]: print(f"  Kontrak perilaku: {x['kontrak_sesuai']}/{x['kontrak_n']}")
    print("KASUS SULIT ASLI:")
    for r in difficult_rows: print(f"  {r['id']}: {r['status']}; {r['kandidat']}; keputusan {r['prediksi_akhir']}")
    print("SENSITIVITAS:",result["sensitivitas"])
    print("CSV dan JSON tersimpan di hasil/")
    return 0 if result["tambahan"]["kontrak_sesuai"]==result["tambahan"]["kontrak_n"] else 1

if __name__=="__main__":
    raise SystemExit(main())
