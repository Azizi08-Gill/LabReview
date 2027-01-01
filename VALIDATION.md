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
