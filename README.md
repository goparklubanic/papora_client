# CSV API Client

A cross-platform PySide6 desktop application for reading a fixed-schema CSV file,
transforming rows into JSON batches, and POSTing them to an API using HTTP Basic
Authentication. Develop on Linux; build the Windows executable with GitHub Actions.

## 1. Requirements

- Python 3.10 or newer
- Linux for development (Windows is also supported)
- Network access to the target API

## 2. Setup on Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
python main.py
```

## 3. Configure the CSV schema and API payload

Edit `app/core/config.py`.

The starter project is configured for the supplied fixed CSV schema:

- `ID_indikator`
- `Kategori`
- `Deskripsi kategori`
- `Indikator`
- `Tahun`
- `Triwulan`
- `Target Kinerja`
- `Realisasi Kinerja`
- `Capaian Kinerja`
- `Permasalahan`
- `solusi`
- `Analisa`
- `Target Keuangan`
- `Realisasi Keuangan`
- `Capaian Keuangan`

The configured schema matches the sample CSV provided in the conversation. Numeric fields are converted to JSON numbers; text fields remain strings. The default request body is:

```json
{
  "_token": "<CSRF token>",
  "data": [
    {
      "ID_indikator": "01-00-00-00-00-01",
      "Kategori": "Tujuan",
      "Deskripsi kategori": "...",
      "Indikator": "Rata rata lama sekolah",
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
      "Capaian Keuangan": 0
    }
  ]
}
```

The application sends one HTTP POST per batch. The batch size is configurable
in the GUI. The endpoint must accept the JSON envelope shown above, or you must
adapt `build_payload()` in `app/services/transform_service.py`.

### CSRF token (Laravel)

Before the first batch is uploaded, the app sends `GET <origin>/pcpy/getcsrft`,
where `<origin>` is taken from the upload endpoint. For example, an upload to
`https://api.example.com/api/pcpy/upload` fetches the token from
`https://api.example.com/pcpy/getcsrft`. The response must be JSON containing:

```json
{ "csrf_token": "ZuCQAsez..." }
```

The token is added to every request body as `"_token"` (the Laravel convention)
and also sent as the `X-CSRF-TOKEN` header. If the API replies with HTTP 419
(token expired), the app refreshes the token once and retries that batch.

The path, response field, payload field, and header name are configurable in
`app/core/config.py` (`CSRF_PATH`, `CSRF_RESPONSE_FIELD`, `CSRF_PAYLOAD_FIELD`,
`CSRF_HEADER_NAME`). If your API expects the token in a differently named field,
change `CSRF_PAYLOAD_FIELD`.

## 4. Run tests

```bash
pip install pytest
pytest -q
```

The tests cover CSV validation and payload transformation. They do not call a
real API.

## 5. Build locally

PyInstaller builds for the operating system on which it runs. To build a Windows
`.exe`, use the included GitHub Actions workflow (recommended), not Linux
PyInstaller.

On Linux, for a Linux executable:

```bash
pip install pyinstaller
pyinstaller --noconfirm --clean --onedir --windowed \
  --name CSV_API_Client --paths . main.py
```

## 6. Build for Windows with GitHub Actions

1. Push this project to a GitHub repository.
2. Open **Actions** and run **Build Windows EXE**, or push a version tag such
   as `v1.0.0`.
3. Download `CSV_API_Client-Windows` from the workflow run's Artifacts.

The workflow creates an `onedir` distribution. This is generally more reliable
for Qt applications than `--onefile`; distribute the entire downloaded folder.
If you specifically need a single file, change the PyInstaller command to
`--onefile` and test it thoroughly on a clean Windows machine.

## 7. Security and operational notes

- Basic Authentication is sent over HTTPS. Do not use Basic Auth over plain HTTP
  outside a trusted test environment.
- Credentials are entered at runtime and are not saved by this starter app.
- A packaged executable is not a secure place to embed shared secrets.
- POST requests are not automatically retried. A network timeout can occur after
  the server has accepted a request; blindly retrying could create duplicates.
  Add retries only if the API supports idempotency keys or another deduplication
  mechanism.
- Logs are written to the user's application data directory. They do not include
  the password, Authorization header, or CSRF token.
- For large CSV files, the app reads in chunks. It does a lightweight CSV row
  count first so it can show percentage progress.
- The sample schema is illustrative. Confirm exact column names, data types,
  JSON envelope, endpoint method, and expected success response with the API
  owner before production use.


## API payload assumption

The project currently wraps each batch as `{"data": [ ...records... ]}`.
This is only a placeholder contract because the CSV sample does not specify the
API's required JSON envelope or field naming. Confirm the exact request body
with the API documentation and adjust `build_payload()` if necessary.
