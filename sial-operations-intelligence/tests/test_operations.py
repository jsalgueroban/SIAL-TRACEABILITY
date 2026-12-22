from pathlib import Path
from datetime import date
from tempfile import TemporaryDirectory
import json
import sys
import subprocess
import unittest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from operations import load_cut
from standard import document
from render import publish


class WebReport(unittest.TestCase):
    def setUp(self):
        self.folder = TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.output = Path(self.folder.name)
        self.path = self.output / "input.json"
        self.example = ROOT / "references/demo.json"
        self.report = json.loads(self.example.read_text("utf8"))
        self.day = date.fromisoformat(self.report["day"])

    def test_accept_example(self):
        self.assertEqual(load_cut(self.example, self.day), self.report)

    def test_reject_inconsistent_input(self):
        for key, value in [("company", "Otra"), ("source", "Otra"), ("day", "2025-01-08"),
                           ("equipment_verified", "false"), ("trips_verified", 1),
                           ("pallets_verified", None), ("source_note", ""), ("unique", -1)]:
            with self.subTest(key=key):
                self.path.write_text(json.dumps({**self.report, key:value}), "utf8")
                with self.assertRaises(ValueError):
                    load_cut(self.path, self.day)

    def test_only_web_input(self):
        for arguments in [[], ["--other", "x", "--web-cut", str(self.example)]]:
            result = subprocess.run([sys.executable, "-B", str(ROOT/"scripts/operations.py"),
                                     str(self.day), str(self.output), *arguments],
                                    cwd=self.output, capture_output=True)
            self.assertEqual(result.returncode, 2)

    def test_no_overwrite(self):
        (self.output / str(self.day) / "20260108-140000-000000").mkdir(parents=True)
        with self.assertRaises(FileExistsError):
            publish(self.report, self.output)

    def test_partial_pallets(self):
        self.report["pallets_verified"] = False
        view = document(self.report)[0]
        self.assertIn("Total sin verificar", view)
        self.assertIn("Subtotal visible", view)

    def test_escape(self):
        self.report["lead"] = "<script>bad()</script>"
        for view in document(self.report):
            self.assertNotIn("<script>bad()", view)

    def test_same_day_only(self):
        previous = dict(self.report, cut="2026-01-08T13:00-05:00")
        self.assertIn("+0 pallets desde", document(self.report, previous)[0])
        with self.assertRaises(ValueError):
            document(self.report, self.report)
        with self.assertRaises(ValueError):
            document(self.report, dict(previous, company="Otra"))

    def test_event_must_match_trip(self):
        self.report["units"] = [dict(id="U",trip="404",cross=False,exported=False)]
        with self.assertRaises(ValueError):
            document(self.report)

    def test_demo_evidence(self):
        self.report["trips"][0]["vehicle_events"]["7"]["at"]="2026-01-07T10:20-05:00"
        with self.assertRaises(ValueError):
            document(self.report)
