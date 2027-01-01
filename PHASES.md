# Development phases

| Phase | Status | Evidence or acceptance criterion |
| --- | --- | --- |
| 1. Source assessment | Complete 2027-01-01 | [Input inventory and access gaps](BENCHMARK.md#other-sources-assessed). No patient records. |
| 2. Public metadata benchmark | Complete 2027-01-01 | [Offline replay](BENCHMARK.md) compared exact IDs across releases and exact unit changes within one notice. |
| 3. Study compatibility | Prototype complete 2027-01-01 | [Optional unit checks](README.md#check-the-current-catalog-against-study-units) cover unchanged catalogs, missing values, exclusions and conflicts. Synthetic cases only. |
| 4. Alternative comparison | Synthetic comparison complete 2027-01-01 | [20 assignments](VALIDATION.md#study-unit-comparison) yielded the same decisions under LabReview and the full spreadsheet rules. Human costs remain unknown. |
| 5. Local report | Complete 2027-01-01 | [Offline report](README.md#browse-a-report-offline) tested in headless Chrome at desktop and mobile widths with network disabled. All demo rows also render without JavaScript. |
| 6. Packaging | Local builds verified 2027-01-01 | [Build instructions](README.md#verify-a-build). Clean installs on Python 3.12 and 3.15. Check the [CI matrix](https://github.com/Azizi08-Gill/LabReview/actions/workflows/ci.yml) for each commit. |
| 7. Release decision | Next | Reassess [evidence](VALIDATION.md), licenses and independent use. Document remaining gaps before deciding on a first release. |

## 2027-01-01

A stale link and an absent link require separate review. Neither describes
a study whose declared units differ from an unchanged catalog. The unit
prototype detects that case even with an empty ledger. Its eight fictional
study links produced six review candidates and two literal matches.
Do not infer conversions, clinical equivalence or study eligibility.
The benchmark contains no actual project dependencies. A pilot still needs
independent feedback about whether teams can maintain these links.
