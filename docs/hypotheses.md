# Hypothesis log

Rule: write the prediction and success criterion BEFORE running the test. Record failures too.
Grouping variable for all grouped CV: `group_coarse` = municipality|town|stories_above|stories_below (22,843 groups).

| # | Hypothesis | Prediction | Test | Success criterion | Result | Decision |
|---|---|---|---|---|---|---|
| H1 | Walk time has a nonlinear relationship with rent | Rent drops faster in the first ~10 min, then flattens | Raw `walk_min_nearest` vs spline/threshold terms (5, 10, 15 min), grouped CV | Lower MAE than raw term, beyond CV noise | **First look only, not tested.** Raw median rent falls from ¥100,000 (1 min) to ¥69,000 (15 min), about ¥2,200/min. Plateau at 2-4 min; bumps at 9 and 11 min (likely noise or location mix). Confounded by location. | Run ablation under grouped CV |
| H2 | Structured madori adds information beyond floor area | Helps most for small units (1R to 1LDK) | Ablation: area-only vs area + n_rooms, has_L/D/K/S, is_1R | MAE improvement with CI excluding 0 | Pending. Parser done (0 failures, 183,490 rows). | Run ablation |
| H3 | New builds (新築) carry a rent premium beyond age 0 vs 1 | Median rent 新築 > 築1年 | Compare medians, then `is_new` ablation | Premium persists after controlling for area and location | **First look: not supported.** Median rent ¥108,000 (新築) vs ¥115,000 (築1年). Median area 27.17 vs 26.04 m². Rent per m² ¥3,783 vs ¥4,177. Size does not explain it; location mix suspected (untested). | Keep `is_new`; decide after ablation |
| H4 | A step at ~45 years (1981 新耐震基準) exists beyond a smooth age curve | Weak or absent | Add `age >= 45` flag on top of a flexible age term | MAE gain beyond CV noise | Pending. Caveat: data spans multiple scrape dates (age drifted between rows of one listing), so age near the cutoff is approximate. 築99年以上 capped at 99 (4 rows). | Run ablation |
| H5 | Random-split CV overstates performance vs grouped CV | Random MAE noticeably lower | Same model, shuffled `KFold` vs `GroupKFold` on `group_coarse` | Gap larger than fold-to-fold variation | **Supported (strongly for trees).** Random Forest: KFold MAE ¥7,240 ± 92 vs GroupKFold ¥12,108 ± 243 (gap +¥4,868, +67%). XGBoost: ¥9,691 ± 136 vs ¥11,303 ± 200 (gap +¥1,612, +17%). Linear: ¥20,188 vs ¥20,276 (gap ≈ ¥88, noise). Gap is ~20x the fold std for RF. Ranking flips: RF wins under KFold, XGBoost wins under GroupKFold. | Use GroupKFold on `group_coarse` as the yardstick for all later ablations and model choice. Report both splits in the write-up. |
| H6 | Multiple station access adds information beyond nearest-station walk time | Weak: `n_walk_stations` is nearly constant (89% have 3); `n_lines` and `has_bus_access` may carry more | Ablation with n_walk_stations, n_lines, has_bus_access | MAE improvement beyond noise | Pending | Run ablation |
| H7 | A log target helps | Big gain for linear (my guess) | Linear and XGBoost with and without a log target (and log area), GroupKFold, scored in yen | *not recorded* | **Linear: helps only together with log area**; log target alone blew up on very large units. **XGBoost: gain marginal** (~1.3x fold std, not decisive). See "H7 results" below. | *not recorded* |
| H8 | Deposit and key money are multiples of rent, so they leak the target | Confirmed | Distribution in months of rent | ~90% at exactly 1 month | **Confirmed.** Deposit 90.0% and gratuity 90.1% at 1 month. | Excluded from features |
| H9 | The 新築 rent gap is explained by location mix | 新築 listings skew toward cheaper municipalities | Compare municipality distribution of age 0 vs 1; rent per m² within municipality | Gap shrinks or reverses within municipality | Pending. `municipality` now available. | Run check |
| H10 | Remote listings (bus/car access only) rent differently from walkable ones | Lower rent per m² | Compare `no_walk_access` (1,665 listings, 0.9%) vs rest, within municipality | Difference persists within municipality | Pending | Run check |
| H11 | Tree models beat linear models even under grouped CV because of nonlinearity and interactions | XGBoost MAE well below linear under GroupKFold | Compare model families under GroupKFold | Gap larger than fold std | **Supported.** ¥11,303 (XGBoost) and ¥12,108 (RF) vs ¥20,276 (linear) | Motivates the H1/H2 ablations with XGBoost as the yardstick |

