"""App-layer translation of English text produced by src/."""

import re
from pathlib import Path

import pytest

from app.ui_text import COLUMN_KEYS, NOTE_PATTERNS, translate_note, translate_table
from src.recommender import recommend
from tests.test_recommend import make_val

ROOT = Path(__file__).resolve().parents[1]
ASCII_WORD = re.compile(r"[A-Za-z]{2,}")

# One example of every sentence src/recommender.recommend() can emit, formatted as it formats them.
SAMPLES = [
	"Dropped 3 low-confidence row(s).",
	"Excluded 12 listing(s) with a gap beyond 30% (likely model error).",
	"Dropped 2 duplicate look-alike row(s).",
	"max_walk removed 45% of candidates.",
	"Ranked by relatively low asking rent vs similar listings, walk, age and area.\nNot a guarantee of a good deal.",
	"No listings remain after applying the requested filters and safeguards.",
]


@pytest.mark.parametrize("sample", SAMPLES)
def test_each_sentence_translated_to_japanese(sample):
	ja = translate_note("ja", sample)
	assert not ASCII_WORD.search(ja), ja


def test_numbers_and_filter_name_carried_over():
	ja = translate_note("ja", "Excluded 12 listing(s) with a gap beyond 30% (likely model error). max_walk removed 45% of candidates.")
	assert "12" in ja and "30%" in ja and "45%" in ja and "駅徒歩の上限" in ja


def test_english_output_is_rewritten_without_deal_wording():
	en = translate_note("en", " ".join(SAMPLES))
	assert "deal" not in en.lower() and "max_walk" not in en


def test_english_notes_state_comparison_and_direction():
	ranking = translate_note("en", SAMPLES[4])
	assert "model's estimate" in ranking and "similar listings" not in ranking
	gap = translate_note("en", SAMPLES[1])
	assert gap == "Excluded 12 listing(s) priced more than 30% below the estimate (likely model error)."
	gap_ja = translate_note("ja", SAMPLES[1])
	assert "推定値より 30% を超えて低い" in gap_ja and "12 件" in gap_ja


def test_gap_direction_matches_recommender():
	"""The gap note says 'below' because recommend() drops listings whose asking rent is
	more than max_gap under the estimate: gap = (estimate - price) / estimate > max_gap."""
	src = (ROOT / "src" / "recommender.py").read_text(encoding="utf-8")
	assert '(pd.to_numeric(frame["estimate"], errors="coerce") - pd.to_numeric(frame["Price_yen"], errors="coerce"))' in src
	assert "extreme = gap > abs(max_gap)" in src


def test_unknown_text_passes_through():
	assert translate_note("ja", "Something new.") == "Something new."


def test_templates_still_exist_in_recommender():
	"""Fails if src/recommender.py rewords a note, so the patterns above get updated too."""
	src = (ROOT / "src" / "recommender.py").read_text(encoding="utf-8")
	for fragment in [
		"low-confidence row(s).",
		"listing(s) with a gap beyond",
		"(likely model error).",
		"duplicate look-alike row(s).",
		"% of candidates.",
		"Ranked by relatively low asking rent vs similar listings, walk, age and area.",
		"Not a guarantee of a good deal.",
		"No listings remain after applying the requested filters and safeguards.",
	]:
		assert fragment in src, fragment
	assert len(NOTE_PATTERNS) == 6


@pytest.mark.parametrize("prefs", [{}, {"max_rent": 85000, "max_walk": 10}, {"max_rent": 10000}])
def test_end_to_end_recommend_note_is_japanese(prefs):
	val = make_val()
	val.loc[0, "confidence"] = "low"
	_, note = recommend(val, prefs)
	ja = translate_note("ja", note)
	assert ja and not ASCII_WORD.search(ja), (note, ja)


def test_every_recommender_column_has_a_header_key():
	out, _ = recommend(make_val(), {})
	assert set(out.columns) <= set(COLUMN_KEYS), sorted(set(out.columns) - set(COLUMN_KEYS))


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_table_headers_translated_and_unique(lang):
	out, _ = recommend(make_val(), {})
	shown = translate_table(lang, out)
	assert not set(out.columns) & set(shown.columns)
	assert shown.columns.is_unique
	assert len(shown) == len(out)


def test_table_position_values_translated_in_japanese():
	out, _ = recommend(make_val(), {})
	shown = translate_table("ja", out)
	values = set(shown.iloc[:, list(out.columns).index("position")])
	assert values and not any(ASCII_WORD.search(v) for v in values), values
	assert not any(ASCII_WORD.search(c) for c in shown.columns), list(shown.columns)


def test_every_explain_group_has_a_factor_key():
	from app.ui_text import FACTOR_KEYS
	from src.explain import GROUP_OF, ONE_HOT_PREFIXES
	assert set(GROUP_OF.values()) | set(ONE_HOT_PREFIXES.values()) == set(FACTOR_KEYS)


@pytest.mark.parametrize("lang", ["en", "ja"])
def test_format_drivers_signed_percent(lang):
	from app.ui_text import format_drivers
	lines = format_drivers(lang, [("municipality", 11.84), ("area", -4.8), ("walk", 0.04)])
	assert lines[0].endswith(": +11.8%") and lines[1].endswith(": -4.8%") and lines[2].endswith(": +0.0%")
	assert "¥" not in "".join(lines)
	if lang == "ja":
		assert lines[0].startswith("市区町村") and not ASCII_WORD.search("".join(lines))
