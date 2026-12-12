"""Run from the project root: python -m unittest discover -s tests -p test_demo.py"""

import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

import demo


class DemoTests(unittest.TestCase):
    def test_inputs_before_and_after_edit(self):
        requests = demo.capture()
        inputs = {name: body["input"] for name, body in requests.items()}
        self.assertEqual(len({r["prompt_cache_key"] for r in requests.values()}), 1)
        self.assertEqual(inputs["A first"][0], inputs["B first"][0])
        self.assertNotEqual(inputs["A first"][1], inputs["B first"][1])
        self.assertEqual(inputs["B unchanged"], inputs["C fork of B"])
        self.assertEqual(inputs["C fork of B"][2]["role"], "assistant")
        self.assertIn("loaded your edited transcript.json", json.dumps(inputs["A edited"]))
        for name, body in requests.items():
            with self.subTest(name=name):
                text = json.dumps(body)
                self.assertIn("Last ferry: 18:40", text)
                self.assertEqual(text.count("Old ferry:"), 0 if name == "A edited" else 3)
        self.assertIn("C fork of B", demo.report(requests))

    def test_report_rejects_missing_edit_or_leaked_label(self):
        with patch.object(demo, "drop_old_rows"):
            requests = demo.capture()
        with self.assertRaisesRegex(AssertionError, "A edited"):
            demo.report(requests)
        requests["A first"]["input"][1]["content"][0]["text"] = demo.B
        with self.assertRaisesRegex(AssertionError, "A first"):
            demo.report(requests)

    def test_offline_and_isolated(self):
        with TemporaryDirectory() as home, patch.dict(os.environ, HOME=home, FREEHAND_HOME=home,
                                                       OPENAI_API_KEY="visitor-key"):
            path = Path(home) / "config.json"
            path.write_text("not valid JSON", encoding="utf-8")
            with (patch("socket.getaddrinfo", side_effect=AssertionError("DNS")),
                  patch("socket.create_connection", side_effect=AssertionError("network")),
                  patch("subprocess.Popen", side_effect=AssertionError("subprocess")),
                  patch("freehand.runtime.providers.api_key", side_effect=AssertionError("key lookup"))):
                demo.capture()
            self.assertEqual(os.environ["HOME"], home)
            self.assertEqual(os.environ["FREEHAND_HOME"], home)
            self.assertEqual(os.environ["OPENAI_API_KEY"], "visitor-key")
            self.assertEqual(list(Path(home).iterdir()), [path])
            self.assertEqual(path.read_text(encoding="utf-8"), "not valid JSON")
