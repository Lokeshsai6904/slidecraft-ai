import json
import sys
import unittest
from io import BytesIO
from pathlib import Path
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from app import app


class StudioTests(unittest.TestCase):
    def setUp(self):
        self.client = app.test_client()
        self.brief = dict(topic="My talk", audience="Students", count=3, mode="demo",
                          theme="Swiss Modern", tone="Academic")

    def generate(self, **changes):
        return self.client.post("/api/generate", json=self.brief | changes)

    def test_dashboard_and_assets(self):
        self.assertIn(b"Generate presentation", self.client.get("/").data)
        for asset in ["studio.css", "studio.js"]:
            with self.client.get("/static/" + asset) as response:
                self.assertEqual(response.status_code, 200)

    def test_demo_and_offline_html(self):
        for count in [1, 5, 10]:
            deck = self.generate(count=count).json
            self.assertEqual(len(deck["slides"]), count)
            deck["slides"][0]["content"] = "<script>alert(1)</script>"
            html = self.client.post("/api/render", json=deck).data
            self.assertIn(b"&lt;script&gt;", html)
            self.assertNotIn(b"src=", html)
            self.assertEqual(html.count(b"<section "), count)

    def test_invalid_input(self):
        for changes in [dict(count=True), dict(count=11), dict(topic=" "), dict(theme="invalid")]:
            self.assertEqual(self.generate(**changes).status_code, 400)

    def test_invalid_import(self):
        deck = self.generate().json
        deck["slides"][0]["bullets"] = ["too many"] * 5
        self.assertEqual(self.client.post("/api/render", json=deck).status_code, 400)

    @patch.dict("os.environ", {"OPENAI_API_KEY": ""})
    def test_missing_key(self):
        self.assertEqual(self.generate(mode="ai").status_code, 502)

    @patch.dict("os.environ", {"OPENAI_API_KEY": "test-only"})
    @patch("ai_service.urlopen")
    def test_provider(self, send):
        slides = self.generate().json["slides"]
        message = {"content": json.dumps({"slides": slides})}
        send.return_value = BytesIO(json.dumps({"choices": [{"message": message}]}).encode())
        self.assertEqual(self.generate(mode="ai").json["slides"], slides)
        for content in ["plain text", '{"slides":[]}', '{"slides":[null,null,null]}']:
            envelope = {"choices": [{"message": {"content": content}}]}
            send.return_value = BytesIO(json.dumps(envelope).encode())
            self.assertEqual(self.generate(mode="ai").status_code, 502)
        send.return_value = BytesIO(b"{}")
        self.assertEqual(self.generate(mode="ai").status_code, 502)
        send.side_effect = TimeoutError()
        self.assertEqual(self.generate(mode="ai").status_code, 502)
