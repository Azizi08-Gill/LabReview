"""Compare synthetic laboratory catalogs and route changes for review."""
import argparse
import csv
from datetime import date
import json
from pathlib import Path

__version__ = "0.1.0a1"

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


RULE_COLUMNS = (*KEY, "project", "rule", "unit")
UNKNOWN_UNITS = {"unknown", "unk", "n/a", "null", "?"}


def unit_result(actual, allowed, excluded, complete):
    if allowed & excluded:
        return "conflict"
    if actual is None:
        return "missing_record" if complete else "unknown_record"
    if not actual.strip():
        return "missing_unit"
    if actual.strip() != actual or actual.casefold() in UNKNOWN_UNITS:
        return "unknown_unit"
    if actual in excluded:
        return "excluded"
    if allowed:
        return "matched" if actual in allowed else "not_allowed"
    return "not_excluded"


def check_study_units(path, catalog, projects, complete):
    """Evaluate the current snapshot independently of the change ledger."""
    groups = {}
    for identity in read_table(path, RULE_COLUMNS, RULE_COLUMNS):
        link = identity[:-2]
        rule, unit = identity[-2:]
        if link not in projects:
            raise ValueError(f"{path.name}: no project link for {link}")
        if rule not in ("allow", "exclude") or unit.casefold() in UNKNOWN_UNITS:
            raise ValueError(f"{path.name}: invalid rule or unknown unit for {link}")
        groups.setdefault(link, {"allow": set(), "exclude": set()})[rule].add(unit)
    if not groups:
        raise ValueError(f"{path.name}: supply at least one study unit rule")

    items = []
    for link, rules in sorted(groups.items()):
        row = catalog.get(link[:-1])
        actual = row["unit"] if row else None
        allowed, excluded = rules["allow"], rules["exclude"]
        result = unit_result(actual, allowed, excluded, complete)
        items.append({**dict(zip((*KEY, "project"), link)), "actual": actual,
                      "allowed": sorted(allowed), "excluded": sorted(excluded),
                      "result": result, "review": result not in ("matched", "not_excluded")})
    counts = {"checked": len(items), "review": sum(item["review"] for item in items),
              "matched": sum(item["result"] == "matched" for item in items),
              "not_excluded": sum(item["result"] == "not_excluded" for item in items),
              "links_without_rules": len(projects) - len(items)}
    return {"counts": counts, "items": items}


def compare(folder, *, check_units=False):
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
    counts = dict(review=0, unlinked=0, approved=0, method_opt_out=0,
                  review_assignments=0)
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
        counts[route] += 1
        counts["review_assignments"] += len(review)
        ledger.append({**dict(zip(KEY, key)), "field": field, "before": before,
                       "after": after, "event": event, "projects": list(linked),
                       "review_projects": review, "route": route, "approval": approval})
    counts.update(total=len(ledger), linked=len(ledger) - counts["unlinked"])
    report = {"inputs": cfg, "warnings": warnings, "counts": counts,
              "unmatched_dependencies": unmatched, "ledger": ledger}
    if check_units:
        report["unit_checks"] = check_study_units(
            folder / "unit_rules.csv", new, projects, cfg["new"]["complete"])
    return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--version", action="version", version=f"labreview {__version__}")
    parser.add_argument("folder", type=Path, help="Directory containing the input files")
    parser.add_argument("--check-units", action="store_true",
                        help="Check new.csv against per-study unit_rules.csv")
    parser.add_argument("--html", type=Path, metavar="REPORT.html",
                        help="Create a new offline HTML file instead of printing JSON")
    args = parser.parse_args()
    try:
        report = compare(args.folder, check_units=args.check_units)
        if args.html:
            from labreview_html import render

            if args.html.suffix.lower() != ".html":
                parser.error("Choose a new file ending in .html")
            page = render(report)
            with args.html.open("x", encoding="utf-8") as output:
                output.write(page)
            return
    except (ValueError, TypeError, KeyError, csv.Error, OSError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
