from typing import Tuple

import numpy as np
import pandas as pd

from .config import MODEL_FEATURE_COLUMNS, RANDOM_STATE


def _prepare_model_features(frame: pd.DataFrame) -> Tuple[pd.DataFrame, pd.DataFrame]:
    columns = [column for column in MODEL_FEATURE_COLUMNS if column in frame.columns]
    features = frame[columns].copy()
    for column in features.columns:
        features[column] = pd.to_numeric(features[column], errors="coerce")
        median = features[column].median()
        if pd.isna(median):
            median = 0
        features[column] = features[column].fillna(median)
    return frame.copy(), features


def _rule_based_fallback(frame: pd.DataFrame, features: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    if features.empty:
        result["anomaly_label"] = 1
        result["anomaly_score"] = 0.0
        result["anomaly_reason"] = "no_numeric_features"
        return result

    z_scores = pd.DataFrame(index=features.index)
    for column in features.columns:
        std = features[column].std(ddof=0)
        if std == 0 or pd.isna(std):
            z_scores[column] = 0.0
        else:
            z_scores[column] = (features[column] - features[column].mean()) / std

    max_abs_z = z_scores.abs().max(axis=1)
    result["anomaly_score"] = max_abs_z.round(6)
    result["anomaly_label"] = np.where(max_abs_z >= 3.0, -1, 1)
    result["anomaly_reason"] = "rule_based_z_score"
    return result


def _numpy_kmeans_anomaly(frame: pd.DataFrame, features: pd.DataFrame, clusters: int = 3) -> pd.DataFrame:
    if features.empty or len(features) < clusters:
        return _rule_based_fallback(frame, features)

    values = features.to_numpy(dtype=float)
    means = values.mean(axis=0)
    stds = values.std(axis=0)
    stds[stds == 0] = 1.0
    scaled = (values - means) / stds

    order_column = 0
    ordered = scaled[np.argsort(scaled[:, order_column])]
    split_indexes = np.linspace(0, len(ordered) - 1, clusters).astype(int)
    centers = ordered[split_indexes].copy()

    labels = np.zeros(len(scaled), dtype=int)
    for _ in range(60):
        distances = np.linalg.norm(scaled[:, None, :] - centers[None, :, :], axis=2)
        new_labels = distances.argmin(axis=1)
        new_centers = centers.copy()
        for cluster_id in range(clusters):
            members = scaled[new_labels == cluster_id]
            if len(members):
                new_centers[cluster_id] = members.mean(axis=0)
        if np.array_equal(labels, new_labels) and np.allclose(centers, new_centers):
            break
        labels = new_labels
        centers = new_centers

    distances = np.linalg.norm(scaled - centers[labels], axis=1)
    threshold = np.quantile(distances, 0.97)

    result = frame.copy()
    result["cluster"] = labels
    result["anomaly_score"] = np.round(distances, 6)
    result["anomaly_label"] = np.where(distances >= threshold, -1, 1)
    result["anomaly_reason"] = "numpy_kmeans_distance"
    return result


def detect_anomalies(frame: pd.DataFrame, logger) -> pd.DataFrame:
    result, features = _prepare_model_features(frame)
    output_columns = [
        "record_id",
        "timestamp",
        "user",
        "clientip",
        "hostname",
        "urlcategory",
        "requestmethod",
        "responsecode",
        "requestsize",
        "responsesize",
        "duration",
        "total_bytes",
        "cluster",
        "anomaly_label",
        "anomaly_score",
        "anomaly_reason",
    ]

    if len(result) < 20 or features.empty:
        logger.info("Using statistical fallback anomaly detection because sample size is small")
        modeled = _rule_based_fallback(result, features)
    else:
        try:
            from sklearn.ensemble import IsolationForest
            from sklearn.preprocessing import StandardScaler

            scaled = StandardScaler().fit_transform(features)
            model = IsolationForest(
                n_estimators=160,
                contamination=0.03,
                random_state=RANDOM_STATE,
            )
            labels = model.fit_predict(scaled)
            scores = -model.decision_function(scaled)
            modeled = result.copy()
            modeled["anomaly_label"] = labels
            modeled["anomaly_score"] = scores.round(6)
            modeled["anomaly_reason"] = "isolation_forest"
            logger.info("IsolationForest anomaly detection completed")
        except Exception as exc:
            logger.warning(
                "IsolationForest unavailable or incompatible; using NumPy KMeans anomaly detection: %s",
                exc,
            )
            modeled = _numpy_kmeans_anomaly(result, features)

    for column in output_columns:
        if column not in modeled.columns:
            modeled[column] = pd.NA

    return modeled[output_columns].sort_values(
        ["anomaly_label", "anomaly_score"], ascending=[True, False]
    )


def build_model_summary(model_result: pd.DataFrame) -> pd.DataFrame:
    total = len(model_result)
    anomalies = int((model_result["anomaly_label"] == -1).sum()) if total else 0
    normal = total - anomalies
    return pd.DataFrame(
        [
            {
                "model": model_result["anomaly_reason"].dropna().iloc[0]
                if total
                else "none",
                "total_records": total,
                "normal_records": normal,
                "anomaly_records": anomalies,
                "anomaly_ratio": round(anomalies / total, 6) if total else 0,
            }
        ]
    )
