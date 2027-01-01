"""Fictional metadata cases motivated by public reports. See VALIDATION.md."""
import csv
import json
from pathlib import Path
import tempfile
import unittest

from labreview import APPROVAL, FIELDS, KEY, compare


def item(code, unit="U1", status="active", site="Harbor"):
    return (site, "result", code, "X", "Marker", "S1", unit, "M1", "T1", status)


def audit(old, new, links, approvals=(), complete=True):
    cfg = {"scope": "demo", "manifest_date": "2026-07-01",
           "old": {"date": "2026-06-01", "complete": complete},
           "new": {"date": "2026-07-01", "complete": complete}}
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        (folder / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        for name, header, rows in (
            ("old", KEY + FIELDS, old),
            ("new", KEY + FIELDS, new),
            ("projects", (*KEY, "project", "method_sensitive"), links),
            ("exceptions", (*APPROVAL, "expires", "reason"), approvals),
        ):
            with (folder / f"{name}.csv").open("w", newline="", encoding="utf-8") as out:
                csv.writer(out).writerows([header, *rows])
        return compare(folder)


class NoticeTests(unittest.TestCase):
    def test_notation_change_needs_site_specific_approval(self):
        old = [item("007", "Label-A", site=s) for s in ("Harbor", "Valley")]
        new = [item("007", "Label-B", site=s) for s in ("Harbor", "Valley")]
        links = [(*row[:4], "Birch", "yes") for row in old]
        approval = ("demo", *old[0][:4], "unit", "Label-A", "Label-B",
                    "2026-06-01", "2026-07-01", "2026-07-31", "Local review")
        self.assertEqual(audit(old, new, links)["counts"]["review"], 2)
        report = audit(old, new, links, [approval])
        self.assertEqual([(r["site"], r["route"]) for r in report["ledger"]],
                         [("Harbor", "approved"), ("Valley", "review")])

    def test_retirement_and_resumption_do_not_transfer_links(self):
        old = [item("017"), item("018", status="inactive")]
        new = [item("017", status="inactive"), item("018")]
        report = audit(old, new, [(*old[0][:4], "Birch", "yes")])
        self.assertEqual([(r["code"], r["after"], r["route"], r["review_projects"])
                          for r in report["ledger"]],
                         [("017", "inactive", "review", ["Birch"]),
                          ("018", "active", "unlinked", [])])

    def test_static_unit_mismatch_is_outside_catalog_diff(self):
        # A study restriction is not part of either catalog or projects.csv.
        row = item("007", "U2")
        expected_by_study = "U1"
        self.assertNotEqual(row[(KEY + FIELDS).index("unit")], expected_by_study)
        report = audit([row], [row], [(*row[:4], "Birch", "yes")])
        self.assertEqual(report["ledger"], [])

    def test_stale_key_is_visible_even_without_catalog_changes(self):
        rows = [item("007")]
        links = [(*item("007")[:4], "Current", "yes"),
                 (*item("007", site="Valley")[:4], "Birch", "no"),
                 (*item("007", site="Valley")[:4], "Ash", "yes")]
        report = audit(rows, rows, links)
        self.assertEqual(report["ledger"], [])
        self.assertEqual(report["unmatched_dependencies"], [
            {"site": "Valley", "code_system": "result", "code": "007",
             "component": "X", "projects": ["Ash", "Birch"]}])
        self.assertTrue(report["warnings"])

    def test_partial_export_does_not_imply_obsolete_dependency(self):
        links = [(*item("007")[:4], "Birch", "yes")]
        report = audit([], [], links, complete=False)
        self.assertEqual(report["counts"]["total"], 0)
        self.assertEqual(len(report["unmatched_dependencies"]), 1)
        self.assertTrue(any("Partial snapshot" in w for w in report["warnings"]))

    def test_key_in_either_snapshot_already_has_a_ledger_entry(self):
        links = [(*item("007")[:4], "Birch", "yes")]
        for old, new in (([], [item("007")]), ([item("007")], [])):
            report = audit(old, new, links)
            self.assertEqual(report["unmatched_dependencies"], [])
            self.assertEqual(report["ledger"][0]["review_projects"], ["Birch"])
