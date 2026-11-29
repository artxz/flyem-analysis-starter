"""Fail if a notebook in tutorials/ or examples/ is out of sync with its .py pair.

Usage: `pixi run -e dev check-pairs`. Compares contents, not timestamps (a fresh
checkout has arbitrary file times): each `.ipynb` is rendered as `py:percent`
with jupytext and compared with the committed `.py`, and every `.py` / `.ipynb`
must have its partner. Fix a failure with `pixi run jupytext --sync <file>`.
"""

from __future__ import annotations

import difflib
import sys
from pathlib import Path

import jupytext

REPO = Path(__file__).resolve().parents[1]
FOLDERS = ("tutorials", "examples")


def _norm(text: str) -> list[str]:
    """Split into lines, ignoring line endings and trailing blank lines."""
    return text.replace("\r\n", "\n").rstrip("\n").split("\n")


def check(repo: Path = REPO) -> list[str]:
    """Return a description of every problem found; empty when all pairs match."""
    problems = []
    files = [p for folder in FOLDERS for p in (repo / folder).rglob("*")]
    files = [p for p in files if ".ipynb_checkpoints" not in p.parts]
    notebooks = {p.with_suffix("") for p in files if p.suffix == ".ipynb"}
    scripts = {p.with_suffix("") for p in files if p.suffix == ".py"}
    for stem in sorted(notebooks ^ scripts):
        have = ".ipynb" if stem in notebooks else ".py"
        problems.append(f"{stem.relative_to(repo)}{have} has no pair")
    for stem in sorted(notebooks & scripts):
        nb = jupytext.read(stem.with_suffix(".ipynb"))
        expected = _norm(jupytext.writes(nb, fmt="py:percent"))
        actual = _norm(stem.with_suffix(".py").read_text(encoding="utf-8"))
        if expected != actual:
            rel = stem.relative_to(repo)
            diff = difflib.unified_diff(
                actual, expected, f"{rel}.py", f"{rel}.ipynb", lineterm="", n=1
            )
            problems.append("\n".join(list(diff)[:40]))
    return problems


def main() -> int:
    """Print the problems and return 1 if there are any."""
    problems = check()
    for problem in problems:
        print(problem, end="\n\n")
    if problems:
        print(
            f"{len(problems)} notebook pair(s) out of sync; run `pixi run jupytext --sync`"
        )
        return 1
    print("All notebook pairs are in sync.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
