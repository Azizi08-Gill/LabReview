"""Compare review assignments on a frozen, fictional set of unit constraints."""
import csv
import json
from pathlib import Path
import tempfile
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

from labreview import APPROVAL, FIELDS, KEY, RULE_COLUMNS, compare

# Site, test, study, current unit, allowed 1, allowed 2, excluded.
# None in the current unit column means the record is absent.
CASES = [
    ("Cove", "081", "Fern", "uA", "uA", "", ""),
    ("Cove", "081", "Moss", "uA", "uB", "", ""),
    ("Peak", "081", "Fern", "uB", "uB", "", ""),
    ("Peak", "082", "Moss", "uB", "uA", "uB", ""),
    ("Cove", "083", "Fern", "U5", "u5", "", ""),
    ("Peak", "084", "Fern", "U6", "", "", "U6"),
    ("Cove", "085", "Moss", "U7", "", "", "U8"),
    ("Peak", "086", "Fern", "U9", "U9", "", "U9"),
    ("Cove", "087", "Moss", "V1", "V1", "V2", "V2"),
    ("Peak", "088", "Fern", "", "V3", "", ""),
    ("Cove", "089", "Fern", None, "V4", "", ""),
    ("Peak", "090", "Moss", "UNK", "", "", "V5"),
    ("Cove", "091", "Moss", "V6", "V6", "", "V7"),
    ("Peak", "092", "Fern", "V8", "V6", "V7", ""),
    ("Cove", "093", "Fern", "V9", "W1", "V9", "W2"),
    ("Peak", "094", "Moss", "W3", "W3", "W4", ""),
    ("Cove", "095", "Moss", "W5", "W5", "", ""),
    ("Peak", "096", "Fern", "W6", "", "", "w6"),
    ("Cove", "097", "Moss", "W7", "W8", "", "W7"),
    ("Peak", "098", "Fern", "W9", "W9", "", "W8"),
]

# Authored review decisions, separate from the generated inputs.
EXPECTED = {
    ("Cove", "081", "Moss"), ("Cove", "083", "Fern"),
    ("Peak", "084", "Fern"), ("Peak", "086", "Fern"),
    ("Cove", "087", "Moss"), ("Peak", "088", "Fern"),
    ("Cove", "089", "Fern"), ("Peak", "090", "Moss"),
    ("Peak", "092", "Fern"), ("Cove", "097", "Moss"),
}


def study_results(folder):
    data = {"scope": "exercise", "manifest_date": "2026-08-01",
            "old": {"date": "2026-07-01", "complete": True},
            "new": {"date": "2026-08-01", "complete": True}}
    (folder / "config.json").write_text(json.dumps(data), encoding="utf-8")
    catalog, projects, rules = {}, [], []
    for site, code, study, actual, first, second, excluded in CASES:
        key = (site, "result", code, "X")
        if actual is not None:
            catalog[key] = (*key, "Marker", "S", actual, "", "", "active")
        projects.append((*key, study, "yes"))
        for kind, unit in (("allow", first), ("allow", second), ("exclude", excluded)):
            if unit:
                rules.append((*key, study, kind, unit))
    for name, header, rows in (
        ("old", KEY + FIELDS, catalog.values()),
        ("new", KEY + FIELDS, reversed(list(catalog.values()))),
        ("projects", (*KEY, "project", "method_sensitive"), projects),
        ("unit_rules", RULE_COLUMNS, rules),
        ("exceptions", (*APPROVAL, "expires", "reason"), []),
    ):
        with (folder / f"{name}.csv").open("w", encoding="utf-8", newline="") as out:
            csv.writer(out).writerows([header, *rows])
    return compare(folder, check_units=True)


def workbook_rows():
    # Cached decisions from the checked-in workbook. No spreadsheet runtime needed.
    with ZipFile(Path(__file__).parent / "pilot" / "Units.xlsx") as book:
        sheet = ElementTree.fromstring(book.read("xl/worksheets/sheet1.xml"))
    for row in sheet.findall(".//{*}row")[1:]:
        cells = {c.get("r").rstrip("0123456789"): c for c in row}
        for col in "IJK":
            if cells[col].find("{*}f") is None:
                raise ValueError("Missing comparison formula")
        yield tuple(cells[c].findtext("{*}v") or "" for c in "ABCDEFGHIJK")


class UnitComparison(unittest.TestCase):
    def test_study_assignments(self):
        with tempfile.TemporaryDirectory() as tmp:
            report = study_results(Path(tmp))
        self.assertEqual(report["ledger"], [])
        items = report["unit_checks"]["items"]
        self.assertCountEqual([(r["site"], r["code"], r["project"]) for r in items],
                              [case[:3] for case in CASES])
        self.assertEqual({(r["site"], r["code"], r["project"]) for r in items
                          if r["review"]}, EXPECTED)

    def test_spreadsheet_assignments(self):
        rows = list(workbook_rows())
        self.assertCountEqual([r[:8] for r in rows], [
            (site, code, study, "Absent" if value is None else "Present",
             value or "", first, second, excluded)
            for site, code, study, value, first, second, excluded in CASES])
        for col in (8, 10):
            self.assertTrue(all(row[col] in ("Review", "Skip") for row in rows))
        simple = {r[:3] for r in rows if r[8] == "Review"}
        full = {r[:3] for r in rows if r[10] == "Review"}
        self.assertEqual(EXPECTED - simple, {("Peak", "086", "Fern"), ("Cove", "087", "Moss")})
        self.assertEqual(simple - EXPECTED, {("Peak", "082", "Moss"), ("Cove", "085", "Moss"),
                                             ("Cove", "093", "Fern"), ("Peak", "096", "Fern")})
        self.assertEqual(full, EXPECTED)

    def test_spreadsheet_conflicts(self):
        rows = list(workbook_rows())
        self.assertEqual({r[:3] for r in rows if r[9] == "Yes"},
                         {("Peak", "086", "Fern"), ("Cove", "087", "Moss")})


if __name__ == "__main__":
    unittest.main()
