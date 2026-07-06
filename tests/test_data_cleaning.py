import numpy as np
import pandas as pd
import pytest

from src.utils.data_cleaning import (
    clean_dataframe,
    encode_categorical,
    handle_missing_values,
    remove_outliers_iqr,
    scale_min_max,
)


@pytest.fixture
def raw_df():
    return pd.DataFrame(
        {
            "age": [25, np.nan, 30, 45, 200],  # 200 is an outlier
            "income": [40000, 52000, np.nan, 61000, 58000],
            "city": ["Jaipur", "Delhi", "Mumbai", np.nan, "Jaipur"],
        }
    )


def test_handle_missing_values_fills_numeric_with_median(raw_df):
    result = handle_missing_values(raw_df)
    assert result["age"].isna().sum() == 0
    assert result["income"].isna().sum() == 0


def test_handle_missing_values_fills_categorical_with_mode(raw_df):
    result = handle_missing_values(raw_df)
    assert result["city"].isna().sum() == 0
    assert result["city"].iloc[3] == "Jaipur"  # most frequent value


def test_remove_outliers_iqr_drops_extreme_row():
    df = pd.DataFrame({"value": [10, 12, 11, 13, 12, 1000]})
    result = remove_outliers_iqr(df, columns=["value"])
    assert 1000 not in result["value"].values
    assert len(result) == 5


def test_encode_categorical_creates_dummy_columns():
    df = pd.DataFrame({"city": ["Jaipur", "Delhi", "Mumbai"]})
    result = encode_categorical(df)
    assert "city_Jaipur" in result.columns
    assert "city_Delhi" in result.columns
    assert "city" not in result.columns


def test_scale_min_max_bounds_values_between_zero_and_one():
    df = pd.DataFrame({"value": [10, 20, 30, 40, 50]})
    result = scale_min_max(df, columns=["value"])
    assert result["value"].min() == 0.0
    assert result["value"].max() == 1.0


def test_clean_dataframe_end_to_end_produces_no_nulls(raw_df):
    result = clean_dataframe(raw_df)
    assert result.isna().sum().sum() == 0
    # numeric columns should be scaled into [0, 1]
    assert result["age"].max() <= 1.0
    assert result["age"].min() >= 0.0
