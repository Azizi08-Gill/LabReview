# Development phases

| Phase | Status | Evidence or acceptance criterion |
| --- | --- | --- |
| 1. Source assessment | Complete 2027-01-01 | [Input inventory and access gaps](BENCHMARK.md#other-sources-assessed). No patient records. |
| 2. Public metadata benchmark | Complete 2027-01-01 | [Offline replay](BENCHMARK.md) compared exact IDs across releases and exact unit changes within one notice. |
| 3. Study compatibility | Next | Prototype optional study unit requirements separately from catalog changes. Check unchanged catalogs, unknown and missing units, multiple allowed values, exclusions and contradictory constraints. Preserve existing behavior without requirements. |
| 4. Alternative comparison | Pending | Compare against a simple spreadsheet rule on fresh cases. Report assignment errors and distinguish measured costs from unknown human review time. |
| 5. Local report | Pending | Present review items, unmatched keys, assumptions and limitations in escaped offline HTML. |
| 6. Packaging | Pending | Test clean installs, CLI entry point, offline tests and CI against supported Python versions. |
| 7. Release decision | Pending | Reassess [evidence](VALIDATION.md), licenses and independent use. Document remaining gaps before deciding on a first release. |

## 2027-01-01

A stale link and an absent link require separate review. Neither describes
a study whose declared units differ from an unchanged catalog. The next
experiment should compare declared requirements to current metadata even
when the catalog diff is empty. Treat mismatches as review candidates.
Do not infer conversions, clinical equivalence or study eligibility.
The benchmark contains no actual project dependencies. A pilot still needs
independent feedback about whether teams can maintain these links.
