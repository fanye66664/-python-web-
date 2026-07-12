from typing import Dict

import pandas as pd

from .config import TOP_N


def _safe_count(frame: pd.DataFrame, column: str) -> int:
    if column not in frame.columns:
        return 0
    return int(frame[column].nunique(dropna=True))


def _series_stats(frame: pd.DataFrame, column: str) -> dict:
    if column not in frame.columns:
        return {}

    series = pd.to_numeric(frame[column], errors="coerce").dropna()
    if series.empty:
        return {}

    return {
        "column": column,
        "count": int(series.count()),
        "mean": float(series.mean()),
        "median": float(series.median()),
        "variance": float(series.var(ddof=0)),
        "std": float(series.std(ddof=0)),
        "min": float(series.min()),
        "max": float(series.max()),
        "range": float(series.max() - series.min()),
        "skew": float(series.skew()),
        "kurtosis": float(series.kurtosis()),
    }


def build_dataset_overview(cleaning_summary: pd.DataFrame) -> pd.DataFrame:
    result = cleaning_summary.copy()
    result["file_size_mb"] = (result["file_size_bytes"] / 1024 / 1024).round(3)
    selected = [
        "dataset",
        "source_file",
        "description",
        "raw_rows",
        "raw_columns",
        "cleaned_rows",
        "cleaned_columns",
        "duplicate_rows_removed",
        "missing_cells",
        "file_size_mb",
    ]
    return result[selected]


def build_web_access_summary(frame: pd.DataFrame) -> pd.DataFrame:
    summary = {
        "records": int(len(frame)),
        "time_start": "",
        "time_end": "",
        "users": _safe_count(frame, "user"),
        "client_ips": _safe_count(frame, "clientip"),
        "server_ips": _safe_count(frame, "serverip"),
        "hostnames": _safe_count(frame, "hostname"),
        "urls": _safe_count(frame, "url"),
        "url_categories": _safe_count(frame, "urlcategory"),
        "request_methods": _safe_count(frame, "requestmethod"),
        "response_codes": _safe_count(frame, "responsecode"),
    }

    if "timestamp" in frame.columns and frame["timestamp"].notna().any():
        summary["time_start"] = str(frame["timestamp"].min())
        summary["time_end"] = str(frame["timestamp"].max())

    for column in ["requestsize", "responsesize", "bytesin", "bytesout", "duration", "total_bytes"]:
        stats = _series_stats(frame, column)
        if stats:
            summary["{}_mean".format(column)] = round(stats["mean"], 4)
            summary["{}_median".format(column)] = round(stats["median"], 4)
            summary["{}_min".format(column)] = round(stats["min"], 4)
            summary["{}_max".format(column)] = round(stats["max"], 4)

    return pd.DataFrame([summary])


def build_numeric_descriptive_stats(frame: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for column in ["requestsize", "responsesize", "bytesin", "bytesout", "duration", "total_bytes"]:
        stats = _series_stats(frame, column)
        if stats:
            rows.append(stats)
    return pd.DataFrame(rows)


def value_counts_table(frame: pd.DataFrame, column: str, name: str, top_n: int = TOP_N) -> pd.DataFrame:
    if column not in frame.columns:
        return pd.DataFrame(columns=[name, "count", "ratio"])

    counts = frame[column].value_counts(dropna=False).head(top_n)
    total = max(len(frame), 1)
    return pd.DataFrame(
        {
            name: counts.index.astype(str),
            "count": counts.values,
            "ratio": (counts.values / total).round(6),
        }
    )


def build_traffic_by_hour(frame: pd.DataFrame) -> pd.DataFrame:
    if "event_hour_start" not in frame.columns:
        return pd.DataFrame(columns=["event_hour_start", "request_count", "total_bytes", "avg_duration"])

    grouped = (
        frame.groupby("event_hour_start")
        .agg(
            request_count=("record_id", "count"),
            total_bytes=("total_bytes", "sum"),
            avg_duration=("duration", "mean"),
        )
        .reset_index()
        .sort_values("event_hour_start")
    )
    grouped["event_hour_start"] = grouped["event_hour_start"].astype(str)
    return grouped


def build_correlation_table(frame: pd.DataFrame) -> pd.DataFrame:
    columns = [
        col
        for col in [
            "requestsize",
            "responsesize",
            "bytesin",
            "bytesout",
            "duration",
            "total_bytes",
            "event_hour",
            "user_freq",
            "clientip_freq",
            "hostname_freq",
        ]
        if col in frame.columns
    ]
    if not columns:
        return pd.DataFrame()
    return frame[columns].corr(numeric_only=True).round(6)


def analyze_web_access(frame: pd.DataFrame) -> Dict[str, pd.DataFrame]:
    reports = {
        "web_access_summary": build_web_access_summary(frame),
        "numeric_descriptive_stats": build_numeric_descriptive_stats(frame),
        "traffic_by_hour": build_traffic_by_hour(frame),
        "response_code_distribution": value_counts_table(frame, "responsecode", "responsecode"),
        "request_method_distribution": value_counts_table(frame, "requestmethod", "requestmethod"),
        "top_url_categories": value_counts_table(frame, "urlcategory", "urlcategory"),
        "top_hostnames": value_counts_table(frame, "hostname", "hostname"),
        "top_users": value_counts_table(frame, "user", "user"),
        "top_client_ips": value_counts_table(frame, "clientip", "clientip"),
        "duration_level_distribution": value_counts_table(frame, "duration_level", "duration_level"),
        "traffic_level_distribution": value_counts_table(frame, "traffic_level", "traffic_level"),
        "correlation_matrix": build_correlation_table(frame),
    }
    return reports

