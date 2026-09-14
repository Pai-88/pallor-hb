# Paper

Preprint of the CP-AnemiC conjunctival pallor study. Submitted to medRxiv on 2026-09-14
(MEDRXIV/2026/362997, subject area Health Informatics, licence CC BY). The DOI will be added
here once the preprint is posted.

| File | What |
|---|---|
| `main.tex`, `main.pdf` | the manuscript, 6 pages: the dataset and its duplicates, how much they inflated the score, the corrected baseline |
| `supplement.tex`, `supplement.pdf` | supplementary material, 7 pages: Figures S1 to S11 and Tables S1 to S2 |
| `arxiv/` | self-contained mirror of both, with figure paths flattened to `figs/`; regenerated from the files above, never hand-edited |
| `_abstract_plain.txt` | the abstract as plain text, for submission forms; must match the PDF word for word |

Every number in both documents comes from `results/cp_anemic_summary.json` and
`results/dedup_sets.json`, which `scripts/run_full_analysis.py` and
`scripts/make_extra_figures.py` regenerate.

## Build

```
tectonic main.tex
tectonic supplement.tex
```

## Checks

```
python3 scripts/verify_paper_numbers.py     # 68 quoted numbers against the analysis output
python3 scripts/check_submission_docs.py    # abstract text and outward documents match the manuscript
python3 -m pytest tests/ -q                 # 62 tests
```

## Declarations in the manuscript

- Ethics: secondary analysis of a public, de-identified dataset; the original collection's
  approval and parental consent are cited to Appiahene et al. (2023).
- Funding: none.
- Competing interests: none.
- Data availability: CP-AnemiC on Mendeley Data (`m53vz6b7fx`); code and derived statistics in
  this repository.
- Use of generative AI: manuscript text and analysis code were drafted with generative AI
  assistance (Anthropic Claude) under the author's direction; the author has verified the
  manuscript and takes full responsibility for its content.

## Regenerating the arXiv mirror

Run after any edit to `main.tex` or `supplement.tex`:

```bash
cd paper
python3 - <<'EOF'
import pathlib
for src in ("main.tex", "supplement.tex"):
    txt = pathlib.Path(src).read_text().replace("../results/", "figs/")
    pathlib.Path("arxiv", src).write_text(
        "% arXiv submission bundle -- generated from ../" + src + ", figure paths flattened to figs/\n"
        "% Regenerate with the snippet in paper/README.md; do not hand-edit.\n" + txt)
EOF
cp ../results/*.png arxiv/figs/
```
