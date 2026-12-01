"""Structure checks for models/calibration.json, which src/predict.py loads at runtime."""

import json
import math
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
BANDS = {"<80k", "80-150k", ">150k"}
PARAM_KEYS = {
    "colsample_bytree", "learning_rate", "max_depth", "min_child_weight",
    "n_estimators", "reg_lambda", "subsample",
}


@pytest.fixture(scope="module")
def cal():
    return json.loads((ROOT / "models" / "calibration.json").read_text(encoding="utf-8"))


def test_top_level_keys(cal):
    assert set(cal) == {"q_band", "q_global", "edges", "features", "cat", "params"}


def test_quantiles_are_finite_positive_log_offsets(cal):
    assert set(cal["q_band"]) == BANDS
    for q in [*cal["q_band"].values(), cal["q_global"]]:
        assert isinstance(q, float) and math.isfinite(q)
        assert 0 < q < 1  # log-space offset; 1 would widen the interval by a factor of e


def test_edges_match_bands(cal):
    assert cal["edges"] == [0.0, 80000.0, 150000.0, None]


def test_features_and_params(cal):
    features = cal["features"]
    assert features and all(isinstance(f, str) for f in features)
    assert len(features) == len(set(features))
    assert {"area_m2", "age_years", "walk_min_nearest"} <= set(features)
    assert cal["cat"] == ["municipality"]
    assert set(cal["params"]) == PARAM_KEYS


def test_band_names_match_predict():
    src = (ROOT / "src" / "predict.py").read_text(encoding="utf-8")
    assert all(f'"{band}"' in src for band in BANDS)
