"""Compare synthetic laboratory catalogs and route changes for review."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path

KEY = ("site", "code_system", "code", "component")
FIELDS = ("label", "specimen", "unit", "method", "target", "status")
APPROVAL = ("scope", *KEY, "field", "before", "after", "old_date", "new_date")


def read_table(path, columns, identity):
    result = {}
    with path.open(encoding="utf-8-sig", newline="") as stream:
        reader = csv.reader(stream, strict=True)
        if next(reader, []) != list(columns):
            raise ValueError(f"{path.name}: expected {','.join(columns)}")
        for values in reader:
            row = dict(zip(columns, values, strict=True))
            key = tuple(row[name] for name in identity)
            if any(not v or v.strip() != v for v in key) or key in result:
                raise ValueError(f"{path.name} line {reader.line_num}: invalid or duplicate key")
            result[key] = row
    return result


def day(value):
    if not isinstance(value, str) or date.fromisoformat(value).isoformat() != value:
        raise ValueError("Expected YYYY-MM-DD")
    return value


def configuration(folder):
    cfg = json.loads((folder / "config.json").read_text(encoding="utf-8"))
    if set(cfg) != {"scope", "old", "new", "manifest_date"}:
        raise ValueError("Expected scope, old, new and manifest_date")
    if not isinstance(cfg["scope"], str) or not cfg["scope"].strip():
        raise ValueError("Missing scope")
    for side in ("old", "new"):
        item = cfg[side]
        if set(item) != {"date", "complete"} or type(item["complete"]) is not bool:
            raise ValueError(f"Invalid {side} snapshot metadata")
        day(item["date"])
    if cfg["old"]["date"] >= cfg["new"]["date"]:
        raise ValueError("Snapshots must be in chronological order")
    if day(cfg["manifest_date"]) > cfg["new"]["date"]:
        raise ValueError("Project list postdates the comparison")
    return cfg


def differences(old, new, cfg):
    for key in sorted(old.keys() | new.keys()):
        if key not in old or key not in new:
            absent = "old" if key not in old else "new"
            event = "added" if absent == "old" else "missing"
            if not cfg[absent]["complete"]:
                event = "unknown_" + absent
            yield key, "record", old.get(key), new.get(key), event
        else:
            for field in FIELDS:
                a, b = old[key][field], new[key][field]
                if a != b:
                    yield key, field, a, b, field + "_changed"


def compare(folder):
    cfg = configuration(folder)
    old, new = (read_table(folder / name, KEY + FIELDS, KEY)
                for name in ("old.csv", "new.csv"))
    projects = read_table(folder / "projects.csv", (*KEY, "project", "method_sensitive"),
                          (*KEY, "project"))
    links = {}
    for (*parts, project), row in sorted(projects.items()):
        links.setdefault(tuple(parts), {})[project] = row["method_sensitive"]
    approvals = read_table(folder / "exceptions.csv", (*APPROVAL, "expires", "reason"),
                           APPROVAL)
    for item in approvals.values():
        day(item["old_date"])
        day(item["new_date"])
        day(item["expires"])
        if item["field"] not in FIELDS or not item["reason"].strip():
            raise ValueError("Exception requires a known field and a reason")

    start, end = cfg["old"]["date"], cfg["new"]["date"]
    warnings = []
    if cfg["manifest_date"] < end:
        warnings.append("Project list predates the new snapshot. Verify all links.")
    if not all(cfg[s]["complete"] for s in ("old", "new")):
        warnings.append("Partial snapshot. Absence cannot establish a catalog change.")
    # A stale project key can be invisible even when both catalogs are complete.
    unmatched = [
        {**dict(zip(KEY, key)), "projects": list(studies)}
        for key, studies in links.items() if key not in old and key not in new
    ]
    if unmatched:
        warnings.append("Some project keys occur in neither snapshot. Check scope and links.")
    ledger = []
    for key, field, before, after, event in differences(old, new, cfg):
        linked = links.get(key, {})
        approval = None
        if field != "record":
            match = (cfg["scope"], *key, field, before, after, start, end)
            approval = approvals.get(match)
            if approval and approval["expires"] < end:
                approval = None
        review = [p for p, sensitivity in linked.items()
                  if field != "method" or sensitivity != "no"]
        if not linked:
            route = "unlinked"
        elif approval:
            route = "approved"
            review = []
        elif not review:
            route = "method_opt_out"
        else:
            route = "review"
        ledger.append({**dict(zip(KEY, key)), "field": field, "before": before,
                       "after": after, "event": event, "projects": list(linked),
                       "review_projects": review, "route": route, "approval": approval})
    counts = {name: sum(row["route"] == name for row in ledger)
              for name in ("review", "unlinked", "approved", "method_opt_out")}
    counts.update(total=len(ledger), linked=len(ledger) - counts["unlinked"])
    return {"inputs": cfg, "warnings": warnings, "counts": counts,
            "unmatched_dependencies": unmatched, "ledger": ledger}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path, help="Directory containing the five input files")
    args = parser.parse_args()
    try:
        report = compare(args.folder)
    except (ValueError, TypeError, KeyError, csv.Error, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
