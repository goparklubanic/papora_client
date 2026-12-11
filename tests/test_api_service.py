import pytest

from app.core.config import CSRF_HEADER_NAME, CSRF_PAYLOAD_FIELD
from app.services.api_service import ApiService, build_csrf_endpoint


class FakeResponse:
    def __init__(self, status_code=200, json_data=None, text="", content=b"ok"):
        self.status_code = status_code
        self._json_data = json_data
        self.text = text
        self.content = content
        self.ok = 200 <= status_code < 400

    def json(self):
        if self._json_data is None:
            raise ValueError("No JSON body")
        return self._json_data


class FakeSession:
    def __init__(self, get_responses=None, post_responses=None):
        self.headers = {}
        self.auth = None
        self.get_responses = list(get_responses or [])
        self.post_responses = list(post_responses or [])
        self.post_bodies = []
        self.get_urls = []

    def get(self, url, timeout=None):
        self.get_urls.append(url)
        return self.get_responses.pop(0)

    def post(self, url, json=None, timeout=None):
        self.post_bodies.append(json)
        return self.post_responses.pop(0)

    def close(self):
        pass


def make_service():
    return ApiService("https://api.example.com/api/pcpy/upload", "user", "pass")


def test_build_csrf_endpoint_uses_origin():
    assert (
        build_csrf_endpoint("https://api.example.com/api/pcpy/upload")
        == "https://api.example.com/pcpy/getcsrft"
    )
    assert (
        build_csrf_endpoint("https://api.example.com:8443/upload?x=1")
        == "https://api.example.com:8443/pcpy/getcsrft"
    )


def test_fetch_csrf_token_reads_response_and_sets_header():
    service = make_service()
    session = FakeSession(get_responses=[FakeResponse(json_data={"csrf_token": "abc123"})])
    service.session = session

    token = service.fetch_csrf_token()

    assert token == "abc123"
    assert session.get_urls == ["https://api.example.com/pcpy/getcsrft"]
    assert session.headers[CSRF_HEADER_NAME] == "abc123"


def test_fetch_csrf_token_rejects_missing_field():
    service = make_service()
    service.session = FakeSession(get_responses=[FakeResponse(json_data={"other": "x"})])

    with pytest.raises(RuntimeError):
        service.fetch_csrf_token()


def test_send_batch_injects_token_into_payload():
    service = make_service()
    session = FakeSession(
        get_responses=[FakeResponse(json_data={"csrf_token": "tok-1"})],
        post_responses=[FakeResponse(json_data={"ok": True})],
    )
    service.session = session

    payload = {"data": [{"ID_indikator": "01"}]}
    result = service.send_batch(payload)

    assert result == {"ok": True}
    assert session.post_bodies[0][CSRF_PAYLOAD_FIELD] == "tok-1"
    assert session.post_bodies[0]["data"] == [{"ID_indikator": "01"}]
    # The caller's payload must not be mutated.
    assert CSRF_PAYLOAD_FIELD not in payload


def test_send_batch_refreshes_token_on_419():
    service = make_service()
    session = FakeSession(
        get_responses=[
            FakeResponse(json_data={"csrf_token": "old"}),
            FakeResponse(json_data={"csrf_token": "new"}),
        ],
        post_responses=[
            FakeResponse(status_code=419, content=b"csrf mismatch"),
            FakeResponse(json_data={"ok": True}),
        ],
    )
    service.session = session

    result = service.send_batch({"data": []})

    assert result == {"ok": True}
    assert session.post_bodies[0][CSRF_PAYLOAD_FIELD] == "old"
    assert session.post_bodies[1][CSRF_PAYLOAD_FIELD] == "new"
