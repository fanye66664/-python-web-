from dataclasses import dataclass
from pathlib import Path
from typing import Dict, List

import pandas as pd

from .config import DATASET_SPECS


@dataclass
class LoadedDataset:
    source_file: str
    logical_name: str
    description: str
    path: Path
    file_size_bytes: int
    raw_rows: int
    raw_columns: int
    frame: pd.DataFrame


def load_datasets(input_dir: Path, logger) -> Dict[str, LoadedDataset]:
    if not input_dir.exists():
        raise FileNotFoundError("Input directory not found: {}".format(input_dir))

    datasets = {}
    missing_files: List[str] = []

    for source_file, spec in DATASET_SPECS.items():
        path = input_dir / source_file
        if not path.exists():
            missing_files.append(source_file)
            continue

        logger.info("Reading %s", path)
        frame = pd.read_csv(path, encoding="utf-8-sig", low_memory=False)
        logical_name = spec["logical_name"]
        datasets[logical_name] = LoadedDataset(
            source_file=source_file,
            logical_name=logical_name,
            description=spec["description"],
            path=path,
            file_size_bytes=path.stat().st_size,
            raw_rows=len(frame),
            raw_columns=len(frame.columns),
            frame=frame,
        )

    if missing_files:
        raise FileNotFoundError(
            "Missing required data files in {}: {}".format(
                input_dir, ", ".join(missing_files)
            )
        )

    logger.info("Loaded %d datasets", len(datasets))
    return datasets

