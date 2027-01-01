"""Synthetic answer key. Keep separate from reviewer packets."""
from pathlib import Path
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

from labreview import compare

PILOT = Path(__file__).parent / "pilot"
# Each entry represents one field and one study, or an unassigned field.
KEY = {
    "A": [
        ("017", "unit", "Cedar", "Review"),
        ("017", "unit", "Reed", "Review"),
        ("026", "specimen", "None", "Unlinked"),
        ("038", "method", "Cedar", "Review"),
        ("038", "method", "Reed", "Opt out"),
        ("044", "record", "Reed", "Review"),
        ("059", "label", "Reed", "Approved"),
        ("061", "specimen", "Cedar", "Review"),
        ("061", "target", "Cedar", "Review"),
    ],
    "B": [
        ("021", "record", "Olive", "Review"),
        ("035", "label", "Olive", "Approved"),
        ("042", "specimen", "None", "Unlinked"),
        ("052", "specimen", "Pine", "Review"),
        ("052", "target", "Pine", "Review"),
        ("064", "method", "Pine", "Review"),
        ("064", "method", "Olive", "Opt out"),
        ("073", "unit", "Pine", "Review"),
        ("073", "unit", "Olive", "Review"),
    ],
}


class PilotTests(unittest.TestCase):
    def check_actions(self, batch, actions):
        site = {"A": "Elm", "B": "Bay"}[batch]
        expected = [(site, "result", code, "X", field, project, action)
                    for code, field, project, action in KEY[batch]]
        self.assertCountEqual(actions, expected)

    def test_cli_assignments(self):
        for batch in KEY:
            with self.subTest(batch=batch):
                actions = []
                ledger = compare(PILOT / batch)["ledger"]
                self.assertEqual(len(ledger), 7)
                for row in ledger:
                    if row["field"] == "record":
                        self.assertEqual(row["event"], "unknown_new")
                    for study in row["projects"] or ["None"]:
                        if not row["projects"]:
                            action = "Unlinked"
                        elif row["route"] == "approved":
                            action = "Approved"
                        elif study in row["review_projects"]:
                            action = "Review"
                        else:
                            action = "Opt out"
                        actions.append((row["site"], row["code_system"], row["code"],
                                        row["component"], row["field"], study, action))
                self.check_actions(batch, actions)

    def test_saved_workbook_assignments(self):
        # Check cached results from the bundled workbook, without executing Excel.
        with ZipFile(PILOT / "Review.xlsx") as book:
            for i, batch in enumerate(KEY, 1):
                with self.subTest(batch=batch):
                    sheet = ElementTree.fromstring(book.read(f"xl/worksheets/sheet{i}.xml"))
                    actions = []
                    rows = sheet.findall(".//{*}row")[1:]
                    self.assertEqual(len(rows), 55)
                    for row in rows:
                        cells = {c.get("r").rstrip("0123456789"): c for c in row}
                        self.assertIsNotNone(cells["L"].find("{*}f"))
                        values = [cells[col].findtext("{*}v") for col in "ABCDEHL"]
                        if values[-1] != "Unchanged":
                            actions.append(tuple(values))
                    self.check_actions(batch, actions)
