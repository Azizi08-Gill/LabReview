# LabReview

**Which studies need a second look when a lab changes a test?**

LabReview compares two CSV catalogs and uses a project list to assign each
change to the studies that depend on it. Changes without a known study stay
visible. Reports run locally with Python 3.10+ and its standard library.

**Research prototype** · [MIT license](LICENSE) · Fictional inputs only.
Keep patient data out of the tool and issue tracker. Do not use it for clinical decisions.

## Try the demo

From the root of a [checkout](https://github.com/Azizi08-Gill/LabReview), run

```sh
python3 labreview.py examples --check-units --html review.html
```

Open `review.html` in your browser. Choose a fresh filename each time.
For JSON, run `python3 labreview.py examples --check-units`.

### What to look for

In **Catalog changes**, find East result `001`. Its unit changes from
`U1` to `U2`. Both Atlas and Beacon need to review it. That single change
creates two study assignments.

| Demo result | Count |
| --- | ---: |
| Changed fields or records | 14 |
| Changes requiring study review | 9 |
| Study assignments across those changes | 10 |
| Changes without a linked study | 2 |
| Changes with approval or a method opt-out | 3 |

In **Unit checks**, find West result `001`. Its unit stays at `U1`,
but Beacon expects `U2`. This is one of six flags across eight checks.

The report can only assign studies listed in [projects.csv](examples/projects.csv).
If a link is missing, another study may still receive the change.
[Try removing a link](GUIDE.md#read-the-report) to see how the totals behave.

## Go further

- [Input format](GUIDE.md#input-contract) and [unit rules](GUIDE.md#check-the-current-catalog-against-study-units)
- [Installation and package checks](GUIDE.md#install-the-development-version)
- [Public metadata benchmarks](BENCHMARK.md) and [validation limits](VALIDATION.md)
- [Fictional review exercise](pilot/README.md)

## Contribute

Found a missed assignment? Share a small fictional example, the expected
and actual results, and your Python version. For a pull request, add a
regression test and run `python3 -m unittest -v`. Keep private exports,
screenshots and credentials out of issues and commits.
