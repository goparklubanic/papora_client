from dataclasses import dataclass

APP_NAME = "CSV API Client"

# TODO: Replace these with the exact, case-sensitive headers in your CSV.
REQUIRED_CSV_COLUMNS = (
    "ID_indikator",
    "Kategori",
    "Deskripsi kategori",
    "Indikator",
    "Tahun",
    "Triwulan",
    "Target Kinerja",
    "Realisasi Kinerja",
    "Capaian Kinerja",
    "Permasalahan",
    "solusi",
    "Analisa",
    "Target Keuangan",
    "Realisasi Keuangan",
    "Capaian Keuangan",
)

DEFAULT_BATCH_SIZE = 10
MAX_BATCH_SIZE = 5000
CONNECT_TIMEOUT_SECONDS = 10
READ_TIMEOUT_SECONDS = 60

# CSRF protection for the Laravel endpoint.
# The token is fetched from <origin>/pcpy/getcsrft, where <origin> is taken
# from the upload endpoint (for example https://host/api/upload ->
# https://host/pcpy/getcsrft).
CSRF_PATH = "/pcpy/getcsrft"
CSRF_RESPONSE_FIELD = "csrf_token"
CSRF_PAYLOAD_FIELD = "_token"
CSRF_HEADER_NAME = "X-CSRF-TOKEN"


@dataclass(frozen=True)
class ApiSettings:
    endpoint: str
    username: str
    password: str
    batch_size: int
