import json
import re
import unittest
import app


class AppTests(unittest.TestCase):
    def setUp(self):
        self.app = app.create_app()
        self.app.config["TESTING"] = True
        self.client = self.app.test_client()

    def token(self):
        self.client.get("/")
        with self.client.session_transaction() as sess:
            return sess["csrf"]

    def post(self, route, data):
        return self.client.post(route, data={"csrf": self.token(), **data}, follow_redirects=True)

    def payload(self, response):
        m = re.search(rb'<script type="application/json" id="data-riwayat">(.*?)</script>', response.data, re.S)
        self.assertIsNotNone(m, "data riwayat tidak ada pada halaman hasil")
        return json.loads(m.group(1))

    def test_pages_render(self):
        for p in ["/", "/riwayat", "/pustaka"]:
            with self.subTest(p=p):
                self.assertEqual(self.client.get(p).status_code, 200)
        self.assertIn("Belum tahu".encode(), self.client.get("/").data)

    def test_ambiguous_result_has_no_specific_treatment_and_payload(self):
        response = self.post("/", {"G06": "0.8", "G11": "0.8", "G12": "0"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Diagnosis ambigu", response.data)
        self.assertIn(b"Layu Fusarium", response.data)
        self.assertIn(b"Layu Bakteri", response.data)
        self.assertNotIn(b"Penanganan khusus", response.data)
        self.assertIn(b"Simpan hasil ke riwayat", response.data)
        item = self.payload(response)
        self.assertEqual(item["status"], "ambigu")
        self.assertIsNone(item["utama"])
        self.assertEqual(len(item["tidak_ada"]), 1)
        self.assertEqual(len(item["gejala"]), 2)

    def test_clear_result_has_early_advice(self):
        response = self.post("/", {"G01": "0.8", "G03": "0.6"})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Indikasi awal", response.data)
        self.assertIn(b"Penanganan khusus", response.data)
        self.assertEqual(self.payload(response)["utama"], "P01")

    def test_invalid_values_and_unknown_codes_rejected(self):
        for data in ({"G01": "nan"}, {"G01": "1.1"}, {"G99": "0.8"}, {"G01": "0.3"}):
            with self.subTest(data=data):
                self.assertEqual(self.post("/", data).status_code, 400)

    def test_invalid_unicode_csrf_is_bad_request(self):
        self.token()
        self.assertEqual(self.client.post("/", data={"csrf": "\U0001F525", "G01": "0.8"}).status_code, 400)

    def test_empty_input_has_no_primary_and_nothing_to_save(self):
        response = self.post("/", {"G01": ""})
        self.assertEqual(response.status_code, 200)
        self.assertIn(b"Tidak teridentifikasi", response.data)
        self.assertNotIn(b"Penanganan khusus", response.data)
        self.assertNotIn(b"Simpan hasil ke riwayat", response.data)

    def test_history_is_browser_side_not_server_side(self):
        self.assertEqual(self.client.post("/simpan", data={"csrf": self.token()}).status_code, 404)
        self.assertEqual(self.client.post("/riwayat/hapus", data={"csrf": self.token()}).status_code, 404)
        page = self.client.get("/riwayat").data
        self.assertIn(b"riwayat-daftar", page)
        self.assertIn("hanya di browser perangkat ini".encode(), page)

    def test_security_headers(self):
        h = self.client.get("/").headers
        self.assertEqual(h["X-Content-Type-Options"], "nosniff")
        self.assertEqual(h["X-Frame-Options"], "DENY")
        self.assertIn("default-src 'self'", h["Content-Security-Policy"])
