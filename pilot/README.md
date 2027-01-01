# Two fictional review tasks

The April 2026 catalog is complete. May is partial. Identify every changed
field, every study that needs to review it and every change without a known
study. Record when a missing test needs confirmation. Do not infer retirement.

Use one batch per tool. Give the second reviewer the opposite tool order
with the same batch order. For a further pair of reviewers, reverse the
batch order too. Keep the answer key in the root test file out of the packet.

- **Spreadsheet** — Open Review.xlsx on the assigned tab. Filter Action to
  exclude Unchanged. Check the study and method preference on each line.
- **LabReview** — From the repository root run `python3 labreview.py pilot/B`
  or substitute A. Check review_projects, unlinked entries and warnings.

Each workbook row represents a field and a study. The CLI groups all studies
for a field. Count each distinct field once and each study assignment separately.
Check exact capitalization and apply approvals only in the specified direction.
Only an explicit method opt-out removes a study from method review.

## Scope of the comparison

The workbook contains fixed joins of the supplied synthetic catalogs by site,
system, code and component. The study list expands each matching key and
retains unlinked keys. Approved pairs are preselected for these dates and scope.
Action formulas compare the April and May values. The workbook cannot refresh
the joins from new files. Measure review time separately from preparing the
joins and updating the study list. Do not claim end-to-end savings from
this exercise. These matched tasks share a design and can produce practice effects.

## Facilitator notes

Ask about the last real update before showing the example. Which tool did the
team use? Who identified affected studies? What took longest? Who maintains
the study list? Would the existing workflow have caught a missing link?

Use only consenting reviewers and anonymous notes. Never request exports,
patient data or screenshots. Record one line per session with reviewer alias,
tool, batch, order, setup minutes, link maintenance minutes, review minutes
and unresolved questions. Record each decision as site, system, code, part,
field, study and action. After both tasks, compare against the draft key in
`test_pilot.py`. Count missing assignments, extra assignments and missed
unlinked changes separately. Have independent reviewers resolve any disputed
labels before relying on these results.
