# Public metadata benchmark

The first run on 2027-01-01 compared two dictionary files and replayed a
published unit update. It checks event identity, direction and raw unit
values. It cannot measure study assignment accuracy, clinical impact or
time saved. No study links, patient data or trained models are involved.

## Reproduce locally

From the repository root, download only the three public files below.
Keep them in the ignored .research directory. Use Python 3.10 or later.

```sh
mkdir -p .research
curl -fLsS https://physionet.org/files/mimic-iv-demo/1.0/hosp/d_labitems.csv.gz -o .research/labitems-v1.csv.gz
curl -fLsS https://physionet.org/files/mimic-iv-demo/2.2/hosp/d_labitems.csv.gz -o .research/d_labitems.csv.gz
curl -fLsS https://www.urmc.rochester.edu/pathology-labs/news/technical-bulletins -o .research/ur.html
python3 benchmark.py .research
```

The runner creates temporary CSV files and runs the same comparison engine
as the CLI. It fails on unexpected schemas or baseline counts. The default
test suite uses invented fixtures and works offline.

| Source | Independent check | LabReview result |
| --- | --- | --- |
| MIMIC-IV Demo 1.0 and 2.2 | 1,630 and 1,622 unique IDs with 1,558 in common | 64 added and 72 missing, with exact ID agreement |
| UR Medicine unit bulletin | 11 rows with distinct before and after labels | All 11 exact unit pairs recovered |

### Dictionary comparison

Johnson et al., MIMIC-IV Clinical Database Demo, PhysioNet
[1.0](https://doi.org/10.13026/jwtp-v091) and
[2.2](https://doi.org/10.13026/dp1f-ex47).
The source databases use the [Open Database License](https://physionet.org/content/mimic-iv-demo/view-license/2.2/).
The MIT license covers this project's code. Source data stays outside Git.

Use itemid as text, label as display name and fluid as specimen. Only compare
the two published dictionaries. The dates are release dates. Complete
means the entire file was read. It does not establish full hospital coverage.
Absence in release 2.2 does not establish retirement. Common IDs had identical
labels and fluids. Category is outside this comparison. The older file has
a loinc_code column absent in 2.2. Treating that schema difference as a
separate mapping deletion for every populated row would be misleading.
Neither file has a unit column.

### Unit notice

[UR Medicine, Unit of Measure Update Memo](https://www.urmc.rochester.edu/pathology-labs/news/technical-bulletins#newsItem8987)
was published June 1 and took effect June 17, 2026. These dates bound a
reconstruction from one table, not two full catalog exports. Row positions
serve as temporary keys only within this table. The issuer states that the
numeric values were unchanged. LabReview detects the text edits without
guessing equivalence. The source page is live and can change.

### Original SHA-256 digests

```text
f75fd2c3548ca752717a613adfa09f3dac7cd30fbe131fe37666f9e90b835c20  labitems-v1.csv.gz
72ea5f020469fd24543bd98ab3bd0a4f645a5a4b7802d9d52af20d736f9d76db  d_labitems.csv.gz
628aa98a4ff657707cda0e37087e8ab937eeaed4c8684d7846d4dac2deb8e05d  ur.html
```

Inspect any changed digests before comparing results across runs. The
runner prints the observed digests and does not require a frozen web page.

## Other sources assessed

- [Kaggle healthcare dictionary](https://www.kaggle.com/datasets/seasonmudbhary/healthcare-data-dictionary-5000-iso-11179)
  contains 5,000 terms with abbreviations, categories and definitions.
  The listing indicates CC BY-SA 4.0. No version pairs or study criteria.
- [Hugging Face mapping examples](https://huggingface.co/datasets/panikos/lbtestcd-training-data/tree/d93916467b04f751da0a1bcfd36d9a0477dfbe7e)
  have 346 prompt and completion pairs in the inspected test split.
  No license was visible in the API metadata. Excluded from training and redistribution.
- [OHDSI Capr unitCS](https://ohdsi.github.io/Capr/reference/unitCS.html)
  describes inclusion and exclusion filters over unit concept sets. These
  concepts cannot be mapped to raw local strings without an explicit mapping.
- [LOINC releases](https://loinc.org/get) require account access. No release
  downloaded or terms accepted. [ARUP Hotlines](https://www.aruplab.com/testing/updates/hotlines)
  provides summaries, but direct downloads timed out. Neither is in the benchmark.
