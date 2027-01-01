"""Offline fixture checks. No external data required."""
import gzip
from pathlib import Path
import tempfile
import unittest

from benchmark import dictionary, parse_units, replay


class BenchmarkTests(unittest.TestCase):
    def test_notice_scope_and_entities(self):
        table = """<table><tr><th>Test</th><th>Current UoM</th><th>New UoM</th></tr>
        <tr><td>A &amp; B</td><td><span>u</span>1</td><td>U1</td></tr></table>"""
        text = table + '<a id="newsItem8987"></a>' + table + table
        self.assertEqual(parse_units(text), [["A & B", "u1", "U1"]])
        for malformed in (table, text.replace("Current UoM", "Other"),
                          text.replace("<td>U1</td>", "<td></td>")):
            with self.assertRaises(ValueError):
                parse_units(malformed)

    def test_dictionary_schema_and_duplicate_ids(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "sample.gz"
            header = b"itemid,label,fluid,category,loinc_code\n"
            row = b'001,"X, sample",S,C,T1\n'
            path.write_bytes(gzip.compress(header + row))
            self.assertEqual(dictionary(path, True), {"001": ("X, sample", "S", "", "", "", "")})
            with self.assertRaises(ValueError):
                dictionary(path, False)
            path.write_bytes(gzip.compress(header + row + row))
            with self.assertRaises(ValueError):
                dictionary(path, True)

    def test_identical_labels_do_not_merge_distinct_ids(self):
        values = ("Marker", "S", "", "", "", "")
        rows = replay({"01": values}, {"1": values}, ("2025-01-01", "2026-01-01"), True)
        self.assertEqual([(r["code"], r["event"]) for r in rows],
                         [("01", "missing"), ("1", "added")])
