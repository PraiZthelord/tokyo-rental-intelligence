English | [日本語](README.ja.md)

[![tests](https://github.com/PraiZthelord/tokyo-rental-intelligence/actions/workflows/tests.yml/badge.svg)](https://github.com/PraiZthelord/tokyo-rental-intelligence/actions/workflows/tests.yml)

# Tokyo Rental Intelligence

Tokyo Rental Intelligence estimates a reasonable monthly rent for a Tokyo rental from its
municipality, floor area, building age, walk time to the nearest station, floor, number of stories
and layout (madori). The model is XGBoost, trained on 183,490 deduplicated listings and validated
with grouped cross-validation so that near-identical listings never sit on both sides of a split.
For each property the app returns an estimate, a calibrated 80% prediction interval and,
if you enter an asking rent, where that rent sits relative to the model's expected range.
The app never labels a listing "overpriced". It is a Streamlit app in English and Japanese, and
the analysis behind it (hypotheses written down before testing, including the ones that failed) is
logged in [docs/decision.md](docs/decision.md) and [docs/hypotheses.md](docs/hypotheses.md).

Under each estimate, "Main factors" lists the 5 input groups the model leaned on most, as percent
effects relative to the model's baseline (XGBoost contributions; they describe the model, not causes of rent).

**Live demo:** https://tokyo-rental-intelligence.streamlit.app

![Predictor tab with an estimate, its prediction interval and the main factors](docs/img/predictor.png)
*Predictor (live demo): estimate, calibrated prediction interval and main factors for one apartment.*

![Map tab with median rent by municipality and one municipality selected](docs/img/map.png)
*Map (live demo): median rent by municipality, with one municipality selected.*

![Recommender tab showing its filters and table column headers](docs/img/recommender_local.png)
*Recommender (local only): not in the public demo because it uses private listing-level data; the screenshot shows the filters and column headers only.*

## Public demo vs local

| Feature | Public demo | Local, with the private data |
|---|---|---|
| Predictor: estimate, 80% interval, position vs asking rent | Yes | Yes |
| Map: median rent and rent per m² by municipality | Yes | Yes |
| Comparables (similar listings) under the prediction | No | Yes |
| Recommender tab | No | Yes |

The public demo needs only files committed to this repo: the quantile models
(`models/xgb_q10/q50/q90.joblib`), `models/calibration.json`, aggregate municipality statistics
(`app/data/municipality_stats.csv`) and simplified boundaries (`app/data/tokyo_simplified.geojson`).

Comparables and the recommender work on listing-level data (`data/interim/listings_parsed_v7.csv`
and `data/interim/valuation_table.csv`). That data comes from listings scraped from a rental
portal and is kept private, so it is gitignored. `app/main.py` checks whether those files exist.
When they are missing, the app shows a notice in their place and the predictor and map keep
working.

## Results

All numbers come from [docs/decision.md](docs/decision.md) and are in yen.

**Validation design.** 5-fold `GroupKFold` on `group_coarse` = municipality | town | stories above |
stories below (22,843 groups). 20.1% of rows are look-alikes, identical in every field except the
listing ID, and the title-based building key under-merges: the same tower can appear under a named
title and an auto-generated one. A random split therefore leaks. The coarse key over-merges, which
is the safe direction. All preprocessing runs inside pipelines fitted on each training fold.

**MAE by model family (GroupKFold).**

| Model | MAE |
|---|---|
| Dummy (median) | 37,948 ± 948 |
| Municipality median | 32,186 ± 831 |
| Linear regression | 20,276 ± 499 |
| Linear (log area + log target) | 12,924 ± 483 |
| Nearest-neighbour comparables (k=10, same municipality) | 12,488 |
| Random Forest (defaults) | 12,108 ± 243 |
| XGBoost (defaults) | 11,303 ± 200 |
| XGBoost + madori features | 11,179 |
| XGBoost + madori, tuned (25-trial random search) | 10,967 |

The tuned score is slightly optimistic because the parameters were selected on the same folds.
Relative error is about 8% across most price, area and region bands. Absolute error grows with
rent, and large units (>80 m²) and the luxury tail are the hardest.

**Random KFold vs GroupKFold (MAE).**

| Model | KFold (shuffled) | GroupKFold | Gap |
|---|---|---|---|
| Dummy (median) | 37,946 ± 362 | 37,948 ± 948 | ~0 |
| Linear regression | 20,188 ± 101 | 20,276 ± 499 | 88 (noise) |
| Random Forest | 7,240 ± 92 | 12,108 ± 243 | +4,868 (+67%) |
| XGBoost | 9,691 ± 136 | 11,303 ± 200 | +1,612 (+17%) |

A random split makes the tree models look better than they are, and it flips the ranking: RF wins
under KFold, XGBoost under GroupKFold. Model choice uses GroupKFold.

**80% interval coverage, before and after calibration** (quantile XGBoost on log rent with the
tuned parameters, Mondrian conformal calibration by predicted-price band; measured out of fold
under GroupKFold, so the calibration never saw the rows it is scored on;
`notebooks/10_calibration_tuned.ipynb`):

| Slice | Before | After |
|---|---|---|
| Overall | 74.1% | 79.6% |
| Predicted rent <80k | 75.1% | 79.5% |
| Predicted rent 80-150k | 75.5% | 79.8% |
| Predicted rent >150k | 64.8% | 79.3% |
| True rent >150k | 62.1% | 74.2% |
| Area >80 m² | 65.7% | 75.2% |
| Town/village (n=317) | 39.8% | 48.6% |
| Median interval width (% of estimate) | 29.2% | 33.0% |

"Before" is the same tuned quantile models fitted on the full training fold, without the
conformal adjustment. Coverage after calibration ranges from 77.3% to 80.8% across folds. An
earlier run with untuned quantile models reached 80.2% after calibration with a median width of
40.2%, so tuning gives narrower intervals at about the same coverage.

Conformal calibration guarantees coverage by predicted band, not by true rent. Town/village
listings and large units are not fixed by price-band calibration, so the app labels them as low
confidence. The shipped `models/calibration.json` uses the same procedure on a single grouped
80/20 split of all rows. Recomputing it on that split gives values within 0.0004 of the shipped
ones, so it was kept unchanged.

![Median rent by walk time to the nearest station](docs/walk_vs_rent.png)

## Hypotheses (H1–H11)

Each prediction and success criterion was written down before the test. Full detail is in
[docs/hypotheses.md](docs/hypotheses.md).

| # | Hypothesis | Outcome |
|---|---|---|
| H1 | Walk time affects rent nonlinearly | Detectable but negligible: walk spline −27 MAE (−0.2%) on the linear model; 5/10/15-min threshold flags do not help. |
| H2 | Structured madori adds information beyond floor area | Weakly supported: −123 ± 94 MAE, 5/5 folds (~1.1%) with XGBoost. Not yet confirmed with repeated shuffles. |
| H3 | New builds (新築) carry a premium beyond age 0 vs 1 | Not supported: raw median ¥108,000 (新築) vs ¥115,000 (1 year); `is_new` ablation +17 ± 34, 2/5 folds. |
| H4 | A step at ~45 years (1981 seismic code) beyond a smooth age curve | Not detected: age is strongly nonlinear (spline −159), but the 45-year flag adds nothing beyond it. Low power (4% of rows), approximate ages, untestable for XGBoost. |
| H5 | Random-split CV overstates performance vs grouped CV | Supported, strongly for trees: RF +67%, XGBoost +17%, linear ≈ noise. |
| H6 | Multiple station access adds information beyond nearest walk time | Not supported: −54 ± 161, 3/5 folds (noise). |
| H7 | A log target helps | Linear: only together with log area (20,276 → 12,924); log target alone blew up on very large units. XGBoost: 11,303 → 11,042, about 1.3× fold std, not decisive. |
| H8 | Deposit and key money leak the target | Confirmed: 90.0% / 90.1% are exactly 1 month of rent. Excluded from features. |
| H9 | The 新築 rent gap is explained by location mix | **Pending** (not yet run). |
| H10 | Bus/car-only listings rent differently from walkable ones | **Pending** (not yet run). |
| H11 | Tree models beat linear models under grouped CV | Supported: XGBoost 11,303 and RF 12,108 vs linear 20,276. |

## Limitations

- Renovation, orientation, structure type and negotiation room are not in the data.
- Asking rents only, not agreed rents.
- No listings from the island municipalities or 檜原村, so the model does not cover them.
  Municipalities with few listings are greyed out on the map.
- `group_coarse` can still leak slightly (the same building recorded under a different town or
  stories value), so grouped scores may be mildly optimistic.
- Comparables in the local app use all rows, so they are not out-of-sample. The honest accuracy
  figures are the CV numbers above.

## Known gaps

- Interval coverage is below the 80% target for units over 80 m² (75.2%), true rents above
  ¥150k (74.2%) and town/village listings (48.6%, n=317).

## How to run and test

Use one virtual environment, `.venv` in the project folder, created with **Python 3.12 or 3.13**
(XGBoost 3.4.1 needs Python 3.12 or newer). Run the app, the tests **and the notebooks** with this
venv: the tests check that the installed scikit-learn is the version the models were saved with,
so a different interpreter (for example a global Python) fails them.

```bash
py -3.13 -m venv .venv                 # macOS/Linux: python3.13 -m venv .venv
# Windows: .venv\Scripts\activate    macOS/Linux: source .venv/bin/activate
pip install -r requirements-dev.txt    # development: app, tests and notebooks
# or: pip install -r requirements.txt  # app only (what the deployment installs)

python -m streamlit run app/main.py
python -m pytest
python -m jupyter lab                  # notebooks, using this venv's kernel
```

- XGBoost: `requirements-dev.txt` installs the full, GPU-capable `xgboost` (notebooks 07, 08 and
  10 train with `device="cuda"`); `requirements.txt`, used by the deployment and CI, installs
  `xgboost-cpu`. Both are version 3.4.1 and load the same model files. Never install both in one
  environment.
- CI (`.github/workflows/tests.yml`) runs `pytest -q` on Python 3.13 with `requirements.txt` plus
  pytest only, without `data/`.

Without `data/interim/`, the app runs in the same mode as the public demo. The notebooks in
`notebooks/` (01 audit → 10 calibration check) need the private raw data and will not run from a
clone.

## Data and privacy

The listing data was scraped from a rental portal. The raw file, listing URLs, listing IDs,
titles and building keys are not published. The repo contains only code, trained models,
municipality-level aggregates and simplified boundaries. Notebooks that displayed listing rows
are committed without outputs. `tests/test_public_repo.py` fails if a `data/` file, an
unexpected model file, a listing URL or ID, or notebook output from those notebooks is tracked.

## Credits

- Listing data: derived from SUUMO rental listings (not redistributed).
- Municipal boundaries: Global Map Japan © Geospatial Information Authority of Japan (https://www.gsi.go.jp/kankyochiri/gm_jpn.html), used under the GSI Content Terms of Use (PDL1.0), as converted by dataofjapan/land (https://github.com/dataofjapan/land, `tokyo.geojson`). Simplified and filtered (island municipalities and the unassigned area removed) by the author of this project; not produced by GSI.
- Built with pandas, NumPy, scikit-learn, XGBoost, Streamlit and Plotly.
