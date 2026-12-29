import json
import unittest
from pathlib import Path
from engine import diagnosa, load_kb
BASE=Path(__file__).resolve().parents[1]
class ScenarioTests(unittest.TestCase):
    def test_expected_behavior_of_additional_scenarios(self):
        data=json.loads((BASE/"data/kasus_uji_tambahan.json").read_text())
        kb=load_kb()
        for case in data["kasus"]:
            with self.subTest(id=case["id"]):
                r=diagnosa(case["input"],kb)
                self.assertEqual(r["status"],case["status_diharapkan"])
                self.assertEqual(r["utama"],case["acuan"] if case["acuan"] not in (None,"-") else None)
