# Decisions log

*Note (2026-12-01): placeholders in this log were filled on 2026-12-01 from notebook outputs and values stated elsewhere in the repo; entries marked "not recorded" could not be recovered.*

A running record of choices I made, what else I considered, and why.

## 2026-10-10: Raw data
- File: tokyo.csv
- Rows: (count)
- Source: (where you downloaded it)
- Downloaded: (date)
- Licensing note: SUUMO-derived. Raw data and listing URLs are not published in this repo.

## 2026-10-10: Modeling choices (to confirm after the data audit)
- Target: asking rent excluding admin fee
- Deposit and key money: kept out of model features (they are multiples of rent, so they leak the target)
- Grouping key for CV: (to decide after checking the URL `jnc` / `bc` values)

# Audit
## 2026-10-10: Manual audit 1 (raw file, nothing cleaned yet)

### Shape and missing values
- Shape: 191,508 rows x 13 columns
- `isna()` reports zero nulls in every column. This is misleading: missing data is stored as the string `-`, which `isna()` cannot see.

### Missing-value token `-`
| Column | Rows with `-` | Share of rows | Provisional meaning |
|---|---|---|---|
| Administrative Costs | 35,100 | 18.3% | Probably "no admin fee" (なし) |
| Deposit | 55,734 | 29.1% | Probably "none", to verify |
| Gratuity (key money) | 73,168 | 38.2% | Probably "none", to verify |

- Decision (provisional): treat `-` as 0 / none, not as missing. Verify by checking whether `-` clusters in old buildings or areas far from stations, which would support "none" over "missing". *not recorded*
- Deposit and gratuity are excluded from model features (they are multiples of rent and would leak the target).

### Column vocabularies
- **Building Age:** max 77 years (appears once; check if real or outlier *not recorded*). `新築` (brand new) is the most common value: 30,059 rows (15.7%). Plan: `is_new` flag, with age handled separately from 築1年 and up.
- **Stories Tall:** most common is 2階建 (54,555 rows). Unusual format exists, e.g. `地下1地上38階建` (basement + above ground), which needs its own parsing rule. count *not recorded*
- **Floor:** most common is 1階 (63,924 rows). Multi-floor units exist, e.g. `5-7階` and `1-2階`, which need min / max / is_multi_floor handling. count *not recorded*
- **Rooms:** most common is 1K (76,095 rows). Suffix vocabulary seen: K, DK, LDK, SK, SLDK, ワンルーム. Rare values like 8K (1 row) need a floor-area plausibility check. *not recorded*

### Duplicates
- Exact duplicate rows (extra copies): 8,002 = 4.2% of the data (`df.duplicated().sum()`).
- Rows involved in any duplicate group, originals included: 13,632 (`df.duplicated(keep=False).sum()`). This implies about 5,630 distinct listings appear more than once.
- Note: an earlier note said 24%. That was a miscalculation. The correct figure is 4.2%.
### jnc non-exact duplicates
- ~19 rows share a listing ID (`jnc`) with different contents.
- Differing columns (pairs): Stations 8, Building Age 3, Title 3, Floor 2, Rooms 1, Square Meters 1.
- Rule: drop exact duplicates (8,002). For non-exact repeats, keep first if only Stations/Age/Title differ; exclude both rows if Floor, Rooms, or Area differ (conflicting records).
- Affected rows: kept: *not recorded*, excluded: **10** *(source: dedup table, step 2, Manual Audit 2 below)*
- Note: Building Age differing across rows of one listing suggests listings may have been scraped on different dates, so the scrape date is not a single snapshot. Revisit before the 1981 threshold test.

### Listing identifiers (URL column)
- URL format: `.../jnc_<number>/?bc=<number>`
- `jnc` repeated values: 8,021. `bc` repeated values: 8,021. Both match each other and are close to the 8,002 exact-duplicate count.
- Conclusion: `jnc` and `bc` are both **listing IDs**, not building IDs. My earlier hypothesis that `jnc` was a building ID was wrong.
- About 19 rows share a listing ID but are not exact duplicates (20 rows flagged in the check). differing columns (pairs): **Stations 8, Building Age 3, Title 3, Floor 2, Rooms 1, Square Meters 1** *(source: "jnc non-exact duplicates" above)*
- Decision: building key will be a **composite** of normalized title + municipality/town + stories + age, plus the station string for auto-generated titles. After building it, check the number of distinct keys and the largest group sizes. **93,731 distinct keys, largest group 121** *(source: "Composite building key", 2026-10-15)*

### Listing titles
- Many titles are auto-generated in the form `<line> <station>駅 <N>階建 築<N>年`, which usually means an unnamed building. Named buildings (e.g. サンプルハイツ) are the minority. **63,609 auto-generated (34.7%), 119,881 named (65.3%)** *(source: titles note, 2026-10-15)*
- The age and stories in the title appear to match the Building Age and Stories Tall columns. *not recorded*

### Decisions made today
1. Never edit the raw file. All cleaning goes through code into `data/interim/`.
2. Deduplicate before any train / test split. Dedup rule: on listing ID (`jnc`), keep first occurrence. *(see "jnc non-exact duplicates" above: Floor/Rooms/Area conflicts excluded, other repeats keep first)*
3. `-` in deposit / gratuity / admin treated as "none" provisionally.
4. Building key is composite, since no ID identifies a building.
5. Target is asking rent excluding admin fee.

### Open questions
- [ ] What differs in the ~19 rows that share a listing ID but are not exact copies?
    -
- [ ] Does `-` cluster in old / remote listings (supports "none" over "missing")?
- [ ] Is the 77-year-old building real?
- [ ] How many titles are auto-generated vs named?
- [ ] What is the scrape date? (needed to anchor building age and the 1981 test)


🏠 Japanese Apartment Layouts: Quick Guide


Layout Codes (What the letters mean)

• ワンルーム (1R): One single room. The kitchen is inside your bedroom.
• K (Kitchen): Studio room. The kitchen is in a separate tiny room.
• DK (Dining-Kitchen): The kitchen area is big enough for a small dining table.
• LDK (Living-Dining-Kitchen): A large, modern open-plan living room and kitchen combined.
• S (Service Room): A bonus room. It lacks enough window light to legally be called a bedroom, but you can use it as one. (e.g., SLDK = 1 Bedroom + 1 Service Room + Living/Dining/Kitchen).
Note: The number before the letters tells you how many private bedrooms you have (e.g., a 2LDK has 2 bedrooms plus the main living area).




## 2026-10-11: Manual Audit 2 

### Dedup applied (notebook: 02_cleaning)
| Step | Rule | Before | After | Removed |
|---|---|---|---|---|
| 1 | Drop exact duplicate rows | 191,508 | 183,506 | 8,002 |
| 2 | Exclude `jnc` groups with Floor/Rooms/Area conflicts | 183,506 | 183,496 | 10 |
| 3 | Keep first row per `jnc` | 183,496 | 183,490 | 6 |

- Final: 183,490 rows (4.2% removed overall), saved to `data/interim/listings_dedup.csv`.
- Step 2 removed 10 rows, not the 8 I expected from 4 conflict groups, so some groups had 3 copies. *not recorded*
- Non-exact `jnc` repeats differed in: Stations, Building Age, Title, Floor, Rooms, Square Meters. Floor/Rooms/Area differences were treated as conflicting records.
- Building Age differs between rows of the same `jnc` in some groups, so the data was **not scraped on a single date**. Revisit before the 1981 threshold test.
- `jnc` and `bc` are both listing-level IDs. Not usable as building IDs.

