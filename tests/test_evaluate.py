"""evaluate_model on a tiny synthetic dataset: grouped folds, the overlap guard, return shapes."""

import numpy as np
import pandas as pd
import pytest
from sklearn.dummy import DummyRegressor
from sklearn.model_selection import GroupKFold, KFold

from src.evaluate import evaluate_model


@pytest.fixture
def data():
	rng = np.random.default_rng(0)
	n_groups, per_group = 10, 4
	groups = pd.Series(np.repeat([f"g{i}" for i in range(n_groups)], per_group), name="group")
	X = pd.DataFrame({"x": rng.normal(size=len(groups))})
	y = pd.Series(50_000 + 1_000 * rng.normal(size=len(groups)), name="Price_yen")
	return X, y, groups


class RecordingSplitter:
	"""Wraps a splitter and keeps the folds it yields, so the test can inspect them."""

	def __init__(self, inner):
		self.inner, self.folds = inner, []

	def split(self, X, y=None, groups=None):
		for train_idx, test_idx in self.inner.split(X, y, groups):
			self.folds.append((train_idx, test_idx))
			yield train_idx, test_idx


def test_group_kfold_folds_are_group_disjoint(data):
	X, y, groups = data
	splitter = RecordingSplitter(GroupKFold(n_splits=5))
	evaluate_model(DummyRegressor(), X, y, splitter, groups)
	assert len(splitter.folds) == 5
	for train_idx, test_idx in splitter.folds:
		assert set(groups.iloc[train_idx]).isdisjoint(groups.iloc[test_idx])


@pytest.mark.filterwarnings("ignore:The groups parameter is ignored by KFold")
def test_overlapping_group_split_fails(data):
	# A shuffled KFold puts rows of the same group on both sides, which the guard must catch.
	X, y, groups = data
	with pytest.raises(AssertionError, match="overlap"):
		evaluate_model(DummyRegressor(), X, y, KFold(n_splits=5, shuffle=True, random_state=0), groups)


def test_return_shapes_and_types(data):
	X, y, groups = data
	fold_df, summary = evaluate_model(DummyRegressor(), X, y, GroupKFold(n_splits=5), groups)
	assert isinstance(fold_df, pd.DataFrame)
	assert fold_df.shape == (5, 3) and list(fold_df.columns) == ["mae", "rmse", "r2"]
	assert all(np.issubdtype(dtype, np.floating) for dtype in fold_df.dtypes)
	assert (fold_df["mae"] >= 0).all() and (fold_df["rmse"] >= fold_df["mae"]).all()
	assert set(summary) == {"mae_mean", "mae_std", "rmse_mean", "rmse_std", "r2_mean", "r2_std"}
	assert summary["mae_mean"] == pytest.approx(fold_df["mae"].mean())
