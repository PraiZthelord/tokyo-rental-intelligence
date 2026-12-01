import ast
import string
from pathlib import Path

import pytest

from app.i18n import TEXT, t

ROOT = Path(__file__).resolve().parents[1]
APP_FILES = sorted(p for p in (ROOT / "app").glob("*.py") if p.name != "i18n.py")


def test_same_keys():
	assert TEXT["en"].keys() == TEXT["ja"].keys()


def test_no_empty_values():
	for language in ("en", "ja"):
		assert all(isinstance(value, str) and value for value in TEXT[language].values())


def test_missing_key_raises():
	with pytest.raises(KeyError):
		t("en", "nope")


def test_no_forbidden_words():
	assert all(
		word not in value.lower()
		for value in TEXT["en"].values()
		for word in ("overpriced", "underpriced", "bargain", "deal")
	)


def _literal_keys(node):
	"""String literals a t() key argument can evaluate to (constants and both if/else branches)."""
	if isinstance(node, ast.Constant) and isinstance(node.value, str):
		return {node.value}
	if isinstance(node, ast.IfExp):
		return _literal_keys(node.body) | _literal_keys(node.orelse)
	return set()


def _scan_app():
	"""Return (keys passed literally to t(), string values of dict literals) across app/*.py.

	Parsing the AST covers both quote styles and t() calls inside f-strings. Dict values are
	included so that mappings like {"above": "label_above"} later passed as t(lang, key) count.
	"""
	literal, dict_values = set(), set()
	for path in APP_FILES:
		for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
			if isinstance(node, ast.Call) and getattr(node.func, "id", None) == "t" and len(node.args) >= 2:
				literal |= _literal_keys(node.args[1])
			elif isinstance(node, ast.Dict):
				dict_values |= {v.value for v in node.values if isinstance(v, ast.Constant) and isinstance(v.value, str)}
	return literal, dict_values


def test_scan_covers_main_and_map_tab():
	names = {p.name for p in APP_FILES}
	assert {"main.py", "map_tab.py"} <= names


def test_all_used_keys_exist():
	literal, _ = _scan_app()
	assert literal, "no t() calls found"
	for language in ("en", "ja"):
		missing = sorted(literal - set(TEXT[language]))
		assert not missing, f"keys used in app/ but missing from {language}: {missing}"


def test_no_unused_keys():
	literal, dict_values = _scan_app()
	unused = sorted(set(TEXT["en"]) - literal - dict_values)
	assert not unused, f"keys defined in i18n.py but never used in app/: {unused}"


def _placeholders(text):
	return {field for _, field, _, _ in string.Formatter().parse(text) if field is not None}


def test_placeholders_match():
	mismatched = {
		key: (_placeholders(TEXT["en"][key]), _placeholders(TEXT["ja"][key]))
		for key in TEXT["en"]
		if _placeholders(TEXT["en"][key]) != _placeholders(TEXT["ja"][key])
	}
	assert not mismatched, mismatched


@pytest.mark.parametrize("key", ["comparables_unavailable", "recommender_unavailable"])
def test_demo_notices_address_visitors(key):
	en, ja = TEXT["en"][key], TEXT["ja"][key]
	assert "public demo" in en and "private listing-level data" in en, en
	assert "公開デモ" in ja and "非公開" in ja, ja
	assert "clone" not in en.lower() and "クローン" not in ja


def test_stories_label_matches_factor_name_in_japanese():
	assert TEXT["ja"]["stories_above"] == TEXT["ja"]["factor_stories"] == "建物の階数"


def test_map_credit_names_boundary_source():
	en, ja = TEXT["en"]["map_credit"], TEXT["ja"]["map_credit"]
	assert "Global Map Japan © Geospatial Information Authority of Japan" in en, en
	assert "地球地図日本 © 国土地理院" in ja, ja
	assert "dataofjapan/land" in en and "dataofjapan/land" in ja
	assert "TODO" not in en and "being confirmed" not in en and "確認中" not in ja
