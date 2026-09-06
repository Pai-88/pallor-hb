"""Check the documents a HUMAN pastes from, not just the manuscript.

verify_paper_numbers.py compares main.tex against results/cp_anemic_summary.json and passes 62/62.
It has never looked at SUBMIT_METADATA.md -- the file headed "ready to paste" -- which on
2026-09-06 still held the pre-pass-3 abstract: 479 distinct photographs and AUROC 0.780, against a
manuscript that says 383 and 0.706. Pasting it into medRxiv's abstract box would have posted an
abstract contradicting its own attached PDF, on a paper whose thesis is deduplication rigour.

The lesson is the one this project keeps relearning: a verifier certifies exactly what it reads.
Numbers copied into prose are a cache with no invalidation, and the dangerous copies are the ones
outside the artefact the verifier knows about.

    python3 scripts/check_submission_docs.py
"""
from __future__ import annotations

import pathlib
import re
import sys

PAPER = pathlib.Path(__file__).resolve().parent.parent / "paper"

# Numbers that belonged to the 479-grain analysis and must not appear as live claims anywhere a
# reader or a submission form will see them.
SUPERSEDED = {
    "479":   "distinct-photograph count, superseded by 383",
    "0.780": "headline AUROC, superseded by 0.706",
    "0.103": "leakage inflation, superseded by 0.176",
    "0.215": "image contribution, superseded by 0.182",
    "0.362": "specificity at 90 % sensitivity, superseded by 0.303",
}

# Documents that leave the repo, or that a human copies from under time pressure.
OUTWARD = ["SUBMIT_METADATA.md", "_abstract_plain.txt", "SUBMISSION.md", "README.md",
           "MEETING_PREP.md", "DRAFTING.md", "CLAIMS_TO_VERIFY.md"]


def strip_comments(t: str) -> str:
    """Drop HTML comments, so a note ABOUT a superseded number is not read as a claim."""
    return re.sub(r"<!--.*?-->", "", t, flags=re.S)


def main() -> int:
    problems = []

    plain = (PAPER / "_abstract_plain.txt").read_text().strip()
    meta = (PAPER / "SUBMIT_METADATA.md").read_text()
    body = strip_comments(meta)
    i = body.find("## Abstract")
    meta_abs = body[i:].split("\n", 2)[-1].strip() if i >= 0 else ""
    norm = lambda s: re.sub(r"\s+", " ", s).strip()
    if norm(meta_abs) != norm(plain):
        problems.append("SUBMIT_METADATA.md abstract does not match _abstract_plain.txt")

    for name in OUTWARD:
        p = PAPER / name
        if not p.exists():
            continue
        text = strip_comments(p.read_text())
        for num, why in SUPERSEDED.items():
            hits = len(re.findall(re.escape(num), text))
            if hits:
                problems.append(f"{name}: {hits}x '{num}' -- {why}")

    for line in problems:
        print(f"  FAIL  {line}")
    if not problems:
        print("  submission documents agree with the manuscript's grain")
    print(f"\n{len(problems)} problem(s)")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())
