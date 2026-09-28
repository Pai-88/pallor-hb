<p align="center">
  <img src="results/banner.png" width="100%" alt="PallorHb: one vertical stripe per distinct child, filled with their real conjunctiva colour, ordered by laboratory haemoglobin">
</p>

<p align="center">
  Each stripe is one distinct photograph in the dataset, filled with its measured conjunctiva
  colour and ordered by laboratory haemoglobin. Regenerate it with
  <code>python3 scripts/make_banner.py</code>. It is built from derived colour statistics only; no
  dataset photograph is redistributed here.
</p>

---

# PallorHb: anaemia screening from conjunctiva photographs

Estimates blood haemoglobin (Hb) from a photograph of the lower-eyelid (palpebral) conjunctiva and
flags anaemia against WHO thresholds: image, colour features, regression model, screening decision,
with uncertainty reported at each step.

**Preprint:** Htet, P. H. (2026). *Duplicate leakage in a public conjunctival pallor benchmark, and an
honest baseline for image-based anaemia screening.* Zenodo.
[doi.org/10.5281/zenodo.22782147](https://doi.org/10.5281/zenodo.22782147)

---

## Headline result

On the public **CP-AnemiC** dataset (Ghanaian children aged 6 to 59 months, with paired laboratory Hb),
twelve interpretable colour features detect WHO anaemia (Hb < 11 g/dL) with:

**AUROC 0.706 (95 % CI 0.653 to 0.757)** on fully deduplicated images (three passes, n=383),
cross-validated grouped by hospital.

Three findings matter more than that number:

1. **CP-AnemiC has duplicate leakage large enough to change conclusions.** 710 metadata rows
   resolve to only **383 distinct photographs** across three duplicate forms: byte-identical
   files, re-encoded copies, and shifted or re-cropped copies of one photograph saved under different
   IDs (often attributed to different hospitals). 116 final-grain groups carry *conflicting* Hb on
   the same photograph (one spans 3.3 to 10.4 g/dL), and 125 groups span more than one site, which
   defeats even site-grouped cross-validation. A naive random split inflates AUROC by
   **+0.176** (95 % CI +0.120 to +0.232, p < 0.001).
2. **The image carries the signal.** Demographics alone score 0.524; the image adds
   **+0.182 AUROC** (DeLong p = 2 × 10⁻⁶).
3. **It is a triage screen, not a haemoglobin meter.** Bland-Altman limits of agreement span
   **7.8 g/dL**: ranking works, absolute Hb does not.

<p align="center">
  <img src="results/fig2_leakage.png" width="620" alt="AUROC falls as each source of leakage is removed">
</p>

Controls designed to make the result fail: label permutation **0.529 ± 0.032** (chance);
10-seed stability **0.702 ± 0.006**; nested-CV hyperparameter tuning does not help (-0.044,
which confirms the fixed settings were not selected for flattery). Sensitivity: the result is flat across
thumbnail thresholds 0.5 to 5.0, and varies from 0.685 to 0.728 across alignment thresholds 1.0 to 4.0.

**Full method, tables, controls, figures and limitations: [FINDINGS.md](FINDINGS.md)**

```bash
pip install -r requirements.txt
# unpack CP-AnemiC into data/cp-anemic/ (see FINDINGS.md)
python3 scripts/run_full_analysis.py     # ~9 min on the first run (alignment pass cached after), writes results/
python3 -m pytest tests/ -q              # 62 tests, including adversarial leakage guards
```

---

## Why screening, and how it is judged

Anaemia affects roughly 2 billion people, and the standard test (a venous draw and a lab blood count,
or a HemoCue cuvette) needs consumables and trained staff. A photograph-based screen could help
community health workers decide who needs a confirmatory lab test. It is screening, not diagnosis, so
the design target is high **sensitivity** at the WHO cut-off.

| Population         | Anaemia threshold (Hb) |
|--------------------|------------------------|
| Children 6-59 mo   | < 11.0 g/dL            |
| Non-pregnant women | < 12.0 g/dL            |
| Pregnant women     | < 11.0 g/dL            |
| Men                | < 13.0 g/dL            |

Agreement with reference Hb is reported as MAE / RMSE in g/dL and Bland-Altman limits of agreement
(a high R² can still hide a clinically unacceptable bias), and screening performance as sensitivity
and specificity at the population-appropriate cut-off.

**Earlier PPG modality.** The project started with fingertip PPG, but no public PPG dataset with paired
Hb and subject IDs could be sourced, so the study moved to conjunctiva images. A synthetic PPG pipeline
remains only because the unit tests exercise it (`python -m pallor_hb.train --modality ppg`). No
real PPG data is used anywhere.

## Repository layout

```
pallor-hb/
├── README.md
├── requirements.txt
├── src/pallor_hb/
│   ├── dataset.py          # loaders + synthetic data generator
│   ├── features.py         # PPG waveform + conjunctiva colour features
│   ├── model.py            # regression model wrapper
│   ├── evaluate.py         # MAE/RMSE, Bland–Altman, sensitivity/specificity
│   ├── train.py            # end-to-end train/eval entry point
│   ├── experiment.py       # split strategies, ablations, controls
│   ├── stats.py            # DeLong test, bootstrap CIs, calibration
│   └── plots.py            # publication figures, one shared house style
├── scripts/
│   ├── run_full_analysis.py  # single entry point for the CP-AnemiC study
│   └── make_banner.py        # README banner, generated from the data
├── data/                   # dataset pointers (no PHI committed)
├── results/                # figures + metric tables (regenerated)
└── tests/                  # 62 tests, organised by failure mode
```

## Data

See [`data/README.md`](data/README.md) for the CP-AnemiC source, unpack location and integrity
caveats. **No patient data is committed to this repo.**

## Limitations

- Skin tone, perfusion, motion, and ambient light are real confounders; the model must be validated
  *across* skin tones or it will fail the people it most needs to serve.
- This is a personal research/portfolio project, **not a medical device** and not for clinical use.
- Full limitations for the CP-AnemiC study are in [FINDINGS.md](FINDINGS.md#limitations).

## Provenance and attribution

**Data.** The CP-AnemiC dataset is third-party and public: Asare, Appiahene & Donkoh (2023),
Mendeley Data [`m53vz6b7fx`](https://data.mendeley.com/datasets/m53vz6b7fx/1), used under its
published licence and cited in [FINDINGS.md](FINDINGS.md#data-citation). I did not collect it. No
dataset images or patient data are committed to this repository; the loader reads a local copy that
each user downloads themselves.

**What this repository contributes.** The dataset-integrity audit (duplicate detection at byte, pixel and shifted-copy
level, and the finding that 116 final-grain duplicate groups carry conflicting haemoglobin labels), the
leakage quantification, the mask-aware feature extraction, the evaluation design, and the controls.
The reported AUROC is what remains after the duplicate structure and site grouping documented
here are accounted for, which is why it sits below previously published figures on this dataset;
it is not offered as a state-of-the-art result.

**Prior work.** The published CP-AnemiC benchmark and subsequent papers using it are cited in
FINDINGS.md. Where my numbers disagree with theirs, the disagreement is attributed to evaluation
methodology, and the evidence needed to check that attribution is included.

**Verifiability.** `python3 scripts/run_full_analysis.py` regenerates every number and figure
deterministically (about nine minutes on first run; the alignment pass is cached thereafter), and
`pytest tests/` runs 62 checks including adversarial leakage guards. Every claim in this repository
can be reproduced from source, and `scripts/verify_paper_numbers.py` asserts the manuscript's 68
quoted numbers against the analysis output.

**Status.** Independent research, not affiliated with or endorsed by UCL, and not
peer-reviewed. The preprint is on Zenodo (see below).

## Paper

`paper/main.pdf` is the six-page manuscript and `paper/supplement.pdf` the seven-page supplement;
`paper/README.md` explains how they are built and checked. Preprint:
[doi.org/10.5281/zenodo.22782147](https://doi.org/10.5281/zenodo.22782147).

## License

MIT, see [LICENSE](LICENSE). The CP-AnemiC dataset is **not** covered by this licence; see its own
terms on Mendeley Data.