### Yen parser (`parse_yen`)
- Handles `万円`, `円`, and `-` (returns None). Anything else returns "FAILED" so it is counted, not silently dropped.
- `round()` used after multiplying by 10,000 to avoid float errors (e.g. 5.45万 -> 54,500).
- Result: **0 failures** in Price, Administrative Costs, Deposit and Gratuity.

### Missing values (`-`) after dedup
| Column | `-` (None) | Share of 183,490 | Raw count before dedup |
|---|---|---|---|
| Price_yen | 0 | 0% | n/a |
| Administrative Costs_yen | 33,311 | 18.2% | 35,100 |
| Deposit_yen | 53,770 | 29.3% | 55,734 |
| Gratuity_yen | 70,493 | 38.4% | 73,168 |

- Price has no missing values, so every row has a target.
- Provisional: `-` means "none" for admin, deposit and gratuity. Test: gratuity: **median rent ¥69,000 with `-` vs ¥91,000 with key money** *(source: 2026-10-12 notes)*; age *not recorded*.

### describe() of parsed money columns
| | Price | Admin | Deposit | Gratuity |
|---|---|---|---|---|
| count | 183,490 | 150,179 | 129,720 | 112,997 |
| mean | 99,317 | 6,101 | 127,585 | 116,461 |
| min | 10,600 | 1 | 100 | 100 |
| median | 82,500 | 5,000 | 87,500 | 92,000 |
| max | 4,450,000 | 295,000 | 17,800,000 | 3,300,000 |

- Price is right-skewed (mean 99k vs median 82.5k). Plan: compare log(rent) with raw rent.

### Suspicious values (flagged, NOT removed yet)
- Admin min ¥1; deposit and gratuity min ¥100: not realistic fees. Count under ¥1,000: *not recorded*, *not recorded*.
- Price max ¥4,450,000 (about 50x the median). Inspect: **4SLDK, 365.51 m², a real luxury listing** *(source: top-rents note, 2026-10-12)*.
- Deposit max ¥17.8M and 24 months of rent; gratuity max 10 months. Count above 3 months: *not recorded*, *not recorded*. Count below 0.1 months: *not recorded*, *not recorded*.

### Deposit and gratuity in months of rent
- The 25th to 75th percentile is about 1 month for both. Typical deposit and key money is one month of rent. **90.0% of deposits and 90.1% of key money are exactly 1 month** *(source: docs/hypotheses.md, H8)*
- Confirms both are multiples of rent, so they stay out of the model features (target leakage).
- Note: the first describe() was misleading because a display format rounded values to whole numbers. Use unrounded values to read fractions like 0.5.

### Decisions today
1. Dedup rule above is final for now.
2. Money columns parsed; no rows removed for outliers yet. Outliers get `flag_` columns, and exclusion rules go in the cleaning table later with row counts.
3. Deposit and gratuity excluded from model features.

### Open questions
- [ ] Why admin = ¥1 and deposit/gratuity = ¥100? Look at those raw rows.
- [ ] What is the ¥4,450,000 listing?
- [ ] Does `-` in deposit/gratuity mean none (check rent and age of `-` rows)?
- [ ] Which `jnc` groups had 3 copies?



- Rows matching on all 12 visible columns (everything except listing ID and URL): 36,894 (20.1% of 183,490), counted with `keep=False`, so originals are included.
- Cannot tell identical units in one building apart from re-listings under a new ID. All kept, nothing dropped.
- Consequence: a random train/test split will likely be leaky, because twins can land on both sides. Use grouped CV on a building key, and compare random vs grouped scores (the gap is a planned finding).

**Group-size distribution** (groups of rows identical on all 12 visible columns, from `groupby(...).ngroup()`):

| Group size | Number of groups |
|---|---|
| 1 (no look-alike) | 146,596 |
| 2 | 11,530 |
| 3 | 2,131 |
| 4 | 775 |
| 5 | 293 |
| 6 | 164 |
| 7 | 80 |
| 8 | 27 |
| 9 | 36 |
| 10 | 17 |
| Largest group | 30 |

- Among look-alike groups, size 2 is the most common (11,530).
- The tail is small; the biggest group has 30 identical-looking listings.
- Open: inspect the group of 30 by eye (large complex with identical units, or a repeated posting?).

### Saved files
- `data/interim/listings_dedup.csv`: deduplicated only, no parsed columns (checkpoint).
- `data/interim/listings_parsed.csv`: deduplicated plus `_yen` columns and `lookalike_id`. Reload with `dtype={"jnc": str}`.
- Both are covered by `.gitignore`.




## 2026-10-11: Decisions

### Stories / property type
- `平屋`: 213 rows (0.12%)
- Parsed as `stories_above = 1`, `stories_below = 0`.
- The rent distribution for `平屋` is not clearly higher than the overall dataset: median ¥80,000, mean ¥96,704, range ¥39,000 to ¥350,000. This does not support the earlier assumption that houses would rent for more.
- Keep `is_hiraya` as a candidate feature, but only as a model feature to test in ablation; do not assume it helps.

### Floor parsing
- 997 rows (0.5%) are `-`, which is treated as a legitimate missing value rather than a parse failure.
- Basement floors are encoded as negative numbers: `B1階 -> -1`.
- Open-ended ranges like `1-階` are treated as multi-floor with `floor_max = floor_min` and flagged.
- Rare patterns `M9階` and `9B9階` are intentionally rejected as `FAILED` and then reviewed/flagged rather than silently coerced.
- Parser behavior confirmed on examples:
  - `"1階" -> (1, 1, 0)`
  - `"12階" -> (12, 12, 0)`
  - `"1-2階" -> (1, 2, 1)`
  - `"1-階" -> (1, 1, 1)`
  - `"B1階" -> (-1, -1, 0)`
  - `"B1-1階" -> (-1, 1, 1)`
  - `"-" -> (None, None, None)`
  - `"M1階"` and `"1B1階"` -> `FAILED`
- The floor parser passed the notebook tests with only 7 rows failing by design (`M2階` and `1B2階`), and the rest of the rows parsed successfully.
- `is_multi_floor` is now set on a subset of rows with range / multi-floor values; basement rows remain separate.

### Area parsing
- Built area parser: all rows parsed successfully; no failures.
- Distribution: count 183,490; mean 34.21 m²; median 26.90 m²; min 1.00 m²; max 562.63 m².
- The min and max are suspicious outliers and need a quick review, but they are not currently treated as parse errors.

### Building-age parsing
- Built building-age parser: no failures in the notebook test.
-- 新築 encoded as age_years = 0 plus is_new = 1 (domain decision: newly built, under about a year old). Not treated as continuous with 築1年; the flag lets the model learn any new-build premium.
- Check: median rent by age 0 vs 1: **¥108,000 (age 0) vs ¥115,000 (age 1)** *(source: H3 first look, 2026-10-12)*
- 4 rows had `築99年以上` ("99 years or older"; the site caps the displayed age). Encoded as age_years=99, is_new=0, age_is_lower_bound=1. Parser and test updated.
- Building age parser: 0 failures on 183,490 rows. 新築 → age_years=0, is_new=1 (28,963 rows, 15.8%). 4 rows had `築99年以上` (site caps the displayed age); encoded as age_years=99, is_new=0, age_is_lower_bound=1. Test updated to reject `築14年abc` instead.

### Summary of notebook direction
- Deduplication and value parsing are now the source of truth for the cleaning pipeline.
- Parsing rules are intentionally conservative: unknown rare floor formats are flagged rather than silently misparsed.
- Model features remain constrained by leakage rules: deposits and gratuity stay out, and parsing is done in code rather than by editing raw source files.

