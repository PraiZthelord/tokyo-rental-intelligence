"""Where the app looks for its local, gitignored data.

The listing-level files are not in the public repo, so the app checks for them and hides the
comparables and the recommender when they are missing (that is what "demo mode" means).
Set TRI_DATA_DIR to point the app at another data folder (used by the smoke tests).
"""

import os
from pathlib import Path

PROJECT_ROOT = Path(__file__).resolve().parents[1]
ENV_VAR = "TRI_DATA_DIR"


def data_dir() -> Path:
	override = os.environ.get(ENV_VAR)
	return Path(override) if override else PROJECT_ROOT / "data"


def listings_path() -> Path:
	return data_dir() / "interim" / "listings_parsed_v7.csv"


def valuation_path() -> Path:
	return data_dir() / "interim" / "valuation_table.csv"


def data_available(path: Path) -> bool:
	return Path(path).exists()
