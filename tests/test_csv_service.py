import pytest
from app.services.csv_service import validate_csv, iter_csv_batches


def test_validate_and_chunk_csv(tmp_path):
    path = tmp_path / "input.csv"
    path.write_text(
        "id,name,email\n1,Ada,ada@example.com\n2,Lin,lin@example.com\n",
        encoding="utf-8",
    )
    validate_csv(str(path))
    chunks = list(iter_csv_batches(str(path), 1))
    assert len(chunks) == 2
    assert chunks[0].iloc[0]["name"] == "Ada"


def test_missing_column_fails(tmp_path):
    path = tmp_path / "bad.csv"
    path.write_text("id,name\n1,Ada\n", encoding="utf-8")
    with pytest.raises(ValueError):
        validate_csv(str(path))
