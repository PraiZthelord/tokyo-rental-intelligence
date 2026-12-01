"""Data-path helpers behind the demo-mode guards in app/main.py."""

from pathlib import Path

from app import data_paths
from app.data_paths import ENV_VAR, data_available, data_dir, listings_path, valuation_path

ROOT = Path(__file__).resolve().parents[1]


def test_default_is_exactly_the_path_main_py_used_before(monkeypatch):
	"""Before the refactor, app/main.py used PROJECT_ROOT / "data" with
	PROJECT_ROOT = Path(__file__).resolve().parent.parent (evaluated in app/main.py)."""
	monkeypatch.delenv(ENV_VAR, raising=False)
	main_py = ROOT / "app" / "main.py"
	assert data_dir() == main_py.resolve().parent.parent / "data"
	assert listings_path() == main_py.resolve().parent.parent / "data" / "interim" / "listings_parsed_v7.csv"
	assert valuation_path() == main_py.resolve().parent.parent / "data" / "interim" / "valuation_table.csv"


def test_env_var_overrides_data_dir(monkeypatch, tmp_path):
	monkeypatch.setenv(ENV_VAR, str(tmp_path))
	assert data_dir() == tmp_path
	assert listings_path() == tmp_path / "interim" / "listings_parsed_v7.csv"
	assert valuation_path() == tmp_path / "interim" / "valuation_table.csv"


def test_empty_env_var_falls_back_to_default(monkeypatch):
	monkeypatch.setenv(ENV_VAR, "")
	assert data_dir() == data_paths.PROJECT_ROOT / "data"


def test_data_available(monkeypatch, tmp_path):
	monkeypatch.setenv(ENV_VAR, str(tmp_path))
	assert not data_available(listings_path())
	assert not data_available(valuation_path())
	(tmp_path / "interim").mkdir()
	listings_path().write_text("municipality\n", encoding="utf-8")
	assert data_available(listings_path())
	assert not data_available(valuation_path())
