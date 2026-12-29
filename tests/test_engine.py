import math
import unittest
from copy import deepcopy
import engine

class EngineTests(unittest.TestCase):
    def setUp(self):
        self.kb = engine.load_kb()

    def result(self, data):
        result = engine.diagnosa(data, self.kb)
        self.assertIsInstance(result, dict, "Diagnosis must include evidence and status")
        return result

    def test_forward_chaining_reaches_fixed_point_with_reverse_order_and_cycle(self):
        self.assertTrue(hasattr(engine, "forward_chaining"))
        rules = [{"id":"R3","if":["B","C"],"then":"D"},
                 {"id":"R2","if":["A"],"then":"B"},
                 {"id":"R4","if":["D"],"then":"A"}]
        facts, trace = engine.forward_chaining({"A","C"}, rules)
        self.assertEqual(facts, {"A","B","C","D"})
        self.assertEqual([t["id"] for t in trace], ["R2","R3"])

    def test_manual_cf_and_correlated_symptoms_not_counted_twice(self):
        r = self.result({"G01":0.8,"G02":0.6,"G03":0.6})
        # Group lesion max(0.8*0.8,0.7*0.6)=0.64; dry fruit=0.36.
        # 0.64+0.36*(1-0.64)=0.7696.
        self.assertAlmostEqual(r["kandidat"][0]["persen"],76.96)
        self.assertEqual(r["kandidat"][0]["kode"],"P01")
        self.assertEqual(r["status"],"indikasi")
        self.assertEqual(r["utama"],"P01")
        self.assertEqual(sum(x["dipakai"] for x in r["kandidat"][0]["rincian"]),2)

    def test_trace_contains_intermediate_and_candidate(self):
        r=self.result({"G01":0.8,"G03":0.6})
        self.assertIn("POLA_BUAH_BERCAK",r["fakta"])
        self.assertTrue(any(x["then"]=="KANDIDAT_P01" for x in r["jejak"]))
        self.assertTrue(any("POLA_BUAH_BERCAK" in x["if"] for x in r["jejak"]))

    def test_exact_tie_no_arbitrary_winner_or_treatment(self):
        r=self.result({"G06":0.8,"G11":0.8})
        self.assertEqual(r["status"],"ambigu")
        self.assertIsNone(r["utama"])
        self.assertEqual(set(r["fokus"]),{"P02","P03"})
        self.assertAlmostEqual(r["kandidat"][0]["persen"],68.8)
        self.assertEqual(r["kandidat"][0]["persen"],r["kandidat"][1]["persen"])
        self.assertIn("G12",r["saran_gejala"])

    def test_sudden_wilt_and_brown_stem_without_discriminator_still_ambigu(self):
        r=self.result({"G05":0.8,"G06":0.8})
        self.assertEqual(r["status"],"ambigu")
        self.assertIsNone(r["utama"])

    def test_bacterial_ooze_can_support_bacterial_wilt(self):
        r=self.result({"G05":0.8,"G06":0.6,"G12":1})
        self.assertEqual(r["status"],"indikasi")
        self.assertEqual(r["utama"],"P03")

    def test_gradual_wilt_with_brown_stem_supports_fusarium(self):
        r=self.result({"G15":0.8,"G04":0.6,"G06":0.8})
        self.assertEqual(r["status"],"indikasi")
        self.assertEqual(r["utama"],"P02")

    def test_single_nonspecific_sign_not_diagnosed(self):
        r=self.result({"G04":0.8})
        self.assertEqual(r["status"],"bukti_minim")
        self.assertIsNone(r["utama"])

    def test_correlated_leaf_shape_only_not_enough_for_virus(self):
        r=self.result({"G07":0.8,"G14":0.8})
        self.assertEqual(r["status"],"bukti_minim")
        self.assertIsNone(r["utama"])

    def test_two_distinct_strong_patterns_flag_possible_multiple_causes(self):
        r=self.result({"G01":1,"G03":1,"G07":1,"G13":1,"G08":0.8})
        self.assertEqual(r["status"],"ambigu")
        self.assertEqual(set(r["fokus"]),{"P01","P04"})
        self.assertIsNone(r["utama"])

    def test_none_vs_absent_are_separate(self):
        unknown=self.result({})
        absent=self.result({g:0 for g in self.kb["gejala"]})
        self.assertEqual(unknown["status"],"tidak_teridentifikasi")
        self.assertEqual(absent["status"],"tidak_teridentifikasi")
        self.assertEqual(len(unknown["belum_diperiksa"]),len(self.kb["gejala"]))
        self.assertEqual(absent["belum_diperiksa"],[])
        self.assertEqual(len(absent["tidak_ada"]),len(self.kb["gejala"]))

    def test_explicit_absence_not_reasked(self):
        r=self.result({"G06":0.8,"G11":0.8,"G12":0})
        self.assertNotIn("G12",r["saran_gejala"])

    def test_invalid_values_rejected(self):
        for v in (-0.1,1.01,float("nan"),float("inf"),True,"0.8"):
            with self.subTest(v=v):
                with self.assertRaises(ValueError):
                    engine.diagnosa({"G01":v},self.kb)
        with self.assertRaises(ValueError):
            engine.diagnosa({"G99":0.8},self.kb)

    def test_all_weights_have_auditable_sources(self):
        for p in self.kb["penyakit"]:
            self.assertEqual(set(p["gejala"]),set(p["bukti_bobot"]))
            for proof in p["bukti_bobot"].values():
                self.assertTrue(proof["sumber"])
                self.assertTrue(proof["alasan"])
                self.assertTrue(all(s in self.kb["referensi"] for s in proof["sumber"]))

    def test_root_rot_is_shared_not_fusarium_only(self):
        r=self.result({"G11":0.8})
        self.assertEqual({x["kode"] for x in r["kandidat"]},{"P02","P03"})
        self.assertIsNone(r["utama"])

    def test_order_invariance(self):
        a=self.result({"G01":0.8,"G03":0.6,"G02":0.6})
        b=self.result({"G02":0.6,"G03":0.6,"G01":0.8})
        self.assertEqual(a["kandidat"],b["kandidat"])
        
if __name__=="__main__":
    unittest.main()
