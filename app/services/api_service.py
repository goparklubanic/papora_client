from urllib.parse import urlsplit

import requests

from app.core.config import (
    CONNECT_TIMEOUT_SECONDS,
    CSRF_HEADER_NAME,
    CSRF_PATH,
    CSRF_PAYLOAD_FIELD,
    CSRF_RESPONSE_FIELD,
    READ_TIMEOUT_SECONDS,
)


def build_csrf_endpoint(endpoint: str) -> str:
    """Return <origin>/pcpy/getcsrft for the given upload endpoint."""
    parts = urlsplit((endpoint or "").strip())
    if parts.scheme not in ("http", "https") or not parts.netloc:
        raise ValueError("Invalid API endpoint URL.")
    return f"{parts.scheme}://{parts.netloc}{CSRF_PATH}"


class ApiService:
    def __init__(self, endpoint: str, username: str, password: str):
        self.endpoint = endpoint.strip()
        if not self.endpoint.lower().startswith("https://"):
            raise ValueError("API endpoint must use HTTPS.")

        self.csrf_endpoint = build_csrf_endpoint(self.endpoint)
        self._csrf_token = None

        self.session = requests.Session()
        self.session.auth = (username, password)
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "CSV-API-Client/1.0",
        })

    def fetch_csrf_token(self) -> str:
        """Fetch a fresh CSRF token and remember it for subsequent posts."""
        if not self.csrf_endpoint.lower().startswith("https://"):
            raise ValueError("CSRF endpoint must use HTTPS.")

        try:
            response = self.session.get(
                self.csrf_endpoint,
                timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS),
            )
        except requests.RequestException as exc:
            raise RuntimeError(f"Could not fetch CSRF token: {exc}") from exc

        if not response.ok:
            body = response.text[:1000]
            raise RuntimeError(
                f"CSRF endpoint returned HTTP {response.status_code}: {body}"
            )

        try:
            data = response.json()
        except ValueError as exc:
            raise RuntimeError(
                "CSRF endpoint did not return valid JSON."
            ) from exc

        token = data.get(CSRF_RESPONSE_FIELD) if isinstance(data, dict) else None
        if not isinstance(token, str) or not token.strip():
            raise RuntimeError(
                f"CSRF response is missing '{CSRF_RESPONSE_FIELD}'."
            )

        self._csrf_token = token.strip()
        # Laravel accepts the token either as a request field or a header.
        self.session.headers[CSRF_HEADER_NAME] = self._csrf_token
        return self._csrf_token

    def _payload_with_csrf(self, payload: dict) -> dict:
        token = self._csrf_token or self.fetch_csrf_token()
        enriched = dict(payload)
        enriched[CSRF_PAYLOAD_FIELD] = token
        return enriched

    def _post(self, payload: dict):
        return self.session.post(
            self.endpoint,
            json=payload,
            timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS),
        )

    def send_batch(self, payload: dict):
        # Make sure the very first upload carries a token even if the caller
        # forgot to call fetch_csrf_token() explicitly.
        body = self._payload_with_csrf(payload)
        response = self._post(body)

        # Laravel returns 419 when the CSRF token has expired. Refresh once
        # and retry the same batch with the new token.
        if response.status_code == 419:
            self.fetch_csrf_token()
            body = self._payload_with_csrf(payload)
            response = self._post(body)

        # Raise for 4xx/5xx. Do not include request headers or credentials
        # in logs or exception messages.
        if not response.ok:
            body_text = response.text[:1000]
            raise RuntimeError(
                f"API returned HTTP {response.status_code}: {body_text}"
            )

        if not response.content:
            return {"http_status": response.status_code}

        try:
            return response.json()
        except ValueError:
            return {
                "http_status": response.status_code,
                "response_text": response.text[:1000],
            }

    def close(self):
        self.session.close()
