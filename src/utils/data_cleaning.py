"""
Core data cleaning and feature-preparation logic used by the Lambda function.

This module is pure Python/Pandas/NumPy with no AWS dependencies, so it can be
unit-tested and run locally without any cloud resources.
"""

import numpy as np
import pandas as pd


def handle_missing_values(df: pd.DataFrame) -> pd.DataFrame:
    """
    Fill missing numeric values with the column median and missing categorical
    values with the column mode. Drops any row that is still entirely empty.
    """
    df = df.copy()
    df = df.dropna(how="all")

    for col in df.columns:
        if df[col].isna().sum() == 0:
            continue
        if pd.api.types.is_numeric_dtype(df[col]):
            median_val = df[col].median()
            df[col] = df[col].fillna(median_val)
        else:
            mode_series = df[col].mode(dropna=True)
            fill_val = mode_series.iloc[0] if not mode_series.empty else "unknown"
            df[col] = df[col].fillna(fill_val)

    return df


def remove_outliers_iqr(df: pd.DataFrame, columns=None, factor: float = 1.5) -> pd.DataFrame:
    """
    Remove rows containing outliers in the given numeric columns using the
    Interquartile Range (IQR) method. If `columns` is None, all numeric columns
    are checked.
    """
    df = df.copy()
    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns

    mask = pd.Series(True, index=df.index)
    for col in columns:
        q1 = df[col].quantile(0.25)
        q3 = df[col].quantile(0.75)
        iqr = q3 - q1
        lower = q1 - factor * iqr
        upper = q3 + factor * iqr
        mask &= df[col].between(lower, upper)

    return df[mask]


def encode_categorical(df: pd.DataFrame, columns=None) -> pd.DataFrame:
    """
    One-hot encode categorical columns. If `columns` is None, all object/category
    dtype columns are encoded automatically.
    """
    df = df.copy()
    if columns is None:
        columns = df.select_dtypes(include=["object", "category"]).columns.tolist()

    if not columns:
        return df

    return pd.get_dummies(df, columns=columns, drop_first=False)


def scale_min_max(df: pd.DataFrame, columns=None) -> pd.DataFrame:
    """
    Apply Min-Max normalization (scales values to the 0-1 range) to numeric columns.
    """
    df = df.copy()
    if columns is None:
        columns = df.select_dtypes(include=[np.number]).columns

    for col in columns:
        col_min = df[col].min()
        col_max = df[col].max()
        if col_max - col_min == 0:
            df[col] = 0.0
        else:
            df[col] = (df[col] - col_min) / (col_max - col_min)

    return df


def clean_dataframe(df: pd.DataFrame) -> pd.DataFrame:
    """
    Full preprocessing pipeline applied to a raw DataFrame:
    1. Handle missing values
    2. Remove outliers (numeric columns, IQR method)
    3. One-hot encode categorical columns
    4. Min-Max scale numeric columns

    Returns a new, cleaned DataFrame ready for downstream analysis or ML training.
    """
    df = handle_missing_values(df)
    df = remove_outliers_iqr(df)
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    df = encode_categorical(df)
    df = scale_min_max(df, columns=numeric_cols)
    return df.reset_index(drop=True)
