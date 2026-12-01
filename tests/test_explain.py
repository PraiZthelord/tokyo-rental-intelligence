"""top_drivers(): XGBoost contributions of the q50 model, grouped by source column, as percent effects."""

import numpy as np
import pytest

from app.data_paths import ENV_VAR
from src.parsers import parse_rooms

ROOM_FIELDS = ("n_rooms", "has_L", "has_D", "has_K", "has_S", "is_1R")
GROUPS = {"area", "age", "floor", "stories", "walk", "layout", "municipality"}

CASES = [
	("世田谷区", 25, 10, 5, 1, 2, "1K"),
	("港区", 120, 3, 4, 12, 30, "3LDK"),
	("あきる野市", 25, 30, 20, 2, 2, "ワンルーム"),
	("八王子市", 60, 0, 10, 0, 5, "2LDK"),  # age 0 and floor 0 exercise the zero-as-missing path
]


def make_attrs(muni, area, age, walk, floor, stories, madori):
	return {"municipality": muni, "area_m2": area, "age_years": age, "walk_min_nearest": walk,
			"floor_min": floor, "stories_above": stories, **dict(zip(ROOM_FIELDS, parse_rooms(madori)))}


@pytest.fixture(params=CASES, ids=[c[0] + "-" + c[6] for c in CASES])
def attrs(request):
	return make_attrs(*request.param)


def test_contributions_plus_bias_equal_raw_log_prediction(attrs):
	from src.explain import top_drivers, _q50_contributions

	contribs, bias, raw = _q50_contributions(attrs)
	assert len(contribs) == 63  # 11 numeric/flag columns + 52 municipality one-hot columns
	assert abs(sum(contribs.values()) + bias - raw) < 1e-4
	out = top_drivers(attrs, k=len(GROUPS))
	assert out["bias"] == pytest.approx(bias) and out["raw"] == pytest.approx(raw)


def test_all_groups_reconstruct_the_estimate(attrs):
	"""prod(1 + effect) over every group, times exp(bias), gives the q50 estimate (multiplicative).

	Relative tolerance 1e-4: XGBoost computes contributions in float32, and a ~1e-5 log error is
	worth ~¥10-20 at ¥900k, so a fixed-yen tolerance would be wrong for large rents."""
	from src.explain import top_drivers
	from src.predict import valuate

	out = top_drivers(attrs, k=len(GROUPS))
	factor = np.prod([1 + pct / 100 for _, pct in out["drivers"]])
	assert np.expm1(out["bias"] + np.log(factor)) == pytest.approx(valuate(attrs)["estimate"], rel=1e-4)


def test_municipality_appears_exactly_once_and_no_raw_names(attrs):
	from src.explain import top_drivers

	groups = [g for g, _ in top_drivers(attrs, k=len(GROUPS))["drivers"]]
	assert groups.count("municipality") == 1
	assert set(groups) == GROUPS
	assert not any("__" in g or g.startswith("cat") for g in groups)


def test_bias_is_returned_separately_not_as_a_driver(attrs):
	from src.explain import top_drivers

	out = top_drivers(attrs, k=100)  # ask for more than exist, so nothing is hidden by slicing
	assert {g for g, _ in out["drivers"]} == GROUPS and len(out["drivers"]) == len(GROUPS)
	assert np.isfinite(out["bias"])


def test_sorted_by_absolute_effect_and_k_respected(attrs):
	from src.explain import top_drivers

	drivers = top_drivers(attrs, k=5)["drivers"]
	assert len(drivers) == 5
	effects = [abs(e) for _, e in drivers]
	assert effects == sorted(effects, reverse=True)
	assert all(isinstance(e, float) and np.isfinite(e) and e > -100 for _, e in drivers)


def test_works_with_models_only(monkeypatch, tmp_path):
	"""Public demo: no data/ folder, only the committed models."""
	monkeypatch.setenv(ENV_VAR, str(tmp_path))
	from src.explain import top_drivers

	assert len(top_drivers(make_attrs(*CASES[0]), k=5)["drivers"]) == 5


def test_bad_input_raises_like_valuate():
	from src.explain import top_drivers

	with pytest.raises(ValueError):
		top_drivers({"municipality": "世田谷区", "area_m2": 0})
