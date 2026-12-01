"""The scikit-learn version that loads the models must be the one they were saved with."""

import json
import re
from pathlib import Path

import pytest
import sklearn

ROOT = Path(__file__).resolve().parents[1]
MODEL_FILES = sorted((ROOT / "models").glob("xgb_q*.joblib"))
VERSIONS = ROOT / "models" / "versions.json"


@pytest.fixture(scope="module")
def saved_version():
	return json.loads(VERSIONS.read_text(encoding="utf-8"))["scikit-learn"]


def test_runtime_sklearn_matches_saved_models(saved_version):
	assert sklearn.__version__ == saved_version, (
		f"scikit-learn {sklearn.__version__} is installed, but the models were saved with {saved_version}; "
		"install the pinned version (pip install -r requirements.txt) or re-save the models and update models/versions.json"
	)


@pytest.mark.parametrize("path", MODEL_FILES, ids=lambda p: p.name)
def test_versions_json_matches_version_inside_each_model(path, saved_version):
	# scikit-learn pickles every estimator's state with a "_sklearn_version" entry.
	found = set(re.findall(rb"_sklearn_version.{1,12}?(\d+\.\d+\.\d+)", path.read_bytes(), re.S))
	assert found == {saved_version.encode()}, (path.name, found)


@pytest.mark.parametrize("name", ["requirements.txt", "requirements-dev.txt"])
def test_requirements_pin_the_saved_version(name, saved_version):
	text = (ROOT / name).read_text(encoding="utf-8")
	pins = re.findall(r"(?im)^scikit-learn==(\S+)\s*$", text)
	assert pins == [saved_version], (name, pins)


def test_model_files_present():
	assert [p.name for p in MODEL_FILES] == ["xgb_q10.joblib", "xgb_q50.joblib", "xgb_q90.joblib"]