## 2026-10-12: Decisions
   - Stories: 0 failures after adding the 平屋 rule (213 rows → (1, 0)). The earlier 213 failures came from a parser version without that rule. Lesson: run failure counts before `to_numeric`, and re-run them after any reload.
   - Floor: 1,004 missing = 997 `-` + 7 unparsed (`M9階` ×5, `9B9階` ×2), left as missing on purpose.

   - H3 first look: median rent 新築 ¥108,000 vs 築1年 ¥115,000. Median area 27.17 vs 26.04 m². Median rent per m² ¥3,783 vs ¥4,177. No raw premium for 新築 (prediction not supported); size does not explain it. Likely location mix, untested. Decision: keep is_new, test in the ablation under grouped CV.
- Area flags: 777 rows under 10 m², 22 rows over 300 m². Flag only, none removed.


- Tiny fees (admin ¥1-2, deposit/gratuity ¥100) always sit beside normal values in the other fee columns, so they look like placeholder amounts, not real fees (inferred, unverifiable). Count: *not recorded*. Flagged as flag_fee_tiny; to be treated as missing in the move-in cost calculator; not used as features.


- Top rents: ¥4.45M (4SLDK, 365.51 m²) and the next four are all large units (218 to 415 m²) at ¥8,000 to ¥13,900 per m². Real luxury listings, not errors. Kept. Motivates H7 (log target) and per-price-band error reporting.
- no_gratuity: median rent ¥69,000 with `-` vs ¥91,000 with key money. Consistent with `-` meaning "none" (provisional). Age check: *not recorded*.

- Madori parser: 0 failures on 183,490 rows. Shapes: K, DK, LDK, SK, SDK, SLDK, LK, SLK, ワンルーム (28,417). No `1R` in the data. Outputs: n_rooms, has_L/D/K/S, is_1R.
- 12SLDK at 38.5 m² (¥110,000) is implausible; flagged via area-per-room, not deleted. Count flagged: *not recorded*.


- Two rows with impossible room counts: 12SLDK (38.5 m², ¥110,000) and 13K (25.0 m², ¥73,000). Likely typos in the room digit (inferred). Kept, flagged via flag_rooms_implausible (area per room under 6 m², threshold to be reviewed). Count flagged: *not recorded*.

- Area-per-room flag (under 6 m²): 47 rows. Mix of tiny ワンルーム units (3 to 5.8 m², rents consistent) and impossible layouts (2LDK at 5.10 m², 3LDK at 6.50 m², 1K at 1.00 m²; likely area typos, inferred). Replaced by flag_layout_area_conflict (n_rooms >= 2 and area < 15 m²); count: *not recorded*. Nothing removed yet.

## 2026-10-15: Madori, stations, walk-time features

### Madori parser (`parse_rooms`)
- Shapes found: K, DK, LDK, SK, SDK, SLDK, LK, SLK, ワンルーム (28,417 rows). No `1R` in the data.
- Outputs: n_rooms, has_L, has_D, has_K, has_S, is_1R. **0 failures** on 183,490 rows.
- Implausible room counts: `12SLDK` (38.5 m², ¥110,000) and `13K` (25.0 m², ¥73,000). Likely typos in the room digit (inferred, unverifiable). Kept, flagged.
- Area-per-room flag (< 6 m²) caught 47 rows: a mix of tiny ワンルーム units (3 to 5.8 m², rents consistent) and impossible layouts (2LDK at 5.10 m², 3LDK at 6.50 m², 1K at 1.00 m²). Too blunt, so replaced by `flag_layout_area_conflict` (n_rooms >= 2 and area < 15 m²). Count: *not recorded*. Nothing removed.

### Station entry formats
Three entry types, not one:
| Mode | Example | Fields |
|---|---|---|
| walk | `西武新宿線/東伏見駅 歩3分` | walk_min |
| bus | `JR中央線/三鷹駅 バス23分 (バス停)東伏見駅 歩3分` | bus_min, bus_stop_walk_min |
| car | `JR常磐線/亀有駅 車14分(4.1km)` | car_min, car_km |

- **Trap avoided:** the trailing `歩N分` on a bus entry is the walk to the bus stop, not to the station. Bus and car patterns are matched before walk, and `walk_min` stays None for bus entries (test added).
- Stations per listing: 1 station 8,071 (4.4%), 2 stations 11,588 (6.3%), 3 stations 163,831 (89.3%). The site appears to cap the list at 3, so `n_stations` is nearly constant and likely a weak feature (relevant to H6).
- Listings containing バス: 14,070 (7.7%); containing 車: 2,289 (1.2%).
- Copilot's `parse_station_entry` kept `駅` in station names (my spec dropped it). Decision: keep `駅`, which is safer for joining external station data.
- Tests: unit tests per mode plus `tests/test_real_data_stations.py` (every entry parses, entries per listing = commas + 1, bus never sets walk_min, mode counts match raw text). All pass.

### Station long table
- 522,728 rows for 183,490 listings. Matches the arithmetic exactly (8,071×1 + 11,588×2 + 163,831×3), so no entry was lost.
- Modes: walk 502,023 (96.0%), bus 18,085, car 2,620.
- Saved: `data/interim/stations_long.csv`, `data/interim/listings_parsed_v5.csv` (both gitignored).

### Walk-time features
- Built from **walk-mode rows only**: walk_min_nearest, walk_min_second, n_walk_stations, n_lines, walk_le_5/10/15, has_bus_access, has_car_access.
- 1,665 listings (0.9%) have no walk entry (bus or car only): `no_walk_access = 1`, walk columns NaN. Count: confirmation *not recorded*.
- walk_min_nearest: median 7, mean 7.98, 75th percentile 10, max 202.
- Extreme walks: 474 listings > 30 min, 4 listings > 60 min. The max (202 min, 用賀駅, ¥135,000) is not plausible as a walk (likely a source error or a very distant station listed as walking). Flagged with `flag_walk_extreme`, not deleted. Threshold to review; count flagged *not recorded*.
- Also noted: rows 159227 and 159228 are identical look-alikes (68-minute walk, ¥85,000), another example of the leakage risk handled by grouped CV.

### Lessons
- Failure counts must be run before `to_numeric` and re-run after any reload (the 213 `平屋` failures came from a stale saved file).
- Check shapes (digit-to-9, sample strings) before writing a regex; samples revealed bus/car formats that would have corrupted walk time.

### Open questions
- [ ] Is the 202-minute walk a source error?
- [ ] Do remote listings (bus/car only) need their own treatment in the model?
- [ ] Count of `flag_layout_area_conflict` rows.

## 2026-10-15: Location parsing and municipality features

