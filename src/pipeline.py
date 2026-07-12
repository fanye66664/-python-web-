import json
from datetime import datetime
from pathlib import Path
from typing import Dict, Optional

from .analyzer import analyze_web_access, build_dataset_overview
from .cleaner import build_column_quality_report, clean_datasets
from .config import CORE_DATASET, DEFAULT_INPUT_DIR, DEFAULT_OUTPUT_DIR
from .data_loader import load_datasets
from .exporter import (
    clean_generated_output,
    ensure_output_dirs,
    export_chart_index,
    export_cleaned_datasets,
    export_json,
    export_reports,
)
from .feature_engineering import add_web_access_features
from .logger import setup_logger
from .modeler import build_model_summary, detect_anomalies
from .visualizer import generate_charts


def _resolve_path(path: Optional[str], default: Path) -> Path:
    if path is None:
        return default
    return Path(path).resolve()


def run_pipeline(
    input_dir: Optional[str] = None,
    output_dir: Optional[str] = None,
    clean_output: bool = False,
) -> Dict[str, object]:
    input_path = _resolve_path(input_dir, DEFAULT_INPUT_DIR)
    output_path = _resolve_path(output_dir, DEFAULT_OUTPUT_DIR)
    if clean_output:
        clean_generated_output(output_path)
    output_dirs = ensure_output_dirs(output_path)
    logger = setup_logger(output_path)

    started_at = datetime.now()
    logger.info("Pipeline started")
    logger.info("Input directory: %s", input_path)
    logger.info("Output directory: %s", output_path)

    datasets = load_datasets(input_path, logger)
    cleaned, cleaning_summary = clean_datasets(datasets, logger)

    if CORE_DATASET not in cleaned:
        raise KeyError("Core dataset not found after cleaning: {}".format(CORE_DATASET))

    core_frame = add_web_access_features(cleaned[CORE_DATASET])
    cleaned[CORE_DATASET] = core_frame
    core_mask = cleaning_summary["dataset"] == CORE_DATASET
    cleaning_summary.loc[core_mask, "cleaned_rows"] = len(core_frame)
    cleaning_summary.loc[core_mask, "cleaned_columns"] = len(core_frame.columns)
    cleaning_summary.loc[core_mask, "missing_cells"] = int(core_frame.isna().sum().sum())

    data_quality = build_column_quality_report(cleaned)
    dataset_overview = build_dataset_overview(cleaning_summary)
    web_reports = analyze_web_access(core_frame)
    model_result = detect_anomalies(core_frame, logger)
    model_summary = build_model_summary(model_result)

    all_reports = {
        "dataset_overview": dataset_overview,
        "data_quality_report": data_quality,
    }
    all_reports.update(web_reports)
    all_reports["model_result"] = model_result
    all_reports["model_summary"] = model_summary

    cleaned_paths = export_cleaned_datasets(cleaned, output_dirs["cleaned"], logger)
    report_paths = export_reports(all_reports, output_dirs["reports"], logger)
    charts = generate_charts(core_frame, web_reports, model_result, output_dirs["charts"], logger)
    chart_index_path = export_chart_index(charts, output_dirs["reports"], logger)

    finished_at = datetime.now()
    duration_seconds = round((finished_at - started_at).total_seconds(), 3)

    run_summary = {
        "status": "success",
        "started_at": started_at.isoformat(timespec="seconds"),
        "finished_at": finished_at.isoformat(timespec="seconds"),
        "duration_seconds": duration_seconds,
        "input_dir": str(input_path),
        "output_dir": str(output_path),
        "dataset_count": len(cleaned),
        "cleaned_files": cleaned_paths,
        "report_files": report_paths,
        "chart_index": chart_index_path,
        "chart_count": len(charts),
        "charts": charts,
        "core_dataset": CORE_DATASET,
        "core_records": int(len(core_frame)),
        "model": model_summary.to_dict(orient="records")[0] if not model_summary.empty else {},
    }

    summary_path = output_dirs["reports"] / "run_summary.json"
    export_json(run_summary, summary_path, logger)
    run_summary["run_summary"] = str(summary_path)

    logger.info("Pipeline completed in %.3f seconds", duration_seconds)
    return run_summary


def load_run_summary(output_dir: Optional[str] = None) -> Dict[str, object]:
    output_path = _resolve_path(output_dir, DEFAULT_OUTPUT_DIR)
    summary_path = output_path / "reports" / "run_summary.json"
    if not summary_path.exists():
        return {"status": "missing", "message": "run_summary.json has not been generated"}
    with summary_path.open("r", encoding="utf-8") as handle:
        return json.load(handle)
