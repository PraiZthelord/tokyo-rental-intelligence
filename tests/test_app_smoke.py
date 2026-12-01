"""Streamlit smoke tests for app/main.py with streamlit.testing.v1.AppTest.

Every test points TRI_DATA_DIR at an empty temp folder, so the app runs exactly as the public
demo does (no listing-level data) whatever exists in data/ on this machine. The predictor uses
the committed models; the module is skipped if they are missing.
"""

from pathlib import Path

import pytest

from app.data_paths import ENV_VAR
from app.i18n import t

ROOT = Path(__file__).resolve().parents[1]
MODELS = [ROOT / "models" / f"xgb_q{q}.joblib" for q in (10, 50, 90)] + [ROOT / "models" / "calibration.json"]

pytestmark = pytest.mark.skipif(
	not all(p.exists() for p in MODELS),
	reason="committed models (models/xgb_q*.joblib, calibration.json) are missing; app smoke tests skipped",
)


@pytest.fixture
def app(monkeypatch, tmp_path):
	from streamlit.testing.v1 import AppTest

	monkeypatch.setenv(ENV_VAR, str(tmp_path))  # empty: demo mode

	def start(lang):
		at = AppTest.from_file(str(ROOT / "app" / "main.py"), default_timeout=60)
		at.run()
		if lang != "en":
			at.radio[0].set_value(lang).run()
		assert not at.exception, [e.value for e in at.exception]
		return at

	return start


def _press(at, label):
	next(b for b in at.button if b.label == label).click()
	at.run()
	assert not at.exception, [e.value for e in at.exception]


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_demo_mode_renders_three_tabs_and_hides_recommender(app, lang):
	at = app(lang)
	assert [tab.label for tab in at.tabs] == [t(lang, "predictor"), t(lang, "recommender"), t(lang, "map")]
	assert t(lang, "recommender_unavailable") in [info.value for info in at.info]
	assert at.get("plotly_chart"), "map did not render"


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_predictor_shows_estimate_and_interval(app, lang):
	at = app(lang)
	_press(at, t(lang, "estimate_rent"))
	assert not at.error, [e.value for e in at.error]
	assert at.metric and at.metric[0].label == t(lang, "estimated_monthly_rent")
	assert at.metric[0].value.startswith("¥")
	texts = [m.value for m in at.markdown]
	assert any(s.startswith(t(lang, "interval_80") + ": ¥") for s in texts), texts
	# No listing data in demo mode, so comparables are reported as unavailable.
	assert t(lang, "comparables_unavailable") in [info.value for info in at.info]


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_predictor_shows_main_factors(app, lang):
	from app.ui_text import FACTOR_KEYS

	at = app(lang)
	_press(at, t(lang, "estimate_rent"))
	texts = [m.value for m in at.markdown]
	assert f"**{t(lang, 'factors_title')}**" in texts
	factor_list = next(s for s in texts if s.startswith("- "))
	lines = factor_list.splitlines()
	names = {t(lang, key) for key in FACTOR_KEYS.values()}
	assert len(lines) == 5
	assert all(line[2:].split(": ")[0] in names and line.endswith("%") for line in lines), lines
	assert t(lang, "factors_caption") in [c.value for c in at.caption]


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_invalid_area_shows_translated_error(app, lang):
	at = app(lang)
	next(n for n in at.number_input if n.label == t(lang, "area_m2")).set_value(0.0)
	_press(at, t(lang, "estimate_rent"))
	assert [e.value for e in at.error] == [t(lang, "area_positive")]
	assert not at.metric


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_map_listings_count_has_no_decimal(app, lang):
	at = app(lang)
	# The map's municipality selectbox starts empty (index=None); the sidebar one has a value.
	box = next(s for s in at.selectbox if s.label == t(lang, "map_select") and s.value is None)
	box.set_value("新宿区").run()
	assert not at.exception, [e.value for e in at.exception]
	counts = [m.value for m in at.metric if m.label == t(lang, "map_n")]
	assert len(counts) == 1, [m.label for m in at.metric]
	assert "." not in counts[0] and counts[0].replace(",", "").isdigit(), counts[0]