### Name clash (incident)
- The parsed area column was assigned to `Area`, overwriting the raw location text. Noticed when `df["Area"].dtype` printed float.
- Fix: renamed the numeric column to `area_m2`; restored the text as `location` by mapping `jnc` to the original `Area` from `listings_dedup.csv` (`map`, not `merge`, so row order and index, and therefore the station long table's `listing_idx`, stayed valid). Result: 0 missing locations, 183,490 rows.
- Earlier results (H3 medians, area flags, top-rent table) used the numeric values, so they remain valid; only the labels were misleading.
- Lesson: never reuse a raw column name for parsed output. Parsed columns get a suffix (`_yen`, `_m2`).

### Lazy regex failure (caught before use)
- A first-pass regex on `location` truncated names: 東村山市 → 東村, 武蔵村山市 → 武蔵村, 羽村市 → 羽村, and the four 西多摩郡 towns collapsed into `西多摩郡` (317 rows).
- Decision: use a fixed list of Tokyo's 62 municipalities (`src/geo.py`, length checked = 62), match longest name first, skip an optional `…郡` prefix.

### `parse_location`
- Returns `(municipality, town)`, or `("FAILED", None)`; never raises. Tests in `tests/test_geo.py` (including the 62-name check).
- First Copilot-style draft returned only the municipality, never stripped `東京都`, and had no 郡 handling; it would have failed every real row. Caught by the answer key.
- Result: **0 failures** on 183,490 rows. **52 of 62** municipalities present.
- Missing (10): 三宅村, 八丈町, 利島村, 大島町, 小笠原村, 御蔵島村, 新島村, 檜原村, 神津島村, 青ヶ島村 (nine island municipalities plus 檜原村). Interpretation: the dataset has no island listings and none for 檜原村. Coverage fact, not a parser bug. The model cannot be expected to generalize to these areas.
- Previously truncated names now correct: 東村山市 1,877; 武蔵村山市 659; 羽村市 797.
- 西多摩郡 split: 瑞穂町 232, 日の出町 82, 奥多摩町 3 (sum 317, matches the earlier count). 檜原村 absent.
- Assumption: the 郡 skip looks only at the first 6 characters after 東京都. Verified by the 317 = 232 + 82 + 3 reconciliation.

### Region features
- `is_ward` (ends in 区) and `region` (ward / city / town_village). Counts: **ward 123,853; city 59,320; town_village 317** *(source: notebooks/06_ablations.ipynb cell 8, per-region n)*. Wards are *not recorded* of listings.

### Open questions
- [ ] Very small groups (奥多摩町 n=3, 日の出町 n=82): municipality-level target encoding will be noisy; use smoothing or fall back to region.
- [ ] Composite building key: with and without `age_years` (age drifted between scrapes for the same listing).

### Saved
- `data/interim/listings_parsed_v6.csv` (gitignored)

### Next
Composite building key (normalized title + municipality + town + stories + age; add nearest-station string for auto-generated titles), then check distinct keys and largest group sizes.

- Titles: 63,609 auto-generated (34.7%), 119,881 named (65.3%). Auto titles hold no building identity, so their key adds the raw station string and town; expect over-grouping (safe for CV, but check group sizes).

### Composite building key
- Key = normalized title | municipality | town | stories_above | stories_below; auto-generated titles (63,609 rows, 34.7%) also append the raw station string. Floor, rent, area, rooms, age and listing ID are excluded on purpose.
- Result: 93,731 distinct keys for 183,490 rows (mean 1.96 units per key, median 1, 75th percentile 2, max 121).
- Largest group (121 rows): **a real tower block (121 listings, 14-15 floors)** *(source: "Building key results" below)*.
- Look-alike consistency check (same look-alike group, different key): **0** *(source: "Building key results" below)*.
- Distinct keys by type: auto **34,361**, named **59,370**; max group size auto **116**, named **121** *(source: notes below)*.
- Known limitation: auto-titled rows can merge unrelated buildings (over-grouping). This is the safe direction for grouped CV but reduces effective independent groups.

- Auto-title keys: 34,361 keys for 63,609 rows (mean 1.85, median 1, max 116). Named: ~59,370 keys for 119,881 rows. Similar grouping quality.
- Largest auto group (116 rows): **same building as the 121-row named group (南青山7, 15 floors), under a second key** *(source: "Building key results" below)*.
- Look-alike consistency (auto rows): **0** *(source: "Building key results" below)*.
- No-age variant: *not recorded*.


- Building key results: 93,731 keys (auto 34,361, named 59,370). Look-alike consistency: 0 violations (all and auto rows).
- Largest groups are real tower blocks (121, 115, 102 listings; 14 to 15 floors).
- The 116-row auto group shares town, stories, median rent and area with the 121-row named group (南青山7, 15 floors): same building under two keys. Same pattern in 亀戸8. Finding: the named/auto split under-merges buildings (unsafe for CV).
- Decision (pending test): compare current key vs coarse key (municipality|town|stories only); prefer the coarse key for GroupKFold. Count of base keys holding both title types: **13,476 of 22,843** *(source: 2026-10-16 section)*.


### 2026-10-16: Grouping variable for CV
- Fine key (title-based) under-merges: 13,476 of 22,843 municipality|town|stories combinations (59%) hold both named and auto-titled rows, so the same building can sit in two groups. Unsafe for grouped CV.
- Decision: GroupKFold uses `group_coarse` = municipality|town|stories_above|stories_below (22,843 groups, over-merges, safe direction). `building_key` kept for same-building comparables.
- Largest coarse group: *not recorded*.
- Limitation: coarse groups merge distinct same-height buildings in one town, reducing independent groups, but protects against leakage.


## 2026-10-17: Baselines, CV comparison, EDA

### Evaluation setup
- `evaluate_model`: clones the model per fold, fits on train indices only, asserts no group overlap for GroupKFold, returns per-fold MAE / RMSE / R².
- Splits: shuffled `KFold(5, random_state=0)` and `GroupKFold(5)` on `group_coarse` (22,843 groups).
- Features: area_m2, age_years, floor_min, stories_above, walk_min_nearest, municipality. Target: Price_yen.
- Excluded: deposit, gratuity and their derived columns (leakage), IDs, raw text, flag columns, building keys.
- Preprocessing lives inside pipelines so imputers, scalers and encoders are fitted per training fold only.
- Small bugs caught: GroupKFold run without `groups=` (would have been a fake grouped result); mislabelled `Split:` print line; `is_ward` and `region` were never persisted to the interim file.

### Results (guess -> actual)
| Model | KFold MAE | GroupKFold MAE | Gap | R² (K / G) | My guess |
|---|---|---|---|---|---|
| Dummy (median) | 37,946 ± 362 | 37,948 ± 948 | ~0 | -0.05 | n/a |
| Municipality median | 32,059 ± 280 | 32,186 ± 831 | 127 | 0.15 | ~55k (too high; cannot be worse than dummy) |
| Linear regression | 20,188 ± 101 | 20,276 ± 499 | 88 | 0.70 / 0.70 | ~26k |
| Random Forest | 7,240 ± 92 | 12,108 ± 243 | 4,868 (+67%) | 0.91 / 0.86 | ~15k |
| XGBoost | 9,691 ± 136 | 11,303 ± 200 | 1,612 (+17%) | 0.87 / 0.83 | ~15k |

- Dummy is identical under both splitters with R² ~ 0, so the evaluation loop shows no leakage.
- Random-split CV overstates tree performance; the ranking flips between splits (RF wins KFold, XGBoost wins GroupKFold). Model choice uses GroupKFold.
- RMSE is about 2.5x MAE even under grouping: the luxury tail is the hard part (supports H7).
- Caveat: `group_coarse` may still leak slightly; defaults only, no tuning yet.
- Runtimes: *not recorded*. Hardware: i5-12400, 16 GB RAM, GPU *not recorded*.
- Shuffled-target check (XGBoost, KFold): R² = **-0.045** (MAE 41,608) *(source: notebooks/04_baseline.ipynb cell 8)*.

### EDA observations
- Rent vs area (log-log): correlation *not recorded*; see "EDA observations (2026-10-17)" below.
- Walk time vs rent: *see "Walk time vs rent (first look)" below*. Raw medians, confounded by location.
- Age vs rent: *see "EDA observations (2026-10-17)" below*. Counts thin at old ages; 1981 line approximate because scrape date is unknown.
### EDA observations (2026-10-17)
- Rent is strongly right-skewed (tail to ¥4.45M); log rent is near-normal, centred ~11.3. Supports H7.
- Rent vs area (log-log): clear linear band, spread roughly constant on the log scale (errors proportional to rent). Tiny units (<10 m²) form a vertical streak.
- Median rent by municipality: ~3x spread, ¥150k (中央区) to ¥50-60k (outer Tama). 奥多摩町 has n=3, ignore.
- Median rent by age: falls from ¥115k (age 1) to ~¥60k (age 30-37), then rebounds to ~¥70k at 40-45. Age 0 (¥108k) is below age 1. No step at the 1981 line in raw medians; the rebound is probably composition (central old buildings), so H4 is not decided by this plot. Counts are thin beyond 60 years (spike at 79 is noise).
- Implication: age is non-monotonic, so the linear model needs a spline or bins; trees can learn it directly.


### Walk time vs rent (first look, raw medians, 1-20 min)
- Median falls from ¥100,000 (1 min) to ¥68,000 (20 min). Steepest early (~¥3,300/min for 1-5 min), nearly flat from 12 min on (~¥500/min). Consistent with the H1 prediction, but not a test.
- Listing counts peak at 5 min (21,892), with secondary peaks at 7 and 10 and dips at 6 and 9: walk times appear partly reported in round steps.
- Bumps at 6, 9 and 11 min do not coincide with tiny counts (n at 9 is 11,777), so "noise" is not the explanation; location mix is suspected, untested.
- Confounded by municipality; H1 decided only by the ablation under GroupKFold.


- H7 first run (GroupKFold, scored in yen): Linear 20,276 vs Linear(log) 21,570 (RMSE 916k, R² -368: a few extreme predictions after expm1). XGBoost 11,303 vs XGBoost(log) 11,042 (-2.3%, ~1.3x fold std: marginal).
- Linear(log) failure under investigation: *see the next note (very large units; expm1 amplifies log-space extrapolation)*. Guess was a big gain for linear; wrong.

- Linear(log) failure cause: the ten worst predictions are all very large units (341 to 563 m²), predicted up to ¥650M (true ¥2.3M). Linear log model extrapolates in log space and expm1 amplifies it; MAE barely moved (21,570) while RMSE exploded (916k). Rows are real luxury units, so not removed. XGBoost is immune (trees cannot extrapolate).
- Fix tested: **log(area) feature together with the log target** (clipping also tried), result: **MAE 12,924 (log area + log target) vs 15,181 (log target, clipped)** *(source: notebooks/04_baseline.ipynb cell 10)*.



### Ablations (XGBoost, GroupKFold paired folds; base MAE 11,303)
| Group | Diff | Folds improved | Verdict |
|---|---|---|---|
| + is_new | +17 ± 34 | 2/5 | no effect (age already encodes it) |
| + madori | -123 ± 94 | 5/5 | small consistent gain (~1.1%) |
| + station extras | -54 ± 161 | 3/5 | noise |
| + age>=45 flag | 0.0 ± 0.0 | 0/5 | identical: trees can already split at 45; untestable for XGBoost |
| + extras | +101 ± 128 | 2/5 | no gain |
- H2 weakly supported; H3 and H6 not supported for XGBoost; H4 needs the linear-model test.


### Per-band error (XGBoost + madori, GroupKFold OOF; overall MAE 11,179)
- Price band: <80k MAE 5,984 (median % err 8.1%); 80-150k 10,529 (7.9%); >150k 35,313 (9.9%).
- Region: ward 13,002 (8.1%), city 7,401 (8.4%), town_village 6,409 (7.6%, n=317).
- Area: <20 5,541 (8.4%); 20-30 7,989 (7.7%); 30-50 10,539 (7.9%); 50-80 17,928 (9.3%); >80 67,724 (12.7%, n=4,805).
- Finding: relative error is ~8% almost everywhere; absolute error scales with rent. Large units and luxury are hardest. Banding by true rent exaggerates luxury errors.
- Decision: intervals must be proportional to price (log-scale quantiles or conformal on log residuals); check coverage per band.

### Quantile intervals (XGBoost on log rent, 10/50/90, GroupKFold, features base + madori)
- Overall coverage 79.9% (target 80%); folds 79.0 to 80.7%. Median width 39.8% of predicted rent (mean 41.3%). MAE of the median model: 13,037 (the log-target quantile model is a bit worse than the mean model, 11,179).
- Guess: width ~24%; actual ~40%. The 80% interval covers the tail of errors, not the median error.
- Under-coverage: >150k 68.4%, >80 m² 74.4%, town_village 28.7% (n=317, unreliable).
- Over-coverage: 80-150k 83.9%.
- Decision: test Mondrian conformal calibration by predicted-price band; add coverage by predicted band. Valuation flag will use the interval; luxury and town_village flagged as low-confidence. 


### Mondrian CQR calibration (log space, bands by predicted rent, GroupKFold; calibration slice 20% of each training fold, grouped by group_coarse)
- Overall coverage 79.9% -> 80.2%; median width 39.8% -> 40.2%. Folds 79.3-81.4%.
- Coverage by predicted band: <80k 79.8%, 80-150k 80.7%, >150k 73.4% -> 80.2% (width 39.0% -> 46.2%).
- By TRUE band, >150k only 68.4% -> 73.1% (conformal guarantees coverage by predicted band, not true rent; selection effect).
- >80 m²: 74.4% -> 77.9%. City 76.3%, town_village 28.1% (n=317): not fixed by price-band calibration.
- Decision: use calibrated intervals; flag only when asking rent is outside; low-confidence label for town_village and >80 m².
- Cost: quantile models fit on 80% of each training fold.


### Comparables
- Same-building (excl. self and look-alike twins, min 3): 34.4% of listings have a result (n=5,000 sample), median 8 comparables. MAPE 5.5% in-sample, optimistic (same group_coarse group), not comparable to out-of-group errors. Guess for availability was 35-45%.
- Nearest-neighbour (same municipality, k=10, log area/age/walk/rooms/stories, fitted per training fold, GroupKFold): MAE 12,488, median % error 9.2% vs XGBoost OOF 11,179 (~8%). Guess ¥14-18k was too pessimistic.
- p25-p75 range contains the true rent only 34.0% of the time: label as "range of similar listings", not a probability. The calibrated model interval carries the coverage statement.


### Relative valuation (calibrated intervals + NN comparables, all out-of-fold)
- Overall: above 9.72%, within 80.23%, below 10.05%.
- Regional bias: ward above 12.6% / below 5.2%; city 3.8% / 19.9%; town_village 0% / 71.9% (n=317, flag suppressed). Area >80 m²: above 17.7%.
- Agreement with comparables: model "above" -> comps above 80.1% (opposite 3.3%); model "below" -> comps below 73.0% (opposite 6.0%).
- Guess for agreement 50-65%: too low for flagged rows.
- Limitation: asking rent only; no renovation, orientation, structure, negotiation. Labels never say "overpriced".
- Next: calibrate by region x price band; re-check bias.



### XGBoost randomized search (25 trials, GroupKFold, 4.5 min on GPU)
- Untuned 11,179 -> best tuned 10,967 (-212, 1.9%). Top 5 within ~100 of each other (fold std 160-230): plateau, ranking is noise. Tuned score slightly optimistic (selected on the same folds).
- Guess 3-6% gain; actual 1.9%.
- Best params: **colsample_bytree 0.698, learning_rate 0.0407, max_depth 9, min_child_weight 6, n_estimators 860, reg_lambda 1.122, subsample 0.679** *(source: notebooks/07_tuning.ipynb cell 6)*. Paired-fold check vs untuned: **-212 ± 97, 5/5 folds** *(source: notebooks/07_tuning.ipynb cell 6)*.
- Decision: adopt rank-1 params if 5/5 folds improve; calibration must be rerun with them.

### Tuned XGBoost (adopted)
- Params: colsample_bytree 0.698, learning_rate 0.0407, max_depth 9, min_child_weight 6, n_estimators 860, reg_lambda 1.12, subsample 0.679.
- GroupKFold MAE 10,967 vs untuned 11,179: diff -212 ± 97, 5/5 folds. Gain 1.9% (guess was 3-6%). Slightly optimistic (selected on the same folds). Top-5 settings within ~100 of each other.
- Calibration must be rerun with these params.


### Final model export (2026-10-22)
- Mean model (all rows) and q10/q50/q90 quantile models (80% fit slice, grouped by group_coarse) saved to models/ (gitignored). Calibration q (log space): <80k 0.0196, 80-150k 0.0220, >150k 0.0534.
- In-sample MAE 7,472 is a sanity check only; the honest score is GroupKFold MAE 10,967.
- Bug caught: example intervals added the log-space q to yen values (zero-width intervals). Fixed by building intervals in log space, then expm1.
- valuate(attrs, asking_rent) returns the q50 estimate, calibrated 80% interval, band, confidence, and label (never "overpriced"). 6 tests pass, including a match to the notebook to within 1 yen.



### Valuation table (OOF calibrated intervals + NN comps)
- 183,490 rows, no NaN in estimate/lo/hi. Position: within 79.9%, above 10.1%, below 10.0%.
- Incident: first build used municipality-level tables for intervals and comps (coverage 51%, comp_n = municipality counts). Caught by checking position shares against the known 80% coverage and by comp_n.max(). Rebuilt from per-listing files; asserts added.
- comp_n is ~10 for nearly every row (k=10), so it is not a useful confidence signal. Low confidence (2.79%) comes from town_village and >80 m² only.

- Recommender top-20 on a real query was dominated by one 足立区 building (7 units, same estimate) and 13 rows at the gap clip. Cause: lookalike dedup misses same-building units with slightly different rent; extreme gaps are model error. Fix: one row per building_key, gap cutoff, extra duplicate rule.


### Municipality stats
- 52 municipalities, counts sum to 183,490. Top by median rent: 中央区 ¥153k, 港区 ¥150k, 千代田区 ¥138k. Top per m²: 港区, 千代田区, 渋谷区. Lowest rent: 奥多摩町 ¥49k (n=3, low_sample).
- Per-m² ranking differs from raw rent (中央区 has larger median units).


## 2026-10-24: Recommender fixes, municipality stats, comparables, first Streamlit page

### Recommender: real-data check and fixes
- First real query (max ¥100k, 1LDK/2LDK, walk <= 10) returned a top 20 dominated by one 足立区 building (7 units, same estimate) and rows with gaps of -0.31 to -0.37.
- Causes: `lookalike_id` only removes listings identical in every visible field, so same-building units with slightly different rents survived; extreme gaps are mostly model error (likely 新築 pre-lease listings).
- Fixes: one row per `building_key` (with `units_in_building`, meaning matching units), exclusion of asking rents more than 30% below the estimate, a second duplicate rule on (rent, area, walk, age, municipality), and `confidence` added to the required columns.
- Bugs caught on the way: the gap sign was inverted (excluded nothing); `test_one_row_per_building` had the wrong expected count (4, not 5); the notebook and tests can import different modules (`recommend` vs `recommender`), so check `__file__`.
- Earlier incident: `valuation_table.csv` was missing the madori columns and `row.get(..., False)` hid it (match rate 0.0). Fixed by adding the columns, correcting the S-L-D-K order, and raising a KeyError on missing columns.
- Tests: *not recorded* (count at the time) passing in tests/test_recommend.py.

### Municipality stats
- 52 municipalities, counts sum to 183,490. Top median rent: 中央区 ¥153k, 港区 ¥150k, 千代田区 ¥138k. Lowest: 奥多摩町 ¥49k (n=3, low_sample).
- Top rent per m²: 港区, 千代田区, 渋谷区. Per-m² ranking differs from raw rent because 中央区 has larger median units. Guess: highest per m² would be 港区 or 千代田区 (correct, 港区 first).
- Saved to data/interim/municipality_stats.csv (aggregate only, no listing-level data).

### Comparables as functions (src/comps.py)
- `same_building_comps` (excludes the listing and its twins, min 3) and `SimilarFinder` (fitted once per municipality, k=10).
- Test mistake caught: querying row 1 gives n=4; the twin rule is tested by querying row 0 (n=3).
- In the app, comparables use all rows, so they are not out-of-sample. Honest accuracy figures remain the CV numbers (NN comps MAE 12,488; XGBoost tuned GroupKFold MAE 10,967).

### Streamlit predictor page (first working version)
- app/main.py calls `valuate()` and `SimilarFinder`; it shows estimate, 80% interval and comparables (median, range, n).
- Bugs fixed: the loader asked for `rent_yen` (the column is `Price_yen`); result keys were guessed instead of using the real ones (estimate, lo, hi, n, median, p25, p75); the layout dropdown used 1R although the data only has ワンルーム; errors were swallowed by `except ValueError`.
- Warnings seen: models saved with scikit-learn 1.9.1 but loaded with 1.8.0 (app ran from the global Python, not the venv); XGBoost device mismatch. Fix: run `python -m streamlit run`, align versions, set loaded models to CPU.
- Sanity check: Setagaya 1K row in the app = *not recorded*, notebook = **¥82,131** *(source: notebooks/08_final_fit.ipynb cell 1)*. An odd input (50 m² ワンルーム) still gave an estimate, which shows why the low-confidence handling matters.

### Decisions
1. Keep Streamlit with a custom theme for the prototype; a FastAPI + HTML front end is a post-N2 option.
2. UI languages: English and Japanese only, strings in app/i18n.py.
3. Do not copy any assets, text or illustrations from reference sites.
4. Public demo shows aggregates only (no titles, URLs, building keys).


## 2026-10-26: App verification, gap formatting, EN/JA language switch

### Verification of the app against the notebook
- Setagaya row (世田谷区, 25 m², age 10, walk 5, floor 1, stories 2, 1K): app = *not recorded*, notebook/test = ¥82,131 (interval ¥69,683 to ¥96,478). *not recorded*
- An earlier screenshot used 40 m², not 25 m², so it was not comparable (¥100,063 is plausible for 40 m²). Lesson: check the inputs before suspecting the model.
- Streamlit warned about models saved with scikit-learn 1.9.1 but loaded with 1.8.0 (app ran from the global Python). Fix: run `python -m streamlit run app/main.py` inside the venv and align versions. Status: *not recorded*.

### Bugs found and fixed
- **Gap displayed as 0.6% instead of 60.5%:** `gap_pct` is a fraction; the app formatted it as a percent. Fixed with `f"{gap_pct:+.1%}"`. `valuate()` was correct (loop check: rents below the interval gave "below" and gaps matching (rent - estimate) / estimate).
- **Misdiagnosis on my side:** I first suspected the position logic; the loop check showed it was only display formatting.
- **Bad input:** Streamlit widgets with `min_value` keep the last valid value, so the app looked like it accepted area 0. Fix: explicit validation (area > 0, stories >= 1, floor <= stories) with `st.error` and `st.stop()`.
- **Comparables vs model disagreement** (e.g. あきる野市 25 m² ワンルーム: model ¥62,305 vs comparables median ¥47,144; 世田谷区 40 m² 1K: model interval ¥84.9k-121.9k vs comparables ¥124k-148k). Added an info note when the two ranges do not overlap. Cause unconfirmed.

### Tests added
- `tests/test_predict.py`: gap is 0 when asking equals estimate; gap is a fraction (1.5x estimate gives 0.5); position boundaries; negative gap below estimate; no gap keys without asking rent; label never says overpriced. *not recorded* (count at the time)
- `tests/test_i18n.py`: same keys in EN and JA, no empty values, missing key raises, no forbidden words, and every `t(lang, "key")` used in main.py exists in both languages.

### EN/JA language switch
- Strings in `app/i18n.py`, with `t(lang, key)` raising KeyError on missing keys.
- Copilot invented key names in main.py that were not in i18n.py (e.g. `property_details`, `estimated_monthly_rent`); the key-coverage test caught it. Fixed by syncing keys into both languages.
- Position labels are translated in the app; `valuate()` stays unchanged and language-agnostic.
- Wording rule: never "overpriced"/"割高" as a verdict; use "relative to the model's expected range" (モデルの想定範囲より高め/低め).
- Japanese strings reviewed by me: *not recorded*.

## 2026-10-30: Recommender tab

### What was built
- Second tab in the Streamlit app (`st.tabs`: Predictor | Recommender). Filters: max rent, min area, layouts, municipalities, max walk, max age. Four weight sliders (value, walk, age, area), normalised to sum to 1. Calls `recommend()` from `src/recommender.py` on `valuation_table.csv` (loaded with `@st.cache_data`).
- Output never shows `jnc`, `building_key` or titles. UI wording avoids "deal", "bargain" and "overpriced".

### Bugs found and fixed
- **KeyError 'predictor' / 'recommender':** Copilot used new i18n keys in `main.py` that were not defined in `app/i18n.py`. Caught by `t()` raising KeyError and by the key-coverage test. Fixed by syncing keys into both languages. Second time this happened, so the rule is: add keys to both languages before using them.
- **Layouts multiselect empty ("No options to select"):** options were read from a column that the valuation table does not have (it has `n_rooms` and `has_*` flags, not `Rooms`). Fixed with a fixed `LAYOUTS` list matching the labels `madori_label` produces.
- **Results table did not show the layout:** `recommend()` only returned `n_rooms`, so 1K, 1LDK and ワンルーム were indistinguishable when several layouts were selected. Fixed by adding a `layout` column (via `madori_label`, computed on the final top-N only). Test added: `test_layout_column_present_and_correct`.
- Raw column names (`Price_yen`, `gap_pct`) were shown to users; replaced with translated headers.

### Checks
- Query (max ¥100k, 1LDK/2LDK, walk <= 10): *not recorded*, one row per building, no gap below -30%. *not recorded*
- Changing weights (value 1.0 vs walk 1.0) changes the order: *not recorded*.
- Impossible filters give a clear message instead of an error: *not recorded*.
- Tests: *not recorded* (count at the time) passing.

### Notes
- Narrow filters (e.g. two municipalities, min area 25, max age 20) return few rows; this is expected and the note string explains which filter removed the most candidates.
- Public demo still needs a stripped table (no `jnc`, titles, URLs or `building_key`); decide at deployment time.

## Map boundaries
- Source: Global Map Japan (GSI), via dataofjapan/land. Full provenance, terms and open points: "2026-12-01: Boundary data provenance" below. Credit shown in the map tab and in both READMEs.
- Dropped 所属未定地 (placeholder) and 9 island municipalities (島嶼部): almost no listings, and they would shrink the map.
- Simplified to keep load time low (method corrected 2026-12-01: see the next section). Raw file stays in data/raw (gitignored).
- Join key: ward_ja == municipality.

## 2026-10-31: Map tab prototype

### Map boundaries
- Source and licence: resolved 2026-12-01, see "2026-12-01: Boundary data provenance".
- The raw file (63 features) stays in data/raw (gitignored); only the simplified version is committed as app/data/tokyo_simplified.geojson.
- Dropped the placeholder feature 所属未定地 (code None) and the 9 island municipalities (島嶼部). Almost no listings there, and their extent shrinks the map of mainland Tokyo to a dot. Result: 53 features.
- Corrected 2026-12-01 (checked against the raw file): the committed file was made by `prepare_geojson()` in scripts/prep_geojson.py, a pure-Python Ramer-Douglas-Peucker per ring at tolerance 0.0001 degrees (endpoints kept, no topology handling). Coordinates are **not** rounded (up to 15 decimals); the top-level `crs` and all five properties (ward_ja, ward_en, area_ja, area_en, code) are kept. 240,023 points in the raw file -> 12,758 committed (53 features, ~300 KB). Rerunning `python scripts/prep_geojson.py data/raw/tokyo.geojson` reproduces it byte for byte. The earlier note here ("shapely, tolerance 0.0005, topology preserved, rounded to 5 decimals") described a dead nested function in the script that never produced this file; it was removed.
- The file's CRS label says EPSG:900913, but the coordinates are lon/lat degrees. Plotly renders it correctly.
- Join key: properties.ward_ja == municipality. Checked: all municipalities in the stats are on the map; only 檜原村 is on the map without stats (below min_n=100).

### Map behaviour
- Choropleth colors median rent or rent per m². Grey = low_sample (n < 100) or no_data. The map never colors municipalities that rest on thin data.
- The map uses a pure, tested function (src/map_data.py: map_frame) so the status logic is unit-tested separately from Streamlit.
- Selection by dropdown, empty by default; the numbers appear only after a choice. Click-to-select on the map is a nice-to-have, not required for the prototype. Click test result *not recorded*. Note (2026-12-01): the map's selection event was never read by the code, so selection is by dropdown only; the unused handler was removed.
- All strings go through i18n (EN/JA); the key-coverage test passes.

### Recommender
- Added a layout (madori) column to the recommender output via madori_label.

### Deployment decision (planned)
- The public demo shows aggregates and the predictor only. The recommender and comparables use listing-level data derived from SUUMO, so they stay local (there is no DEMO_MODE flag: app/main.py hides them when data/interim/listings_parsed_v7.csv or valuation_table.csv is missing).

## 2026-12-01: Calibration re-check with the tuned quantile models (notebook 10)

### Why
- The README coverage figures came from the untuned run (notebook 06). The shipped `models/calibration.json` (notebook 08) uses the tuned params, but its 0.800 coverage was measured on the same slice it was fitted on, so it was not an independent check.

### Method
- `GroupKFold(5)` on `group_coarse`. In each training fold: grouped 80/20 split (`GroupShuffleSplit`, random_state 0), tuned q10/q50/q90 fitted on the 80%, Mondrian CQR quantiles by predicted-price band on the 20% (min 200 per band), applied to the held-out test fold.
- "Before" = the same tuned models fitted on the full training fold, no conformal adjustment (same definition as notebook 06).
- Bands follow `src/predict.py` (`< 80,000`, `<= 150,000`, else `>150k`). Notebook 08 used `[80k, 150k)`; this differs only at exactly ¥150,000.

### Results (out of fold, 183,490 rows)
| Slice | n | Before | After | Median width before -> after |
|---|---|---|---|---|
| Overall | 183,490 | 74.1% | 79.6% | 29.2% -> 33.0% |
| Predicted <80k | 84,466 | 75.1% | 79.5% | 29.0% -> 32.3% |
| Predicted 80-150k | 79,155 | 75.5% | 79.8% | 29.7% -> 32.6% |
| Predicted >150k | 19,869 | 64.8% | 79.3% | 27.5% -> 38.8% |
| True >150k | 21,018 | 62.1% | 74.2% | |
| Area >80 m² | 4,805 | 65.7% | 75.2% | 36.5% -> 45.7% |
| town_village | 317 | 39.8% | 48.6% | 36.4% -> 42.7% |

- Folds after calibration: 77.3% to 80.8%. q50 MAE out of fold: 11,321 (pre-tuning q50: 13,037).
- The tuned quantile models under-cover before calibration (74.1% vs 79.9% untuned), so the conformal step matters more now. After calibration, every predicted band is near target, and the intervals are narrower than in the untuned run (median width 33.0% vs 40.2%).
- Still under target: >80 m² (75.2%), true >150k (74.2%), town_village (48.6%, n=317).
- Per-fold q: <80k 0.0151-0.0232, 80-150k 0.0075-0.0239, >150k 0.0487-0.0783.

### Decision
- Recomputed calibration on notebook 08's split with the shipped models: <80k 0.019602, 80-150k 0.021993, >150k 0.053750, q_global 0.024391 (shipped: 0.019587, 0.021978, 0.053374, 0.024386). Difference <= 0.0004, so `models/calibration.json` is kept unchanged.
- README coverage table replaced with these numbers; the "not re-measured after tuning" gap removed; the under-covered slices are listed as a known gap instead.
- Added `tests/test_calibration.py` (structure of calibration.json).
- Note: nbconvert ran the notebook on the global Python (scikit-learn 1.8.0), not the venv (1.9.1). Fold fits are internally consistent; loading the shipped models only raised version warnings.
## 2026-12-01: i18n hardening

### Decisions
- `translate_note()` (app/ui_text.py) matches the English sentences that `recommend()` builds and replaces them with i18n keys. This is a deliberate stopgap so `recommend()` stays unchanged; a guard test fails if the English wording in src/recommender.py changes. A cleaner design would have `recommend()` return note codes with parameters (e.g. `("gap_excluded", {"n": 12, "pct": 30})`) instead of English text (future work).
- The ranking note now says the score compares the asking rent with the model's estimate (not "similar listings"), and the gap note states the direction (asking rent more than 30% below the estimate). The old English note's "not a guarantee of a good deal" was replaced, following the no-"deal" wording rule.

## 2026-12-01: "Main factors" for the predictor (src/explain.py)

### Method
- XGBoost's built-in contributions (`Booster.predict(DMatrix(X), pred_contribs=True)`) on the q50 model, no new dependency. `X` is the output of the pipeline's own `pre` ColumnTransformer; feature names come from `pre.get_feature_names_out()` (11 numeric/flag columns + 52 municipality one-hot columns).
- Contributions are in log rent. Columns are merged into display groups (area, age, floor, stories, walk, layout = n_rooms + has_L/D/K/S + is_1R, municipality = all one-hot columns), and a group's effect is `expm1(sum of its contributions) * 100`: a percent change **relative to the model's baseline** (the bias term, a typical listing). The bias is returned separately, not listed. The app shows the top 5 groups by absolute effect.
- Check: contributions + bias equal the q50 log prediction to < 1e-4 on fixed inputs, and prod(1 + effect) * exp(bias) reproduces the estimate (relative 1e-4; contributions are float32).

### Why percent, not yen
- The model is additive in log space, so effects are multiplicative on rent. A yen amount per feature would depend on the order in which effects are applied; a percent relative to the baseline does not.

### Caveat
- Effects describe how the model used each input for this estimate (attribution), not what causes rent. Correlated inputs (area and layout, municipality and walk time) can share or swap credit.

### Modelling note: zeros in sparse input count as missing
- The pipeline's ColumnTransformer outputs a sparse matrix, and XGBoost treats unstored entries as missing. So for this model a value of 0 (age 0 = 新築, floor 0, has_X = 0) takes the "missing" branch of each split. This is consistent between training and prediction, so predictions are correct as trained; explain.py passes the same sparse matrix to keep contributions faithful.
- Densifying the matrix changes predictions: measured 0.47 log units on the 世田谷区 25 m² 1K example. The model is not changed for this; any future retraining should decide explicitly how zeros should be treated.

## 2026-12-01: Boundary data provenance

### The file
- `data/raw/tokyo.geojson` (gitignored): 6,611,773 bytes, sha256 `21bd8dc0e8eb8577f368328328cb4dac8e6ea26a9da8cdba55b58cfadbd361fa`. 63 features, properties `ward_ja, ward_en, area_ja, area_en, code`, CRS label `urn:ogc:def:crs:EPSG::900913` (coordinates are lon/lat degrees, see above).
- Downloaded 2026-10-30 (12:46 UTC) from https://github.com/dataofjapan/land/blob/master/tokyo.geojson. Evidence: the browser download history records that page as the download's tab URL, the file's Windows download tag records host github.com, and the copy in the Downloads folder has the same sha256.
- Checked 2026-12-01: byte-identical (`cmp`, same sha256) to https://raw.githubusercontent.com/dataofjapan/land/master/tokyo.geojson. The upstream file was last changed in commit `e34e05c` (2014-05-29).

### Upstream
- dataofjapan/land README (https://github.com/dataofjapan/land/blob/master/README.md) says tokyo.geojson was converted from the Global Map Japan (地球地図日本) shapefile published by GSI (http://www.gsi.go.jp/kankyochiri/gm_jpn.html), with municipality names (Japanese and English, English per Gazetteer of Japan 2007), area class (都区部/多摩/島嶼部) and local government codes added. It says: 「使用ライセンスは配布元に準じ、非営利目的の場合は「出典元(地球地図日本)の明記」を、営利目的の場合は「出典元(地球地図日本)の明記」と「著作権者(地球地図日本)への利用報告」をお願いいたします。」
- Which Global Map Japan version dataofjapan converted is **not confirmed** (the README does not say; the conversion is from 2014, before version 2.1 was published in 2015).

### Terms (pages fetched 2026-12-01)
- http://www.gsi.go.jp/kankyochiri/gm_jpn.html: 「本データには、「国土地理院コンテンツ利用規約」が適用されます。」
- https://www.gsi.go.jp/kikakuchousei/kikakuchousei40182.html (令和7年11月20日改正): 「本サイトのコンテンツには特段の記載が無い限り公共データ利用規約（第1.0 版）（PDL1.0）が適用されています。」 Credit: 「コンテンツを利用する際は、出典を記載してください。」 Processing: 「コンテンツを編集・加工等して利用する場合は、上記出典とは別に、編集・加工等を行ったことを記載してください。…なお、編集・加工した情報を、あたかも国土地理院が作成したかのような態様で公表・利用してはいけません。」
- https://www.gsi.go.jp/kankyochiri/gm_faq.html: 「地球地図日本の場合、商用・非商用に関わらず、出典の記載をお願いしています。」 Credit examples: 「地球地図日本 ©　国土地理院」 / "Global Map Japan ©　Geospatial Information Authority of Japan".
- PDL1.0 (https://www.digital.go.jp/resources/open_data/public_data_license_v1.0): reproduction, public transmission and adaptation are allowed (「商用利用も可能です。」); processed use must state the processing and who did it; stated to be compatible with CC BY 4.0.

### Processing done in this project
- `scripts/prep_geojson.py`: dropped 所属未定地 and the 9 island municipalities (63 -> 53 features), simplified each ring with RDP at tolerance 0.0001 degrees. Output: `app/data/tokyo_simplified.geojson`.
- Credit applied: README (EN/JA, Credits section) and `map_credit` (EN/JA), naming Global Map Japan © GSI, dataofjapan/land, PDL1.0 (README), and that the data was processed by this project and not produced by GSI.

### Open points
- (a) Usage report: the 2014 dataofjapan README asks commercial users for a usage report (利用報告) to the copyright holder. The current GSI pages fetched above do not mention one; that is not confirmation either way. **Judged not applicable**: this is a non-commercial portfolio project.
- (b) dataofjapan/land has **no LICENSE file** (GitHub shows no licence), and the names, area classes and codes it added have no separate licence; its README only says the distributor's terms apply.
