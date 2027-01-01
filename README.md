# LabReview

When a laboratory changes a test definition, which research projects should
review it? LabReview compares two CSV catalogs locally and shows the studies
that declared a dependency on each changed test. A change without a known
owner stays in the report.

**Research prototype · synthetic metadata only · Python 3.10+ · MIT**

## Install the development version

From a fresh checkout or an extracted source archive, create a virtual
environment and install from the current directory. Building from source
requires a connection to retrieve the build backend unless it is cached.

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install .
labreview --version
labreview examples --check-units --html review.html
```

On Windows PowerShell, activate with `.venv\Scripts\Activate.ps1`.
For an offline install, replace the pip command with
`python -m pip install --no-index --no-deps /path/to/labreview-0.1.0a1-py3-none-any.whl`.
The wheel contains the CLI and HTML renderer. The examples and test suite
are in the source archive or checkout. After installation, pass the path
to an input directory when running from elsewhere.

## Verify a build

Use a clean checkout with no previous build in dist. The following commands
build a source archive and then build the wheel from that archive.
The final check installs the wheel in a fresh temporary environment without
contacting a package index and tests both output formats.

```sh
python -m pip install "build>=1.2,<2"
python -m build
python tools/check_install.py dist/labreview-0.1.0a1-py3-none-any.whl
```

CI runs the tests and installation check for Python 3.10 through 3.15.
It does not upload packages or publish releases.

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

## Browse a report offline

```sh
python3 labreview.py examples --check-units --html review.html
```

Open the new file in a browser. No server or network is required. Choose
a fresh filename each time. Without `--html`, the command prints JSON as before.
The example includes fictional data only.

- **Catalog changes** shows the old and new values and all linked studies.
  Open a record to see its full contents. Check the review list when only
  some studies need to act.
- **Unit checks** shows one row per declared rule group, even for unchanged
  tests. Without `--check-units`, the report marks this section as unchecked.
- **Unmatched keys** lists study links missing from both snapshots.

Search and study selection carry across sections. Disposition resets when
switching sections. Reset clears every filter. Summary counts always refer
to the full report. Without JavaScript all sections are displayed together.
Filtering does not redact anything. The file retains metadata, study names
and approval notes, so treat it like the inputs.

## Check the current catalog against study units

```sh
python3 labreview.py examples --check-units
```

West result 001 stays at U1 in both catalogs. Beacon expects U2, so the
ordinary change ledger has no West entry but the study check flags it.
The demo checks eight study links. Two match and six need review. Seven
other links have no declared rules and remain unchecked.

Use [unit_rules.csv](examples/unit_rules.csv) in the input folder. Each
row names an existing project link and one literal unit to allow or exclude.
Multiple allowed values are alternatives. Compare unit text exactly,
including case. An exclusion takes precedence over an unmatched allow list.
If any unit is both allowed and excluded, the entire rule group needs review.
Duplicate rows, unknown links, invalid rules and an empty rule file are errors.

Read `unit_checks.items` separately from the ledger. Every item represents
one project and one catalog key. A catalog approval never waives a study rule.

| Result | Meaning |
| --- | --- |
| matched | The unit is explicitly allowed. |
| not_excluded | Only exclusions were supplied and none matched. This provides no positive evidence of compatibility. |
| excluded or not_allowed | The unit is forbidden or absent from the allowed values. |
| conflict | The rule set contradicts itself. |
| missing_record or unknown_record | The key is absent from a complete or partial new snapshot, respectively. |
| missing_unit or unknown_unit | The value is blank, has surrounding whitespace or is a reserved marker. |

All results except matched and not_excluded set `review` to true. Reserved
markers are unknown, unk, n/a, null and ? in any letter case. Other labels
are opaque strings. This check does not translate codes, validate unit
vocabularies, convert values or determine whether anyone qualifies for a study.
Omitting the flag skips this file and preserves the original JSON format.
See the [spreadsheet comparison](VALIDATION.md#study-unit-comparison)
for examples of two conflicting rules and four unnecessary reviews.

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
a detected change with no listed study. Use the optional study check
above to inspect unchanged units.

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
