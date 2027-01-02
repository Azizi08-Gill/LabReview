from html import escape
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from labreview import compare
from labreview_html import render

ROOT = Path(__file__).parent


class OfflineReportTests(unittest.TestCase):
    def test_all_rows_are_present_without_script(self):
        report = compare(ROOT / "examples", check_units=True)
        page = render(report)
        self.assertEqual(page.count("<tr data-links="), 22)
        self.assertIn("7 links have no rules", page)
        self.assertIn("Project list predates", page)
        self.assertIn("Not allowed", page)
        self.assertIn("Approved", page)
        self.assertIn("View record", page)
        self.assertEqual(render(report), page)

    def test_omitted_checks_and_partial_catalog(self):
        page = render(compare(ROOT / "pilot" / "A"))
        self.assertIn("Unit rules were not checked", page)
        self.assertIn("Absent in partial update", page)
        self.assertIn("Partial snapshot", page)
        self.assertIn("Study assignments<strong>6</strong>", page)
        self.assertIn("5 changes to review · 1 unlinked", page)

    def test_unmatched_project_is_filterable_without_changes(self):
        report = compare(ROOT / "examples")
        report["ledger"] = []
        report["unmatched_dependencies"] = [
            dict(site="West", code_system="result", code="009", component="Y",
                 projects=["Aspen"])]
        page = render(report)
        self.assertIn('<option value="Aspen">Aspen</option>', page)
        self.assertIn("West / 009", page)
        self.assertIn('data-status="Unmatched"', page)

    def test_user_text_cannot_add_html(self):
        report = compare(ROOT / "examples", check_units=True)
        text = '"><img src=x></title><script>123</script>&'
        report["inputs"]["scope"] = text
        report["ledger"][0]["projects"] = [text]
        report["ledger"][0]["after"] = text
        report["ledger"][1]["approval"]["reason"] = text
        report["unit_checks"]["items"][0]["allowed"] = [text]
        page = render(report)
        self.assertNotIn("<img", page)
        self.assertEqual(page.count("<script>"), 1)
        self.assertGreaterEqual(page.count(escape(text)), 5)
        self.assertIn("default-src 'none'", page)
        self.assertNotIn("innerHTML", page)

    def test_cli_creates_new_file_only(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "report.html"
            cmd = [sys.executable, str(ROOT / "labreview.py"), str(ROOT / "examples"),
                   "--check-units", "--html"]
            run = subprocess.run([*cmd, path], capture_output=True, check=True)
            self.assertEqual(run.stdout, b"")
            self.assertEqual(path.read_text(encoding="utf-8"),
                             render(compare(ROOT / "examples", check_units=True)))
            path.write_text("existing report", encoding="utf-8")
            for destination in (path, path.with_suffix(".csv")):
                failed = subprocess.run([*cmd, destination], capture_output=True)
                self.assertEqual(failed.returncode, 2)
            self.assertEqual(path.read_text(encoding="utf-8"), "existing report")
            self.assertFalse(path.with_suffix(".csv").exists())
