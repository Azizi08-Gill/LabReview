# LabReview

When a laboratory changes a test definition, which research projects should
review it? LabReview compares two CSV catalogs locally and shows the studies
that declared a dependency on each changed test. A change without a known
owner stays in the report.

**Research prototype · synthetic metadata only · Python 3.10+ · MIT**

## Try it

From the repository root, run these commands with Python's standard library.

```sh
python3 labreview.py examples > report.json
python3 -m json.tool report.json
python3 -m unittest -v
```

The example has 16 fictional catalog entries. Two are unchanged. Of 14
changes, 9 need project review, 2 lack project links, 2 have scoped approvals,
and 1 has an explicit method opt-out. A change counts once even when several
projects use the same test.

For example, East result 001 changes unit from U1 to U2. Both Atlas and
Beacon appear in `review_projects`. West uses the same code but its definition
stays unchanged. Remove the East 003 link from a **copy** of projects.csv
and run again. Its specimen change moves to `unlinked`. The report still has
14 entries. Losing one of several links can still leave a study unidentified.

## Input contract

Copy [examples](examples) to a separate directory and pass that directory to
the command. Use the exact UTF-8 CSV headers and column order shown there.
Keep identifiers as text, including leading zeros. Use fictional data only.

| File | Contents |
| --- | --- |
| config.json | Shared scope, ordered snapshot dates, completeness flags and project list date |
| old.csv, new.csv | One row per site, code system, code and component. Use distinct namespaces for orders and results |
| projects.csv | One row per key and project. Only exact `no` opts out of method edits. Leave the value blank if unknown |
| exceptions.csv | Exact key, scope, field, direction, dates, inclusive expiry and reason. A header alone disables exceptions |

Compare snapshots from the same scope. Completeness and identity are caller
declarations. The tool cannot detect an inaccurate declaration or infer code
reuse. It compares field text exactly, including unit case, without conversion.
Use ISO dates (YYYY-MM-DD). Exception expiry is evaluated as of the newer
snapshot, so historical reports remain reproducible.

## Read the report

Start with warnings. Check `unmatched_dependencies` even if the ledger is
empty. These are project keys absent from both snapshots. Verify the site,
code system, code, component and export scope before changing any link.
They do not count as changes. In contrast, an `unlinked` ledger entry is
a detected change with no listed study. The tool cannot check whether
unchanged units match a study's eligibility criteria.

A project list older than the new snapshot may miss
links. Check both `review` and `unlinked` routes. All entries retain their
raw values. A missing row is not proof of retirement. An absence in a partial
snapshot is marked `unknown_old` or `unknown_new`. Such entries count toward
the ledger total and need investigation. A blank CSV field is an empty string,
while an absent record is JSON null. Invalid inputs produce a nonzero exit.

No network, analytics, model training or automatic edits. This prototype
cannot establish clinical equivalence, safety, or impact on patient care.
Do not use it for clinical decisions or submit patient information.

## What still needs evidence

[ARUP Hotlines](https://www.aruplab.com/testing/updates/hotlines) already
supports spreadsheet review. The question is whether project links improve
assignment enough to justify maintaining them. See [the comparison plan](VALIDATION.md).
Synthetic examples test software behavior only.

## Contribute

A useful first contribution is a minimal fictional case that breaks the
comparison. Include the expected route, actual output, Python version and a
regression test. Run the suite before opening a pull request. Keep private
catalogs, data exports, screenshots and credentials out of issues and commits.

## Public metadata checks

See the [benchmark](BENCHMARK.md) for reproducible dictionary and unit
notice checks. The study assignments in the pilot are still fictional.
