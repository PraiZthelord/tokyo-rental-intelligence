"""Guards for the public repo: no listing-level SUUMO data may be tracked in git."""

import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Written as regexes so this file never contains the literal strings it forbids.
FORBIDDEN = re.compile(r"suumo\.jp|jnc_\d")
ALLOWED_JOBLIB = {"models/xgb_q10.joblib", "models/xgb_q50.joblib", "models/xgb_q90.joblib"}
# These notebooks displayed listing rows (titles, URLs); keep them output-free.
CLEARED_NOTEBOOKS = [
    "notebooks/01_audit.ipynb",
    "notebooks/02_cleaning.ipynb",
    "notebooks/03_parsers.ipynb",
]
BINARY = {".joblib", ".png"}


def tracked_files():
    try:
        out = subprocess.run(
            ["git", "ls-files"], cwd=ROOT, capture_output=True, text=True, check=True
        ).stdout
    except (FileNotFoundError, subprocess.CalledProcessError):
        pytest.skip("not a git checkout")
    return out.splitlines()


def test_no_data_folder_tracked():
    assert not [p for p in tracked_files() if p.startswith("data/")]


def test_only_allowed_model_files_tracked():
    assert {p for p in tracked_files() if p.endswith(".joblib")} <= ALLOWED_JOBLIB


def test_no_listing_urls_or_ids_in_tracked_text():
    hits = [
        p
        for p in tracked_files()
        if Path(p).suffix not in BINARY
        and FORBIDDEN.search((ROOT / p).read_text(encoding="utf-8", errors="ignore"))
    ]
    assert not hits, hits


@pytest.mark.parametrize("path", CLEARED_NOTEBOOKS)
def test_listing_notebooks_have_no_outputs(path):
    nb = json.loads((ROOT / path).read_text(encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert all(not c.get("outputs") and c.get("execution_count") is None for c in code)