## Details

#### H1/H4 on linear (log area + log target, GroupKFold paired folds; base 12,924)
| Run | MAE | Diff | Std | Folds |
|---|---|---|---|---|
| walk spline | 12,898 | -27 | 17 | 5/5 |
| walk flags 5/10/15 | 12,910 | -14 | 15 | 3/5 |
| age spline | 12,765 | -159 | 12 | 5/5 |
| age>=45 flag, linear age | 12,863 | -61 | 9 | 5/5 |
| age spline + age>=45 | 12,766 | -158 | 12 | 5/5 |
- 45+ segment MAE: spline 11,593 vs spline+flag 11,591.
- H1: nonlinear walk time detectable but negligible (-0.2%); threshold flags do not help.
- H4: age is strongly nonlinear (-1.2%), but the 45-year flag adds nothing beyond a smooth curve (+0.4). No 1981 step detected; low power (4% of rows) and approximate age.

#### H2
- H2 (XGBoost, GroupKFold, paired folds): base 11,303 vs +madori 11,179; diff -123 ± 94, 5/5 folds improved. Guess: -100 to -300. Verdict: small, consistent gain (~1.1%); not yet confirmed with repeated shuffles. Likely limited by area/room-count correlation.

#### H4
- Flag checks: is_new mean 0.158 (15.8%, matches 28,963 新築 rows); age_ge_45 mean 0.040 (4.0%, ~7,340 rows). Both valid binary columns. My guess of ~8% for age>=45 was wrong. Low prevalence limits power for H4; evaluate within the 45+ segment as well as overall.

#### H5
- 20.1% of rows are look-alikes (identical except listing ID). Fine `building_key` under-merges (13,476 of 22,843 municipality|town|stories combos hold both named and auto-titled rows), so the coarse key is the grouping variable. | Run baselines |

#### H7 results (GroupKFold, scored in yen)
| Model | MAE | RMSE | R² |
|---|---|---|---|
| Linear | 20,276 ± 499 | 42,478 | 0.70 |
| Linear (log target, clipped) | 15,181 ± 917 | 78,633 | -0.04 |
| Linear (log area) | 22,374 ± 469 | 50,899 | 0.57 |
| Linear (log area + log target) | 12,924 ± 483 | 39,627 | 0.74 |
| XGBoost | 11,303 ± 200 | 32,264 | 0.83 |
| XGBoost (log target) | 11,042 ± 209 | 31,646 | 0.83 |

- Log target alone explodes for linear (extrapolation on 340-560 m² units, expm1 amplifies). Log area alone hurts. Together: -36% MAE vs plain linear.
- XGBoost log gain (-261 MAE) is ~1.3x fold std: not decisive.
- Guess for linear(log): "big gain"; the reality needed the paired log area fix.

## Already resolved (data-audit findings)
- `jnc` and `bc` are listing IDs, not building IDs (repeats match exact duplicates).
- 20.1% of rows are look-alikes (identical except ID), so random splits are likely leaky. Motivates H5.
- Guess that 平屋 rents above market was **not supported** (median ¥80,000 vs ¥82,500).
- Bus entries end with `歩N分` too; reading that as station walk time would have corrupted H1 (caught before applying, via sample strings and a dedicated test).
- Stations per listing is capped at 3 (89% have exactly 3), so H6 mostly tests line count and access mode.
- `no_gratuity` rows have lower median rent (¥69,000 vs ¥91,000), consistent with `-` meaning "none" (provisional).
- Top rents (¥3M+) are real luxury units (218 to 415 m²), not errors.
- Title-based building key under-merges (same tower appears under a named key and an auto-title key), so grouped CV uses the coarse key.
- Random-split CV is optimistic for models that can memorize (RF gap +67%), but not for linear models. Model selection under random CV would have picked the wrong model (RF instead of XGBoost).
- Caveat: `group_coarse` may still leak slightly (same building under a different town or stories value), so grouped scores could be mildly optimistic. Defaults only, no tuning yet.
