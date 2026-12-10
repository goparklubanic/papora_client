import pandas as pd
from app.services.transform_service import build_payload


def test_build_payload_uses_csv_schema_and_numeric_types():
    frame = pd.DataFrame([{
        "ID_indikator": "01-00-00-00-00-01",
        "Kategori": "Tujuan",
        "Deskripsi kategori": "Meningkatkan derajat pendidikan",
        "Indikator": "Rata rata lama sekolah",
        "Tahun": "2026",
        "Triwulan": "1",
        "Target Kinerja": "0",
        "Realisasi Kinerja": "0",
        "Capaian Kinerja": "0",
        "Permasalahan": "abc",
        "solusi": "def",
        "Analisa": "ghi",
        "Target Keuangan": "0",
        "Realisasi Keuangan": "0",
        "Capaian Keuangan": "0",
    }])

    payload = build_payload(frame)
    record = payload["data"][0]

    assert record["ID_indikator"] == "01-00-00-00-00-01"
    assert record["Tahun"] == 2026
    assert record["Triwulan"] == 1
    assert record["Target Kinerja"] == 0
    assert isinstance(record["Target Kinerja"], int)
    assert record["Permasalahan"] == "abc"
