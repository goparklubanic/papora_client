import pytest

from app.core.config import REQUIRED_CSV_COLUMNS
from app.services.csv_service import validate_csv, iter_csv_batches


def write_csv(path, rows):
    header = ",".join(REQUIRED_CSV_COLUMNS)
    body = "\n".join(
        ",".join(str(row[column]) for column in REQUIRED_CSV_COLUMNS)
        for row in rows
    )
    path.write_text(f"{header}\n{body}\n", encoding="utf-8")


def sample_row(indicator="Rata rata lama sekolah"):
    return {
        "ID_indikator": "01-00-00-00-00-01",
        "Kategori": "Tujuan",
        "Deskripsi kategori": "Meningkatkan derajat pendidikan",
        "Indikator": indicator,
        "Tahun": 2026,
        "Triwulan": 1,
        "Target Kinerja": 0,
        "Realisasi Kinerja": 0,
        "Capaian Kinerja": 0,
        "Permasalahan": "abc",
        "solusi": "def",
        "Analisa": "ghi",
        "Target Keuangan": 0,
        "Realisasi Keuangan": 0,
        "Capaian Keuangan": 0,
    }


def test_validate_and_chunk_csv(tmp_path):
    path = tmp_path / "input.csv"
    write_csv(
        path,
        [
            sample_row("Rata rata lama sekolah"),
            sample_row("Harapan Lama Sekolah"),
        ],
    )

    validate_csv(str(path))
    chunks = list(iter_csv_batches(str(path), 1))

    assert len(chunks) == 2
    assert chunks[0].iloc[0]["Indikator"] == "Rata rata lama sekolah"
    assert chunks[1].iloc[0]["Indikator"] == "Harapan Lama Sekolah"


def test_missing_column_fails(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("id,name\n1,Ada\n", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_csv(str(path))
