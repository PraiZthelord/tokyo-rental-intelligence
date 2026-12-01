"""Main factors behind one estimate: XGBoost contributions of the q50 model, grouped by input.

The q50 model predicts LOG rent, so each contribution is additive in log space and multiplicative
on rent. A group's effect is reported as expm1(sum of its contributions) * 100, i.e. the percent
change relative to the model's baseline (the bias term, a typical listing). Effects describe how
the model used each feature for this estimate; they are not causes of rent.

Only the committed models are needed (no data/ folder), so this works in the public demo.
"""

import numpy as np
import xgboost as xgb

from src.predict import _input_frame, _load_artifacts

# Preprocessed feature name (from the pipeline's ColumnTransformer) -> display group.
GROUP_OF = {
	"num__area_m2": "area",
	"num__age_years": "age",
	"num__floor_min": "floor",
	"num__stories_above": "stories",
	"num__walk_min_nearest": "walk",
	"num__n_rooms": "layout",
	"num__has_L": "layout",
	"num__has_D": "layout",
	"num__has_K": "layout",
	"num__has_S": "layout",
	"num__is_1R": "layout",
}
ONE_HOT_PREFIXES = {"cat__municipality_": "municipality"}


def _group(name):
	if name in GROUP_OF:
		return GROUP_OF[name]
	for prefix, group in ONE_HOT_PREFIXES.items():
		if name.startswith(prefix):
			return group
	raise KeyError(f"no display group for model feature {name!r}")


def _q50_contributions(attrs):
	"""Return (contributions per preprocessed feature, bias, raw log prediction) for the q50 model."""
	artifacts = _load_artifacts()
	pipeline = artifacts["q50"]
	frame = _input_frame(attrs, artifacts["cal"])
	pre, reg = pipeline.named_steps["pre"], pipeline.named_steps["reg"]
	# Keep the matrix sparse, exactly as the pipeline passes it to XGBoost: unstored zeros are
	# "missing" for this model. Densifying would send zeros down different tree branches.
	X = pre.transform(frame)
	values = reg.get_booster().predict(xgb.DMatrix(X), pred_contribs=True)[0]
	raw = float(np.asarray(pipeline.predict(frame)).reshape(-1)[0])
	return dict(zip(pre.get_feature_names_out(), values[:-1])), float(values[-1]), raw


def top_drivers(attrs, k=5):
	"""Top-k feature groups by absolute effect on the estimate.

	Returns {"drivers": [(group, effect_pct), ...], "bias": log baseline, "raw": log prediction},
	effect_pct = expm1(summed log contributions of the group) * 100.
	"""
	contribs, bias, raw = _q50_contributions(attrs)
	totals = {}
	for name, value in contribs.items():
		group = _group(name)
		totals[group] = totals.get(group, 0.0) + float(value)
	drivers = sorted(
		((group, float(np.expm1(total) * 100)) for group, total in totals.items()),
		key=lambda item: abs(item[1]),
		reverse=True,
	)
	return {"drivers": drivers[:k], "bias": bias, "raw": raw}
