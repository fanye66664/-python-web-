from pathlib import Path
from typing import Dict, List

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import pandas as pd


def _setup_style():
    plt.rcParams["figure.dpi"] = 120
    plt.rcParams["savefig.dpi"] = 160
    plt.rcParams["axes.grid"] = True
    plt.rcParams["grid.alpha"] = 0.25
    plt.rcParams["axes.unicode_minus"] = False


def _save(fig, path: Path) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    fig.tight_layout()
    fig.savefig(path, bbox_inches="tight")
    plt.close(fig)
    return str(path)


def _bar_chart(table: pd.DataFrame, x_col: str, y_col: str, title: str, output_path: Path) -> str:
    fig, ax = plt.subplots(figsize=(9, 5))
    ax.bar(table[x_col].astype(str), table[y_col], color="#3366cc")
    ax.set_title(title)
    ax.set_xlabel(x_col)
    ax.set_ylabel(y_col)
    ax.tick_params(axis="x", rotation=35)
    return _save(fig, output_path)


def _barh_chart(table: pd.DataFrame, label_col: str, value_col: str, title: str, output_path: Path) -> str:
    plot_data = table.iloc[::-1]
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.barh(plot_data[label_col].astype(str), plot_data[value_col], color="#2c7fb8")
    ax.set_title(title)
    ax.set_xlabel(value_col)
    ax.set_ylabel(label_col)
    return _save(fig, output_path)


def _boxplot_with_labels(ax, data, labels):
    try:
        return ax.boxplot(data, tick_labels=labels, showfliers=False)
    except TypeError:
        return ax.boxplot(data, labels=labels, showfliers=False)


def generate_charts(
    core_frame: pd.DataFrame,
    reports: Dict[str, pd.DataFrame],
    model_result: pd.DataFrame,
    charts_dir: Path,
    logger,
) -> List[dict]:
    _setup_style()
    generated = []

    def add(name: str, path: str, description: str):
        generated.append({"chart": name, "path": path, "description": description})

    try:
        traffic = reports.get("traffic_by_hour", pd.DataFrame())
        if not traffic.empty:
            fig, ax1 = plt.subplots(figsize=(11, 5))
            ax1.plot(
                pd.to_datetime(traffic["event_hour_start"]),
                traffic["request_count"],
                marker="o",
                color="#1f77b4",
                label="Request count",
            )
            ax1.set_title("Web access trend by hour")
            ax1.set_xlabel("Hour")
            ax1.set_ylabel("Request count")
            fig.autofmt_xdate()
            path = _save(fig, charts_dir / "traffic_trend_by_hour.png")
            add("traffic_trend_by_hour", path, "Hourly web request trend")
    except Exception as exc:
        logger.exception("Failed to generate traffic trend chart: %s", exc)

    chart_specs = [
        (
            "response_code_distribution",
            "responsecode",
            "count",
            "Response code distribution",
            "response_code_distribution.png",
        ),
        (
            "request_method_distribution",
            "requestmethod",
            "count",
            "Request method distribution",
            "request_method_distribution.png",
        ),
    ]
    for report_key, x_col, y_col, title, filename in chart_specs:
        try:
            table = reports.get(report_key, pd.DataFrame())
            if not table.empty:
                path = _bar_chart(table, x_col, y_col, title, charts_dir / filename)
                add(report_key, path, title)
        except Exception as exc:
            logger.exception("Failed to generate %s: %s", report_key, exc)

    horizontal_specs = [
        ("top_url_categories", "urlcategory", "Top URL categories", "top_url_categories.png"),
        ("top_hostnames", "hostname", "Top hostnames", "top_hostnames.png"),
        ("top_users", "user", "Top users", "top_users.png"),
        ("top_client_ips", "clientip", "Top client IPs", "top_client_ips.png"),
    ]
    for report_key, label_col, title, filename in horizontal_specs:
        try:
            table = reports.get(report_key, pd.DataFrame())
            if not table.empty:
                path = _barh_chart(table, label_col, "count", title, charts_dir / filename)
                add(report_key, path, title)
        except Exception as exc:
            logger.exception("Failed to generate %s: %s", report_key, exc)

    try:
        if "duration" in core_frame.columns:
            fig, ax = plt.subplots(figsize=(9, 5))
            ax.hist(core_frame["duration"].dropna(), bins=30, color="#31a354", edgecolor="white")
            ax.set_title("Duration distribution")
            ax.set_xlabel("Duration")
            ax.set_ylabel("Count")
            path = _save(fig, charts_dir / "duration_distribution.png")
            add("duration_distribution", path, "Request duration distribution")
    except Exception as exc:
        logger.exception("Failed to generate duration distribution: %s", exc)

    try:
        box_cols = [
            col
            for col in ["requestsize", "responsesize", "total_bytes"]
            if col in core_frame.columns
        ]
        if box_cols:
            fig, ax = plt.subplots(figsize=(9, 5))
            _boxplot_with_labels(ax, [core_frame[col].dropna() for col in box_cols], box_cols)
            ax.set_title("Traffic size boxplot")
            ax.set_ylabel("Bytes")
            path = _save(fig, charts_dir / "traffic_size_boxplot.png")
            add("traffic_size_boxplot", path, "Request and response size distribution")
    except Exception as exc:
        logger.exception("Failed to generate traffic size boxplot: %s", exc)

    try:
        corr = reports.get("correlation_matrix", pd.DataFrame())
        if not corr.empty:
            fig, ax = plt.subplots(figsize=(9, 7))
            image = ax.imshow(corr.values, cmap="RdYlBu_r", vmin=-1, vmax=1)
            ax.set_xticks(range(len(corr.columns)))
            ax.set_yticks(range(len(corr.index)))
            ax.set_xticklabels(corr.columns, rotation=45, ha="right")
            ax.set_yticklabels(corr.index)
            ax.set_title("Numeric feature correlation heatmap")
            fig.colorbar(image, ax=ax)
            path = _save(fig, charts_dir / "correlation_heatmap.png")
            add("correlation_heatmap", path, "Correlation matrix of numeric features")
    except Exception as exc:
        logger.exception("Failed to generate correlation heatmap: %s", exc)

    try:
        if not model_result.empty and "duration" in model_result.columns:
            normal = model_result[model_result["anomaly_label"] != -1]
            anomalies = model_result[model_result["anomaly_label"] == -1]
            fig, ax = plt.subplots(figsize=(9, 5))
            ax.scatter(normal["total_bytes"], normal["duration"], s=14, alpha=0.45, label="Normal")
            ax.scatter(
                anomalies["total_bytes"],
                anomalies["duration"],
                s=28,
                color="#d62728",
                alpha=0.8,
                label="Anomaly",
            )
            ax.set_title("Anomaly detection result")
            ax.set_xlabel("Total bytes")
            ax.set_ylabel("Duration")
            ax.legend()
            path = _save(fig, charts_dir / "anomaly_detection_result.png")
            add("anomaly_detection_result", path, "Clustering-based anomaly detection result")
    except Exception as exc:
        logger.exception("Failed to generate anomaly chart: %s", exc)

    logger.info("Generated %d charts", len(generated))
    return generated
