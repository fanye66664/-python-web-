import re
from typing import Dict, Tuple

import pandas as pd

from .config import DATASET_SPECS
from .data_loader import LoadedDataset


def normalize_column_name(name: str) -> str:
    value = str(name).strip()
    value = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", "_", value)
    value = value.replace(".", "_")
    value = value.replace("-", "_")
    value = re.sub(r"[^0-9A-Za-z_]+", "_", value)
    value = re.sub(r"_+", "_", value)
    return value.strip("_").lower()


def normalize_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result.columns = [normalize_column_name(col) for col in result.columns]
    return result


def _time_columns_for(logical_name: str):
    for spec in DATASET_SPECS.values():
        if spec["logical_name"] == logical_name:
            return spec.get("time_columns", [])
    return []


def _convert_datetime_columns(frame: pd.DataFrame, logical_name: str) -> pd.DataFrame:
    result = frame.copy()
    for column in _time_columns_for(logical_name):
        if column in result.columns:
            converted = pd.to_datetime(result[column], errors="coerce", utc=True)
            result[column] = converted.dt.tz_convert(None)
    return result


def _convert_numeric_like_columns(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    for column in result.columns:
        if not pd.api.types.is_object_dtype(result[column]):
            continue

        series = result[column]
        non_null = series.dropna()
        if non_null.empty:
            continue

        converted = pd.to_numeric(series, errors="coerce")
        convertible_ratio = converted.notna().sum() / max(non_null.shape[0], 1)
        if convertible_ratio >= 0.95:
            result[column] = converted

    return result


def clean_dataset(dataset: LoadedDataset) -> Tuple[pd.DataFrame, dict]:
    frame = normalize_columns(dataset.frame)
    original_rows = len(frame)
    original_columns = len(frame.columns)

    frame = frame.replace(r"^\s*$", pd.NA, regex=True)
    duplicate_rows = int(frame.duplicated().sum())
    frame = frame.drop_duplicates().reset_index(drop=True)
    frame = _convert_datetime_columns(frame, dataset.logical_name)
    frame = _convert_numeric_like_columns(frame)
    frame.insert(0, "record_id", range(1, len(frame) + 1))
    frame.insert(1, "source_dataset", dataset.logical_name)

    missing_cells = int(frame.isna().sum().sum())
    report = {
        "dataset": dataset.logical_name,
        "source_file": dataset.source_file,
        "description": dataset.description,
        "raw_rows": dataset.raw_rows,
        "raw_columns": dataset.raw_columns,
        "cleaned_rows": len(frame),
        "cleaned_columns": len(frame.columns),
        "duplicate_rows_removed": duplicate_rows,
        "missing_cells": missing_cells,
        "file_size_bytes": dataset.file_size_bytes,
        "original_rows_before_dedup": original_rows,
        "original_columns_before_metadata": original_columns,
    }
    return frame, report


def clean_datasets(
    datasets: Dict[str, LoadedDataset], logger
) -> Tuple[Dict[str, pd.DataFrame], pd.DataFrame]:
    cleaned = {}
    reports = []
    for logical_name, dataset in datasets.items():
        logger.info("Cleaning dataset %s", logical_name)
        frame, report = clean_dataset(dataset)
        cleaned[logical_name] = frame
        reports.append(report)

    quality = pd.DataFrame(reports)
    return cleaned, quality


def build_column_quality_report(cleaned: Dict[str, pd.DataFrame]) -> pd.DataFrame:
    rows = []
    for dataset_name, frame in cleaned.items():
        total_rows = len(frame)
        for column in frame.columns:
            missing = int(frame[column].isna().sum())
            unique_values = int(frame[column].nunique(dropna=True))
            rows.append(
                {
                    "dataset": dataset_name,
                    "column": column,
                    "dtype": str(frame[column].dtype),
                    "missing_count": missing,
                    "missing_ratio": round(missing / total_rows, 6)
                    if total_rows
                    else 0,
                    "unique_values": unique_values,
                }
            )
    return pd.DataFrame(rows)

