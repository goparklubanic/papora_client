import csv
from pathlib import Path
from typing import Iterator

import pandas as pd

from app.core.config import REQUIRED_CSV_COLUMNS


def count_csv_data_rows(file_path: str) -> int:
    """Count data records (excluding the header), respecting quoted newlines."""
    with Path(file_path).open("r", encoding="utf-8-sig", newline="") as handle:
        reader = csv.reader(handle)
        try:
            next(reader)
        except StopIteration:
            raise ValueError("CSV file is empty.")
        return sum(1 for _ in reader)


def validate_csv(file_path: str) -> None:
    """Validate that the CSV has a header and all required columns."""
    try:
        header = pd.read_csv(file_path, nrows=0, encoding="utf-8-sig")
    except Exception as exc:
        raise ValueError(f"Cannot read CSV header: {exc}") from exc

    columns = [str(column).strip() for column in header.columns]
    missing = [name for name in REQUIRED_CSV_COLUMNS if name not in columns]
    if missing:
        raise ValueError(
            "CSV is missing required column(s): " + ", ".join(missing)
        )


def iter_csv_batches(file_path: str, batch_size: int) -> Iterator[pd.DataFrame]:
    if batch_size < 1:
        raise ValueError("Batch size must be at least 1.")

    validate_csv(file_path)
    try:
        for chunk in pd.read_csv(
            file_path,
            chunksize=batch_size,
            encoding="utf-8-sig",
            dtype=str,
            keep_default_na=False,
        ):
            chunk.columns = [str(column).strip() for column in chunk.columns]
            yield chunk
    except Exception as exc:
        raise ValueError(f"Error while reading CSV data: {exc}") from exc
