import json
from pathlib import Path
import shutil
import tempfile
import unittest

from labreview import compare


class CatalogTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.folder = Path(tmp.name) / "inputs"
        shutil.copytree(Path(__file__).parent / "examples", self.folder)

    def change(self, name, old, new):
        path = self.folder / name
        text = path.read_text()
        self.assertIn(old, text)
        path.write_text(text.replace(old, new, 1))

    def ledger(self):
        return compare(self.folder)["ledger"]

    def record(self, code):
        return next(row for row in self.ledger() if row["code"] == code)

    def test_scenarios(self):
        report = compare(self.folder)
        self.assertEqual(report["counts"], dict(total=14, linked=12, unlinked=2,
                                               review=9, approved=2, method_opt_out=1,
                                               review_assignments=10))
        self.assertTrue(report["warnings"])
        self.assertEqual([r["code"] for r in self.ledger() if r["route"] == "review"],
                         "001 003 004 005 006 008 011 013 014".split())
        self.assertEqual(self.record("001")["review_projects"], ["Atlas", "Beacon"])
        self.assertEqual(self.record("008")["after"], "")
        self.assertEqual(self.record("013")["after"], "MG/L")
        self.assertTrue(all(row["site"] == "East" for row in self.ledger()))

    def test_shared_change_loses_one_assignment_but_still_needs_review(self):
        before = compare(self.folder)["counts"]
        self.change("projects.csv", "East,result,001,A,Beacon,no\n", "")
        after = compare(self.folder)["counts"]
        self.assertEqual(after, {**before, "review_assignments": 9})
        self.assertEqual(self.record("001")["review_projects"], ["Atlas"])

    def test_every_single_link_removal_preserves_all_evidence(self):
        path = self.folder / "projects.csv"
        lines = path.read_text().splitlines(keepends=True)

        def evidence():
            return [[row[k] for k in ("site", "code_system", "code", "component",
                                      "field", "before", "after")] for row in self.ledger()]

        baseline = evidence()
        for i in range(1, len(lines)):
            with self.subTest(line=i):
                path.write_text("".join(lines[:i] + lines[i+1:]))
                self.assertEqual(evidence(), baseline)
                if ",003," in lines[i]:
                    self.assertEqual(self.record("003")["route"], "unlinked")
                    self.assertEqual(compare(self.folder)["counts"]["unlinked"], 3)
        path.write_text(lines[0])
        self.assertEqual(compare(self.folder)["counts"]["unlinked"], 14)

    def test_duplicate_key(self):
        path = self.folder / "old.csv"
        path.write_text(path.read_text() + path.read_text().splitlines()[1] + "\n")
        with self.assertRaisesRegex(ValueError, "duplicate"):
            self.ledger()

    def test_reordering_is_stable(self):
        before = self.ledger()
        for path in self.folder.glob("*.csv"):
            header, *rows = path.read_text().splitlines()
            path.write_text("\n".join([header, *reversed(rows)]))
        self.assertEqual(before, self.ledger())

    def test_missing_is_not_retired(self):
        self.assertEqual(self.record("011")["event"], "missing")
        self.change("config.json", '02-01", "complete": true', '02-01", "complete": false')
        self.assertEqual(self.record("011")["event"], "unknown_new")
        self.assertIsNone(self.record("011")["after"])

    def test_distinguish_code_systems(self):
        self.change("new.csv", "result,001", "order,001")
        self.assertEqual([(r["event"], r["route"]) for r in self.ledger()
                          if r["code"] == "001"], [("added", "unlinked"), ("missing", "review")])

    def test_reused_code_with_multiple_edits(self):
        self.change("new.csv", "Alpha,S1,U2", "Other,S8,U2")
        self.assertEqual([r["field"] for r in self.ledger() if r["code"] == "001"],
                         ["label", "specimen", "unit"])

    def test_missing_column(self):
        self.change("old.csv", "label,", "")
        with self.assertRaises(ValueError):
            self.ledger()

    def test_short_row(self):
        self.change("new.csv", ",T1,active", ",T1")
        with self.assertRaises(ValueError):
            self.ledger()

    def test_unknown_sensitivity_requires_review(self):
        self.change("projects.csv", "009,A,Atlas,no", "009,A,Atlas,unknown")
        self.assertEqual(self.record("009")["review_projects"], ["Atlas"])

    def test_exception_constraints(self):
        file = self.folder / "exceptions.csv"
        original = file.read_text()
        for token, replacement in (("02-28", "01-30"), ("East", "West"),
                                   ("unit-A,unit-B", "unit-B,unit-A"),
                                   ("01-01", "01-02"), ("fictional-network", "other")):
            with self.subTest(token=token):
                file.write_text(original.replace(token, replacement))
                self.assertEqual(self.record("002")["route"], "review")

    def test_invalid_snapshot_dates(self):
        self.change("config.json", "02-01", "01-01")
        with self.assertRaises(ValueError):
            self.ledger()

    def test_repeatable_and_read_only(self):
        def contents():
            return {p: p.read_bytes() for p in self.folder.iterdir()}
        before = contents()
        self.assertEqual(json.dumps(compare(self.folder)), json.dumps(compare(self.folder)))
        self.assertEqual(before, contents())
