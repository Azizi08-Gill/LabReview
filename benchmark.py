"""Offline checks on three public metadata inputs. See BENCHMARK.md."""
import argparse
from collections import Counter
import csv
import gzip
from hashlib import sha256
from html.parser import HTMLParser
import json
from pathlib import Path
from tempfile import TemporaryDirectory

from labreview import APPROVAL, FIELDS, KEY, compare


class Bulletin(HTMLParser):
    """Read only the first table under the specified bulletin anchor."""

    def __init__(self):
        super().__init__()
        self.active = self.table = self.cell = False
        self.rows = []

    def handle_starttag(self, tag, attrs):
        anchor = dict(attrs).get("id", "")
        if anchor.startswith("newsItem"):
            self.active = anchor == "newsItem8987"
        if not self.active:
            return
        if tag == "table":
            self.table = True
        elif self.table and tag == "tr":
            self.rows.append([])
        elif self.table and tag in ("td", "th"):
            self.cell = True
            self.parts = []

    def handle_data(self, data):
        if self.cell:
            self.parts.append(data)

    def handle_endtag(self, tag):
        if self.cell and tag in ("td", "th"):
            self.rows[-1].append(" ".join("".join(self.parts).split()))
            self.cell = False
        if self.table and tag == "table":
            self.active = self.table = False


def parse_units(text):
    parser = Bulletin()
    parser.feed(text)
    parser.close()
    rows = parser.rows
    if not rows or rows[0] != ["Test", "Current UoM", "New UoM"]:
        raise ValueError("Expected the June 2026 unit bulletin and its three columns")
    data = rows[1:]
    if not data or any(len(row) != 3 or not all(row) for row in data):
        raise ValueError("Empty or malformed unit table")
    if len({r[0] for r in data}) != len(data):
        raise ValueError("Duplicate test in bulletin")
    return data


def dictionary(path, legacy):
    with gzip.open(path, "rt", encoding="utf-8-sig", newline="") as stream:
        rows = csv.reader(stream, strict=True)
        header = ["itemid", "label", "fluid", "category"]
        if legacy:
            header.append("loinc_code")
        if next(rows, []) != header:
            raise ValueError("Expected the specified d_labitems dictionary only")
        result = {}
        for row in rows:
            if len(row) != len(header) or not row[0].strip() or row[0] in result:
                raise ValueError("Malformed or duplicate dictionary item")
            result[row[0]] = (row[1], row[2], "", "", "", "")
        return result


def replay(old, new, dates, complete):
    cfg = {"scope": "benchmark", "manifest_date": dates[1],
           "old": {"date": dates[0], "complete": complete},
           "new": {"date": dates[1], "complete": complete}}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)
        (root / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
        for name, data in (("old", old), ("new", new)):
            with (root / f"{name}.csv").open("w", newline="", encoding="utf-8") as stream:
                out = csv.writer(stream)
                out.writerow(KEY + FIELDS)
                for code, fields in data.items():
                    out.writerow(("Source", "item", code, "single", *fields))
        for name, header in (("projects", (*KEY, "project", "method_sensitive")),
                             ("exceptions", (*APPROVAL, "expires", "reason"))):
            (root / f"{name}.csv").write_text(",".join(header) + "\n", encoding="utf-8")
        report = compare(root)
    if report["counts"]["unlinked"] != len(report["ledger"]):
        raise ValueError("Unexpected study assignment")
    return report["ledger"]


def run(folder):
    old_file, new_file, notice = [folder / name for name in
                                  ("labitems-v1.csv.gz", "d_labitems.csv.gz", "ur.html")]
    a, b = dictionary(old_file, True), dictionary(new_file, False)
    common = a.keys() & b.keys()
    if (len(a), len(b), len(common)) != (1630, 1622, 1558) or any(a[k] != b[k] for k in common):
        raise ValueError("Unexpected dictionary baseline. Check releases and inputs.")
    ledger = replay(a, b, ("2022-06-22", "2023-01-31"), True)
    expected = [(k, "missing") for k in a.keys() - b.keys()]
    expected.extend((k, "added") for k in b.keys() - a.keys())
    if sorted((r["code"], r["event"]) for r in ledger) != sorted(expected):
        raise ValueError("Dictionary events differ from independent set comparison")

    units = parse_units(notice.read_text(encoding="utf-8"))
    if len(units) != 11 or any(x == y for _, x, y in units):
        raise ValueError("Review changed bulletin before rerunning")
    def snapshot(column):
        return {str(i): (row[0], "", row[column], "", "", "")
                for i, row in enumerate(units)}

    events = replay(snapshot(1), snapshot(2), ("2026-06-01", "2026-06-17"), False)
    actual = [(r["code"], r["field"], r["before"], r["after"]) for r in events]
    if sorted(actual) != sorted((str(i), "unit", x, y) for i, (_, x, y) in enumerate(units)):
        raise ValueError("Bulletin events differ from the source table")
    return {"shared_ids": len(common), "dictionary": Counter(r["event"] for r in ledger),
            "notice": Counter(r["event"] for r in events),
            "sha256": {p.name: sha256(p.read_bytes()).hexdigest()
                       for p in (old_file, new_file, notice)}}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(json.dumps(run(parser.parse_args().folder), indent=2, sort_keys=True))
