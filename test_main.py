import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent
DEMO = json.loads((ROOT / "demo.json").read_text())

class ReceiptTests(unittest.TestCase):
    def invoke(self, raw):
        with tempfile.TemporaryDirectory() as tmp:
            f = Path(tmp) / "case.json"
            f.write_text(raw, encoding="utf-8")
            return subprocess.run([sys.executable, str(ROOT / "main.py"), str(f)],
                                  capture_output=True, text=True, timeout=5)

    def run_case(self, data, code):
        result = self.invoke(json.dumps(data))
        self.assertEqual(result.returncode, code, result.stderr)
        return json.loads(result.stdout)

    def test_demo(self):
        r = self.run_case(DEMO, 1)
        self.assertEqual((r["ready"], r["held"]), (1, 4))
        rows = {x["id"]: x["evidence"] for x in r["sessions"]}
        self.assertEqual(rows["wrong-note"]["unsaved_text"], "UNBOUND")
        self.assertEqual(rows["draft-lost"]["unsaved_text"], "DIFFERENT")
        self.assertEqual(rows["boot-only"]["file_id"], "MISSING")
        self.assertEqual(rows["no-boot"]["desktop_id"], "NOT_CHECKED")
        self.assertNotIn("Pack the blue map.", json.dumps(r))

    def test_all_ready_empty_draft_is_evidence(self):
        x = copy.deepcopy(DEMO)
        x["sessions"] = x["sessions"][:1]
        x["expected"]["unsaved_text"] = ""
        x["sessions"][0]["observed"]["unsaved_text"] = ""
        self.assertEqual(self.run_case(x, 0)["ready"], 1)

    def test_wrong_desktop_unbinds_downstream(self):
        x = copy.deepcopy(DEMO)
        x["sessions"][0]["observed"]["desktop_id"] = "other"
        r = self.run_case(x, 1)["sessions"][0]["evidence"]
        self.assertEqual(r, {"desktop_id":"DIFFERENT","file_id":"UNBOUND","unsaved_text":"UNBOUND"})

    def test_null_is_missing(self):
        x = copy.deepcopy(DEMO)
        x["sessions"][0]["observed"]["unsaved_text"] = None
        self.assertEqual(self.run_case(x, 1)["sessions"][0]["evidence"]["unsaved_text"], "MISSING")

    def test_reject_malformed_variants(self):
        for raw in ('{', '[]', 'null', '{"expected":NaN}', '{"nested":{"x":1,"x":2}}',
                    '[' * 1200 + '0' + ']' * 1200):
            with self.subTest(raw=raw[:30]):
                p = self.invoke(raw)
                self.assertEqual(p.returncode, 2)
                self.assertFalse(p.stdout)
                self.assertNotIn("Traceback", p.stderr)

    def test_duplicate_session_rejected(self):
        x = copy.deepcopy(DEMO)
        x["sessions"].append(x["sessions"][0])
        self.assertEqual(self.invoke(json.dumps(x)).returncode, 2)

    def test_impossible_boot_observation_rejected(self):
        x = copy.deepcopy(DEMO)
        x["sessions"][0]["booted"] = False
        self.assertEqual(self.invoke(json.dumps(x)).returncode, 2)

    def test_numeric_booted_rejected(self):
        x = copy.deepcopy(DEMO)
        x["sessions"][0]["booted"] = 1
        self.assertEqual(self.invoke(json.dumps(x)).returncode, 2)

if __name__ == "__main__":
    unittest.main()
