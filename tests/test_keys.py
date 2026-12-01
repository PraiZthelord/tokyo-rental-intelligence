import numpy as np
import pytest
import pandas as pd
from src.geo import make_building_key

def row(title, muni, town, above, below, stations="S1"):
    return pd.Series({"Listing Title": title, "municipality": muni, "town": town,
                      "stories_above": above, "stories_below": below,
                      "Distances to Railway Stations": stations})

def test_same_building_different_unit_same_key():
    assert make_building_key(row("サンプルハイツ", "あきる野市", "伊奈", 2, 0)) == \
           make_building_key(row("サンプルハイツ", "あきる野市", "伊奈", 2, 0))

def test_different_named_buildings_differ():
    assert make_building_key(row("サンプルハイツ", "あきる野市", "伊奈", 2, 0)) != \
           make_building_key(row("テストレジデンス", "あきる野市", "伊奈", 2, 0))

def test_fullwidth_and_spaces_same_key():
    assert make_building_key(row("サンプルハイツ", "あきる野市", "伊奈", 2, 0)) == \
           make_building_key(row(" サ ン プ ル ハ イ ツ ", "あきる野市", "伊奈", 2, 0))

def test_auto_title_station_string_matters():
    t = "サンプル線 テスト駅 2階建 築10年"
    assert make_building_key(row(t, "稲城市", "矢野口", 2, 0, "S1")) != \
           make_building_key(row(t, "稲城市", "矢野口", 2, 0, "S2"))

def test_named_title_ignores_station_string():
    # The station string is only part of the key for auto-generated titles.
    assert make_building_key(row("サンプルハイツ", "テスト市", "テスト町", 3, 0, "S1")) == \
           make_building_key(row("サンプルハイツ", "テスト市", "テスト町", 3, 0, "S2"))


def test_different_town_differs():
    assert make_building_key(row("サンプルハイツ", "テスト市", "テスト町1", 3, 0)) != \
           make_building_key(row("サンプルハイツ", "テスト市", "テスト町2", 3, 0))


def test_different_stories_differs():
    assert make_building_key(row("サンプルハイツ", "テスト市", "テスト町", 3, 0)) != \
           make_building_key(row("サンプルハイツ", "テスト市", "テスト町", 5, 0))


@pytest.mark.parametrize("town, above, below", [
    (np.nan, 3, 0), (None, 3, 0), ("テスト町", np.nan, 0), ("テスト町", 3, np.nan), (np.nan, np.nan, np.nan),
])
def test_missing_values_do_not_raise(town, above, below):
    key = make_building_key(row("サンプルハイツ", "テスト市", town, above, below))
    assert isinstance(key, str) and key
