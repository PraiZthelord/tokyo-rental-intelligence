"""Translate text that src/ produces in English into keyed i18n messages.

src/recommender.py stays language-agnostic; its English notes are matched here and
replaced by messages from app/i18n.py.
"""

import re

from app.i18n import t

# src/explain.py group names -> display keys for the "Main factors" list.
FACTOR_KEYS = {
	"area": "factor_area",
	"age": "factor_age",
	"floor": "factor_floor",
	"stories": "factor_stories",
	"walk": "factor_walk",
	"layout": "factor_layout",
	"municipality": "factor_municipality",
}


def format_drivers(lang, drivers):
	"""Lines like 'Area: +12.3%' for top_drivers() output (signed percent, never yen)."""
	return [f"{t(lang, FACTOR_KEYS[group])}: {effect:+.1f}%" for group, effect in drivers]


FILTER_KEYS = {
	"max_rent": "rec_filter_max_rent",
	"min_area": "rec_filter_min_area",
	"madori": "rec_filter_madori",
	"municipalities": "rec_filter_municipalities",
	"max_walk": "rec_filter_max_walk",
	"max_age": "rec_filter_max_age",
}

# Each pattern mirrors one sentence built in src/recommender.recommend(), mapped to its i18n key.
NOTE_KEYS = {
	r"Dropped (?P<n>\d+) low-confidence row\(s\)\.": "rec_note_low_conf",
	r"Excluded (?P<n>\d+) listing\(s\) with a gap beyond (?P<pct>\d+)% \(likely model error\)\.": "rec_note_gap",
	r"Dropped (?P<n>\d+) duplicate look-alike row\(s\)\.": "rec_note_dupes",
	r"(?P<filter>\w+) removed (?P<pct>\d+)% of candidates\.": "rec_note_filter",
	r"Ranked by relatively low asking rent vs similar listings, walk, age and area\.\s*Not a guarantee of a good deal\.": "rec_note_ranking",
	r"No listings remain after applying the requested filters and safeguards\.": "rec_note_empty",
}
NOTE_PATTERNS = [(re.compile(pattern), key) for pattern, key in NOTE_KEYS.items()]


# Output columns of src/recommender.recommend() -> header keys.
COLUMN_KEYS = {
	"Price_yen": "asking_rent",
	"estimate": "estimated_monthly_rent",
	"lo": "col_lo",
	"hi": "col_hi",
	"position": "position",
	"gap_pct": "gap",
	"walk_min_nearest": "walk_min_nearest",
	"age_years": "age_years",
	"area_m2": "area_m2",
	"municipality": "municipality",
	"layout": "layout",
	"n_rooms": "col_n_rooms",
	"score": "col_score",
	"units_in_building": "col_units",
}
POSITION_KEYS = {"above": "pos_above", "within": "pos_within", "below": "pos_below"}


def translate_table(lang, frame):
	"""Copy of the recommender table with translated headers and position values."""
	out = frame.copy()
	if "position" in out:
		out["position"] = out["position"].map(lambda v: t(lang, POSITION_KEYS[v]) if v in POSITION_KEYS else v)
	return out.rename(columns={col: t(lang, key) for col, key in COLUMN_KEYS.items() if col in out})


def _render(lang, key, groups):
	params = dict(groups)
	if "filter" in params:
		name = params["filter"]
		params["filter"] = t(lang, FILTER_KEYS[name]) if name in FILTER_KEYS else name
	return t(lang, key).format(**params)


def translate_note(lang, note):
	"""Return the recommender note in `lang`. Unrecognised text is passed through unchanged."""
	parts, pos, note = [], 0, note or ""
	while pos < len(note):
		if note[pos].isspace():
			pos += 1
			continue
		for pattern, key in NOTE_PATTERNS:
			match = pattern.match(note, pos)
			if match:
				parts.append(_render(lang, key, match.groupdict()))
				pos = match.end()
				break
		else:
			starts = [m.start() for p, _ in NOTE_PATTERNS if (m := p.search(note, pos + 1))]
			end = min(starts, default=len(note))
			parts.append(note[pos:end].strip())
			pos = end
	return " ".join(part for part in parts if part)
