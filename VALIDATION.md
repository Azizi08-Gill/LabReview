# Does a project list earn its upkeep?

**Decision on 2027-01-01** — Keep the prototype small until research teams
confirm that assigning changes to studies is a recurring problem.

## What we know

[ARUP's change summaries](https://www.aruplab.com/testing/updates/hotlines)
give teams a spreadsheet they can filter. [An OHDSI registry discussion](https://forums.ohdsi.org/t/harmonizing-measurement-numeric-values-and-units/21234)
describes inconsistent units across labs. Neither establishes demand for
a new dependency tracker.

In the fictional demo, removing the only link for East 003 cuts project
review from nine changes to eight. The unlinked queue grows from two to
three. The ledger preserves the event, but cannot reconstruct the missing
study. The tests repeat single-link removal for every row and also remove
the entire list.

## Smallest useful comparison

1. Ask a research analyst to describe the last update, their current tool,
   who assigned reviews, and the effort to keep mappings current. Seek
   independent accounts from at least two teams. Collect no real records.
2. Prepare two fresh, balanced fictional batches. Include reused codes,
   changed units, a partial export, a shared test, and a missing link.
   Have two reviewers agree on expected project assignments independently
   of the software. Keep the answers separate from the inputs.
3. For a spreadsheet baseline, import identifiers as text and full-outer-join
   catalogs on all four key columns. Compare each field case-sensitively.
   Left-join the changes to projects, expanding every match and retaining
   unmatched rows. Apply the same exceptions and method rules.
4. Alternate which tool each reviewer uses first. Switch batches between
   tools. Record setup, link maintenance and review minutes separately.
   Count missed study assignments, missed unlinked changes and extra reviews.
   Include failures and raw counts. Do not count an unlinked event as a
   correct study assignment.

Proceed to a larger pilot only if two people report recurring unresolved
work, someone can maintain the list and a team wants to try the demo.
If the spreadsheet is as reliable and cheaper overall, retain the simpler
workflow. No pilot or real-world benefit has been established.

## Try the comparison

The [review exercise](pilot/README.md) includes two matched batches and a
spreadsheet baseline. Both methods match the draft key on these fixtures.
Independent review, setup time and maintenance costs remain unmeasured.

## Public evidence and limits of the comparison

Review date 2027-01-01. We read public notices and product documentation.
We did not test vendor software or interview users. Run
`python3 -m unittest -v test_notices` to replay the fictional cases.
The examples model event types. No source catalogs, clinical records or
institutional approvals are included.

### What the notices test

| Evidence | Fictional replay | What the tool can establish |
| --- | --- | --- |
| [UR Medicine, Unit of Measure Update Memo, June 1, 2026](https://www.urmc.rochester.edu/pathology-labs/news/technical-bulletins) describes new unit notation with unchanged numeric values. | Two sites make the same edit. Only one has a matching approval. | Both edits stay visible. Only the approved site leaves the review queue. Text alone cannot establish equivalence. |
| [Mayo Clinic Laboratories, March 4, 2025](https://www.mayocliniclabs.com/test-notifications/attachment.php?id=81818) announced an obsolete referral code and resumed in-house testing under a different ID. | Two existing codes change status in opposite directions. Only the outgoing code has a study. | The original study gets a review item. The resumed code stays unlinked. No dependency transfers automatically. |
| [An OHDSI analyst](https://forums.ohdsi.org/t/standardizing-units-for-measurement/13128) reported unexpectedly low cohort counts when study criteria and source units differed. | The study expects U1. Both catalogs say U2. | Zero differences. The current project list does not encode expected units. A clean ledger cannot certify study compatibility. |

An additional failure emerged when testing missing codes. A project key absent
from both snapshots previously disappeared from the report. It now appears
under `unmatched_dependencies` with its studies, even if there are zero
changes. A partial export or a scope mismatch could explain that absence.
A project omitted from the input list entirely is still undetectable.

### Where existing tools fit

- [ARUP Connect, Custom Hotline Index](https://www.aruplab.com/help/ARUP_Connect_Help/Content/ARUP_Connect_Manual.pdf#page=109)
  uses prior utilization to narrow supplier updates. If identifying tests
  used by a facility is the whole task, start there.
- [ELLKAY LKLiveMapping](https://www.ellkay.com/lklivemapping) manages code
  cross-references. Ask whether a site can already trace these to studies
  before proposing another project list.
- [OHDSI DataQualityDashboard](https://github.com/OHDSI/DataQualityDashboard/discussions/474)
  maintains plausible units for measurements. Maintainers reported fixing
  the vocabulary issues known at version 2.4.0. This historical discussion
  does not establish an open defect.
- [OHDSI CohortDiagnostics](https://github.com/OHDSI/CohortDiagnostics)
  investigates cohort capture and counts. It is a candidate for investigating
  observed discrepancies. LabReview only sees declared metadata.

### Decision

Hold off on broad development. The notices document real changes, but no
source here establishes an unmet need for a separate study-routing tool.
The most useful next test is whether analysts can supply an up-to-date
study-to-test list without rekeying it. Ask for a fictional example of the
columns and how they handle a change of identifier. If they can also supply
expected units, compare a simple exact-match spreadsheet check with the
current report on unchanged catalogs. Do not infer conversions or equivalence.
If existing reports already identify the responsible studies at lower cost,
prefer that workflow.
