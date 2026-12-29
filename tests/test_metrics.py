import unittest
import uji
class MetricTests(unittest.TestCase):
    def test_f1_zero_for_present_classes_with_false_negatives_and_false_positives(self):
        self.assertTrue(hasattr(uji,"metrics"))
        m = uji.metrics([("P01","P02"),("P02","P01")],["P01","P02"])
        self.assertEqual(m["per_kelas"]["P01"]["f1"],0.0)
        self.assertEqual(m["per_kelas"]["P02"]["f1"],0.0)
        self.assertEqual(m["akurasi"],0.0)
    def test_abstention_counted_for_coverage_and_not_as_correct(self):
        self.assertTrue(hasattr(uji,"metrics"))
        m = uji.metrics([("P01","P01"),("P02","ABSTAIN")],["P01","P02","ABSTAIN"])
        self.assertEqual(m["akurasi"],0.5)
        self.assertEqual(m["cakupan"],0.5)
        self.assertEqual(m["akurasi_selektif"],1.0)
        self.assertEqual(m["per_kelas"]["P02"]["recall"],0.0)
    def test_no_predictions_not_invented_precision(self):
        self.assertTrue(hasattr(uji,"metrics"))
        m = uji.metrics([("P01","ABSTAIN")],["P01","ABSTAIN"])
        self.assertIsNone(m["per_kelas"]["P01"]["precision"])
        self.assertEqual(m["per_kelas"]["P01"]["f1"],0.0)
        self.assertIsNone(m["akurasi_selektif"])
