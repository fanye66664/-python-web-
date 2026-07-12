import pandas as pd

from .config import CORE_NUMERIC_COLUMNS


def add_web_access_features(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()

    for column in CORE_NUMERIC_COLUMNS:
        if column in result.columns:
            result[column] = pd.to_numeric(result[column], errors="coerce")

    if "timestamp" in result.columns:
        result["event_date"] = result["timestamp"].dt.date.astype(str)
        result["event_hour"] = result["timestamp"].dt.hour
        result["event_weekday"] = result["timestamp"].dt.day_name()
        result["event_hour_start"] = result["timestamp"].dt.floor("h")

    if "requestsize" in result.columns and "responsesize" in result.columns:
        result["total_bytes"] = result["requestsize"].fillna(0) + result[
            "responsesize"
        ].fillna(0)
    elif "bytesin" in result.columns and "bytesout" in result.columns:
        result["total_bytes"] = result["bytesin"].fillna(0) + result[
            "bytesout"
        ].fillna(0)
    else:
        result["total_bytes"] = 0

    if "responsecode" in result.columns:
        result["response_family"] = (
            (result["responsecode"] // 100).fillna(0).astype(int).astype(str) + "xx"
        )
        result["is_success"] = result["responsecode"].between(200, 399)

    if "duration" in result.columns:
        result["duration_level"] = pd.cut(
            result["duration"],
            bins=[-1, 100, 300, 600, float("inf")],
            labels=["fast", "normal", "slow", "very_slow"],
        ).astype(str)

    if "total_bytes" in result.columns:
        result["traffic_level"] = pd.cut(
            result["total_bytes"],
            bins=[-1, 1024, 10 * 1024, 100 * 1024, float("inf")],
            labels=["tiny", "small", "medium", "large"],
        ).astype(str)

    for column in ["user", "clientip", "hostname"]:
        if column in result.columns:
            counts = result[column].value_counts(dropna=False)
            result["{}_freq".format(column)] = result[column].map(counts).fillna(0)

    if "url" in result.columns:
        result["url_length"] = result["url"].fillna("").astype(str).str.len()

    return result
