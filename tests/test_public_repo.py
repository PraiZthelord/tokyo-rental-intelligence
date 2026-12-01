"""Guards for the public repo: no listing-level SUUMO data may be tracked in git."""

import json
import re
import subprocess
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
# Written as regexes so this file never contains the literal strings it forbids.
FORBIDDEN = re.compile(r"suumo\.jp|jnc_\d")
# Local home-directory paths: a Windows drive + Users folder (raw or JSON-escaped backslashes)
# or the macOS home root. Character class in the second branch keeps this file from matching.
LOCAL_PATH = re.compile(r"[A-Za-z]:\\+Users\\|/User[s]/")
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


def test_no_local_paths_in_tracked_text():
    hits = [
        p
        for p in tracked_files()
        if Path(p).suffix not in BINARY
        and LOCAL_PATH.search((ROOT / p).read_text(encoding="utf-8", errors="ignore"))
    ]
    assert not hits, hits


@pytest.mark.parametrize("name", ["README.md", "README.ja.md"])
def test_readme_exists_links_demo_and_has_no_forbidden_tokens(name):
    readme = ROOT / name
    assert readme.is_file(), f"{name} is missing"
    text = readme.read_text(encoding="utf-8")
    assert "streamlit.app" in text
    assert not FORBIDDEN.search(text)


def _results_numbers(name, heading):
    """Numbers (e.g. 37,948 / 79.9 / 317) in the section that starts at `heading`."""
    text = (ROOT / name).read_text(encoding="utf-8")
    assert heading in text, f"{heading!r} not found in {name}"
    section = text.split(heading, 1)[1].split("\n## ", 1)[0]
    return set(re.findall(r"\d+(?:[.,]\d+)*", section))


def test_readme_translations_have_same_results_numbers():
    en = _results_numbers("README.md", "\n## Results\n")
    ja = _results_numbers("README.ja.md", "\n## 結果\n")
    assert en, "no numbers found in the English results section"
    assert en == ja, {"only_en": sorted(en - ja), "only_ja": sorted(ja - en)}


def test_readme_credits_name_boundary_source_with_same_numbers():
    en = _results_numbers("README.md", "\n## Credits\n")
    ja = _results_numbers("README.ja.md", "\n## クレジット\n")
    assert "1.0" in en, "PDL1.0 missing from the English credits"
    assert en == ja, {"only_en": sorted(en - ja), "only_ja": sorted(ja - en)}
    for name, credit in (("README.md", "Global Map Japan © Geospatial Information Authority of Japan"),
                         ("README.ja.md", "地球地図日本 © 国土地理院")):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert credit in text, f"boundary credit missing from {name}"
        assert "https://github.com/dataofjapan/land" in text
        assert "https://www.gsi.go.jp/kankyochiri/gm_jpn.html" in text
        assert "being confirmed" not in text and "確認中" not in text, f"stale TODO in {name}"


@pytest.mark.parametrize("path", CLEARED_NOTEBOOKS)
def test_listing_notebooks_have_no_outputs(path):
    nb = json.loads((ROOT / path).read_text(encoding="utf-8"))
    code = [c for c in nb["cells"] if c["cell_type"] == "code"]
    assert all(not c.get("outputs") and c.get("execution_count") is None for c in code)
