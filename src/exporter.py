import json
import shutil
from pathlib import Path
from typing import Dict, Iterable

import pandas as pd

from .config import OUTPUT_SUBDIRS, PROJECT_ROOT


def ensure_output_dirs(output_dir: Path) -> Dict[str, Path]:
    output_dir.mkdir(parents=True, exist_ok=True)
    dirs = {}
    for key, subdir in OUTPUT_SUBDIRS.items():
        path = output_dir / subdir
        path.mkdir(parents=True, exist_ok=True)
        dirs[key] = path
    return dirs


def clean_generated_output(output_dir: Path) -> None:
    resolved_output = output_dir.resolve()
    project_root = PROJECT_ROOT.resolve()

    if resolved_output == project_root:
        raise ValueError("Refusing to clean project root as output directory")
    if project_root not in resolved_output.parents:
        raise ValueError("Refusing to clean output outside project root: {}".format(resolved_output))

    for subdir in OUTPUT_SUBDIRS.values():
        path = resolved_output / subdir
        if path.exists():
            shutil.rmtree(path)


def export_cleaned_datasets(cleaned: Dict[str, pd.DataFrame], cleaned_dir: Path, logger) -> Dict[str, str]:
    paths = {}
    for dataset_name, frame in cleaned.items():
        path = cleaned_dir / "{}_cleaned.csv".format(dataset_name)
        frame.to_csv(path, index=False, encoding="utf-8-sig")
        paths[dataset_name] = str(path)
        logger.info("Wrote cleaned dataset %s", path)
    return paths


def export_reports(reports: Dict[str, pd.DataFrame], reports_dir: Path, logger) -> Dict[str, str]:
    paths = {}
    for report_name, frame in reports.items():
        path = reports_dir / "{}.csv".format(report_name)
        write_index = report_name == "correlation_matrix"
        frame.to_csv(path, index=write_index, encoding="utf-8-sig")
        paths[report_name] = str(path)
        logger.info("Wrote report %s", path)
    return paths


def export_chart_index(charts: Iterable[dict], reports_dir: Path, logger) -> str:
    frame = pd.DataFrame(list(charts))
    path = reports_dir / "charts_index.csv"
    frame.to_csv(path, index=False, encoding="utf-8-sig")
    logger.info("Wrote chart index %s", path)
    return str(path)


def export_json(payload: dict, path: Path, logger) -> str:
    with path.open("w", encoding="utf-8") as handle:
        json.dump(payload, handle, ensure_ascii=False, indent=2, default=str)
    logger.info("Wrote json %s", path)
    return str(path)
