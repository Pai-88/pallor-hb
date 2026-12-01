# PallorHb

Anaemia screening from photographs of the lower-eyelid conjunctiva, with an audit of duplicate leakage in the public CP-AnemiC benchmark.

<p align="center">
  <img src="results/banner.png" width="100%" alt="Conjunctiva colour per photograph, ordered by haemoglobin">
</p>

> **Preprint.** Htet, P. H. (2026). *Duplicate leakage in a public conjunctival pallor benchmark, and an honest baseline for image-based anaemia screening.* Zenodo. [doi.org/10.5281/zenodo.22782147](https://doi.org/10.5281/zenodo.22782147)

## Key results

Dataset: CP-AnemiC, Ghanaian children aged 6 to 59 months with paired laboratory haemoglobin (Hb). Task: detect WHO anaemia (Hb < 11 g/dL).

| Result | Value |
|---|---|
| Metadata records vs distinct photographs | 710 records, 383 distinct photographs |
| AUROC inflation from duplicate leakage (naive random split) | +0.176 (95 % CI +0.120 to +0.232) |
| AUROC, deduplicated, cross-validated by hospital (n = 383) | 0.706 (95 % CI 0.653 to 0.757) |
| Gain from the image over demographics alone | +0.182 AUROC (demographics alone 0.524; DeLong p = 2 × 10⁻⁶) |
| Sensitivity / specificity at the WHO threshold | 0.713 / 0.532 |
| Bland-Altman limits of agreement | −3.87 to +3.92 g/dL |
| Label-permutation control | 0.529 ± 0.032 |

The model ranks children by anaemia risk but does not measure Hb precisely enough to act as a haemoglobin meter.

<p align="center">
  <img src="results/fig2_leakage.png" width="620" alt="AUROC as each source of leakage is removed">
</p>

## How it works

- Three deduplication passes: byte-identical files, re-encoded copies, and shifted or re-cropped copies.
- Twelve interpretable colour features computed over the masked conjunctiva region only.
- Regression on Hb, then a screening decision at the WHO cut-off.
- Cross-validation grouped by hospital, with bootstrap confidence intervals and DeLong tests.
- Controls: label permutation, seed stability, nested tuning and threshold sensitivity.

<details>
<summary>Dataset audit details</summary>

The 383 distinct photographs come from 212 byte-identical copies, 19 re-encoded copies and 96 shifted or re-cropped copies being collapsed. 116 final groups carry conflicting Hb on the same photograph (one spans 3.3 to 10.4 g/dL), and 125 groups are attributed to more than one hospital, which defeats site-grouped cross-validation unless duplicates are removed first. Further controls: 10-seed stability 0.702 ± 0.006; nested hyperparameter tuning changes AUROC by −0.044; results are flat across thumbnail thresholds 0.5 to 5.0 and range from 0.685 to 0.728 across alignment thresholds 1.0 to 4.0. Full method, tables and figures: [FINDINGS.md](FINDINGS.md).

</details>

<details>
<summary>Background and evaluation targets</summary>

Anaemia affects roughly 2 billion people. The standard test (venous draw and laboratory blood count, or a HemoCue cuvette) needs consumables and trained staff. A photograph-based screen could help community health workers decide who needs a confirmatory test, so the design target is high sensitivity at the WHO cut-off.

| Population | Anaemia threshold (Hb) |
|---|---|
| Children 6-59 months | < 11.0 g/dL |
| Non-pregnant women | < 12.0 g/dL |
| Pregnant women | < 11.0 g/dL |
| Men | < 13.0 g/dL |

Agreement with reference Hb is reported as MAE and RMSE in g/dL and Bland-Altman limits of agreement; screening performance as sensitivity and specificity at the population cut-off. The reported AUROC is lower than previously published figures on CP-AnemiC because the duplicate structure and site grouping are accounted for; FINDINGS.md cites that prior work and gives the evidence for the difference.

</details>

<details>
<summary>Earlier PPG modality</summary>

The project started with fingertip PPG. No public PPG dataset with paired Hb and subject IDs could be found, so the study moved to conjunctiva images. A synthetic PPG pipeline remains because the unit tests exercise it (`python -m pallor_hb.train --modality ppg`). No real PPG data is used.

</details>

## Repository layout

```
src/pallor_hb/   dataset loaders, features, model, evaluation, statistics, plots
scripts/         run_full_analysis.py (single entry point), figure and paper checks
tests/           62 tests, organised by failure mode
results/         figures and metric tables (regenerated); banner from scripts/make_banner.py
data/            dataset pointers only; no patient data
paper/           manuscript and supplement (see paper/README.md)
```

## Reproduce

Download CP-AnemiC from [Mendeley Data](https://data.mendeley.com/datasets/m53vz6b7fx/1) and unpack it into `data/cp-anemic/` (see [data/README.md](data/README.md)).

```bash
pip install -r requirements.txt
python3 scripts/run_full_analysis.py      # about 9 min on first run; writes results/
python3 -m pytest tests/ -q               # 62 tests
python3 scripts/verify_paper_numbers.py   # checks the manuscript's quoted numbers
```

## Limitations

- Personal research project, not peer-reviewed and not a medical device.
- Skin tone, perfusion and ambient light are confounders; validation across skin tones is still needed.
- Specificity at 90 % sensitivity is 0.303, too low for deployment.
- Full list: [FINDINGS.md](FINDINGS.md#limitations).

## Data and licence

CP-AnemiC is third-party public data: Asare, Appiahene and Donkoh (2023), Mendeley Data [`m53vz6b7fx`](https://data.mendeley.com/datasets/m53vz6b7fx/1). No images or patient data are committed here.

Code is MIT licensed, see [LICENSE](LICENSE). The dataset is covered by its own terms. Independent work, not affiliated with or endorsed by UCL.

Cite as: Htet, P. H. (2026). *Duplicate leakage in a public conjunctival pallor benchmark, and an honest baseline for image-based anaemia screening.* Zenodo. https://doi.org/10.5281/zenodo.22782147
