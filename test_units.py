import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

from labreview import compare


class UnitTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "inputs"
        shutil.copytree(Path(__file__).parent / "examples", self.folder)
        self.rules = self.folder / "unit_rules.csv"

    def checks(self):
        return compare(self.folder, check_units=True)["unit_checks"]

    def append(self, row):
        with self.rules.open("a") as stream:
            stream.write(row + "\n")

    def test_empty_diff_still_finds_study_mismatch(self):
        shutil.copyfile(self.folder / "new.csv", self.folder / "old.csv")
        result = compare(self.folder, check_units=True)
        self.assertEqual(result["ledger"], [])
        west = next(r for r in result["unit_checks"]["items"] if r["site"] == "West")
        self.assertEqual((west["actual"], west["allowed"], west["result"]),
                         ("U1", ["U2"], "not_allowed"))

    def test_per_study_rules_and_coverage(self):
        checks = self.checks()
        self.assertEqual(checks["counts"], {"checked": 8, "review": 6, "matched": 2,
                                            "not_excluded": 0, "links_without_rules": 7})
        actual = {(r["site"], r["code"], r["project"]): r["result"]
                  for r in checks["items"]}
        self.assertEqual(actual["East", "001", "Atlas"], "matched")
        self.assertEqual(actual["East", "001", "Beacon"], "excluded")
        self.assertEqual(actual["East", "013", "Atlas"], "not_allowed")
        self.assertEqual(actual["East", "008", "Beacon"], "missing_unit")
        self.assertEqual(actual["East", "011", "Delta"], "missing_record")

    def test_approval_does_not_override_study_rule(self):
        result = compare(self.folder, check_units=True)
        checks = result.pop("unit_checks")
        self.assertEqual(result, compare(self.folder))
        self.assertEqual(next(r for r in checks["items"] if r["code"] == "002")["result"],
                         "not_allowed")

    def test_partial_absence_is_unknown(self):
        cfg = self.folder / "config.json"
        data = json.loads(cfg.read_text())
        data["new"]["complete"] = False
        cfg.write_text(json.dumps(data))
        item = next(r for r in self.checks()["items"] if r["code"] == "011")
        self.assertEqual(item["result"], "unknown_record")
        self.assertIsNone(item["actual"])

    def test_conflict_even_if_actual_matches_another_allowed_value(self):
        self.append("East,result,001,A,Atlas,exclude,U1")
        self.assertEqual(self.checks()["items"][0]["result"], "conflict")

    def test_unknown_and_exclusion_only(self):
        path = self.folder / "new.csv"
        initial = path.read_text()
        for value, expected in (("unknown", "unknown_unit"), (" ", "missing_unit"),
                                ("U3", "not_excluded"), (" U2", "unknown_unit")):
            with self.subTest(value=value):
                path.write_text(initial.replace(",U2,", f",{value},", 1))
                self.assertEqual(self.checks()["items"][1]["result"], expected)

    def test_invalid_rules(self):
        initial = self.rules.read_text()
        for row in ("East,result,001,A,Atlas,allow,U1",
                    "East,result,001,A,Atlas,allow,unknown",
                    "East,result,001,A,Atlas,ignore,U3",
                    "East,result,001,A,Ghost,allow,U1"):
            with self.subTest(row=row):
                self.rules.write_text(initial)
                self.append(row)
                with self.assertRaises(ValueError):
                    self.checks()

    def test_order_independence(self):
        expected = self.checks()
        header, *rows = self.rules.read_text().splitlines()
        self.rules.write_text("\n".join([header, *reversed(rows)]))
        self.assertEqual(self.checks(), expected)

    def test_cli_requires_rules_only_when_requested(self):
        cmd = [sys.executable, str(Path(__file__).with_name("labreview.py")), str(self.folder)]
        self.assertIn("unit_checks", json.loads(subprocess.check_output(cmd + ["--check-units"])))
        self.rules.unlink()
        self.assertNotIn("unit_checks", json.loads(subprocess.check_output(cmd)))
        failed = subprocess.run(cmd + ["--check-units"], capture_output=True)
        self.assertEqual(failed.returncode, 2)
        self.assertIn(b"unit_rules.csv", failed.stderr)
        self.assertEqual(failed.stdout, b"")
