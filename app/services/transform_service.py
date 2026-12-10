import math
import pandas as pd

from app.core.config import REQUIRED_CSV_COLUMNS

INTEGER_COLUMNS = ("Tahun", "Triwulan")
NUMBER_COLUMNS = (
    "Target Kinerja",
    "Realisasi Kinerja",
    "Capaian Kinerja",
    "Target Keuangan",
    "Realisasi Keuangan",
    "Capaian Keuangan",
)
TEXT_COLUMNS = (
    "ID_indikator",
    "Kategori",
    "Deskripsi kategori",
    "Indikator",
    "Permasalahan",
    "solusi",
    "Analisa",
)


def _to_int(value, field_name):
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        raise ValueError(f"Field '{field_name}' must be an integer; got {value!r}")
    if not math.isfinite(number) or not number.is_integer():
        raise ValueError(f"Field '{field_name}' must be an integer; got {value!r}")
    return int(number)


def _to_number(value, field_name):
    try:
        number = float(str(value).strip())
    except (TypeError, ValueError):
        raise ValueError(f"Field '{field_name}' must be numeric; got {value!r}")
    if not math.isfinite(number):
        raise ValueError(f"Field '{field_name}' must be a finite number")
    # Emit JSON integers for values such as 0 and 10, not 0.0 and 10.0.
    return int(number) if number.is_integer() else number


def row_to_record(row: dict) -> dict:
    """Map one CSV row to the API record, preserving the CSV field names."""
    record = {}

    for field in TEXT_COLUMNS:
        record[field] = str(row[field]).strip()

    for field in INTEGER_COLUMNS:
        record[field] = _to_int(row[field], field)

    for field in NUMBER_COLUMNS:
        record[field] = _to_number(row[field], field)

    return record


def build_payload(frame: pd.DataFrame) -> dict:
    missing = [col for col in REQUIRED_CSV_COLUMNS if col not in frame.columns]
    if missing:
        raise ValueError("Missing column(s): " + ", ".join(missing))

    records = [
        row_to_record(row)
        for row in frame.to_dict(orient="records")
    ]

    # Assumption pending confirmation of the API contract:
    # one POST per batch, with all records inside the "data" property.
    return {"data": records}
