import requests

from app.core.config import (
    CONNECT_TIMEOUT_SECONDS,
    READ_TIMEOUT_SECONDS,
)


class ApiService:
    def __init__(self, endpoint: str, username: str, password: str):
        self.endpoint = endpoint.strip()
        self.session = requests.Session()
        self.session.auth = (username, password)
        self.session.headers.update({
            "Accept": "application/json",
            "Content-Type": "application/json",
            "User-Agent": "CSV-API-Client/1.0",
        })

    def send_batch(self, payload: dict):
        if not self.endpoint.lower().startswith("https://"):
            raise ValueError("API endpoint must use HTTPS.")

        response = self.session.post(
            self.endpoint,
            json=payload,
            timeout=(CONNECT_TIMEOUT_SECONDS, READ_TIMEOUT_SECONDS),
        )

        # Raise for 4xx/5xx. Do not include request headers or credentials
        # in logs or exception messages.
        if not response.ok:
            body = response.text[:1000]
            raise RuntimeError(
                f"API returned HTTP {response.status_code}: {body}"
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
