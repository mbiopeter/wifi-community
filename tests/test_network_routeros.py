import pytest
from flask import Flask

from services.credentials import decrypt_router_secret, encrypt_router_secret
from services.network import RouterOSNetwork


@pytest.fixture
def app():
    app = Flask(__name__)
    app.config.update(ROUTER_CREDENTIAL_KEY="test-key-" + "x" * 40, APP_ENV="development", ROUTER_CA_BUNDLE="")
    return app


def test_router_secret_is_encrypted_and_round_trips(app):
    with app.app_context():
        encrypted = encrypt_router_secret("router-password")
        assert encrypted.startswith("enc:v1:")
        assert "router-password" not in encrypted
        assert decrypt_router_secret(encrypted) == "router-password"


def test_router_secret_fails_closed_with_wrong_key(app):
    with app.app_context():
        encrypted = encrypt_router_secret("router-password")
        app.config["ROUTER_CREDENTIAL_KEY"] = "different-key-" + "y" * 40
        with pytest.raises(RuntimeError, match="Could not decrypt"):
            decrypt_router_secret(encrypted)


class FakeResponse:
    def __init__(self, payload=None, status_code=200):
        self.payload = payload
        self.status_code = status_code
        self.content = b"" if payload is None else b"{}"

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")

    def json(self):
        return self.payload


class FakeSession:
    def __init__(self, payloads):
        self.payloads = payloads
        self.calls = []
        self.auth = None
        self.verify = None

    def request(self, method, url, **kwargs):
        path = url.split("/rest/", 1)[1]
        self.calls.append((method, path, kwargs))
        payload = self.payloads.get((method, path), self.payloads.get(path, []))
        return payload if isinstance(payload, FakeResponse) else FakeResponse(payload)


def test_routeros_authorize_uses_tls_and_managed_speed_queue(app, monkeypatch):
    payloads = {"ip/arp": [{"address": "192.168.88.20"}], "ip/dhcp-server/lease": [], "ip/hotspot/ip-binding": [], "queue/simple": []}
    session = FakeSession(payloads)
    monkeypatch.setattr("services.network.requests.Session", lambda: session)
    settings = {"router_host": "router.local", "router_username": "api", "router_password": "secret", "router_api_ssl": "1", "router_port": 443}
    with app.app_context():
        network = RouterOSNetwork(settings)
        result = network.authorize("02:00:00:00:00:01", speed_mbps=8)
    assert result["client_ip"] == "192.168.88.20"
    assert session.verify is True
    assert any(method == "PUT" and path == "queue/simple" for method, path, _ in session.calls)
    assert any(method == "PUT" and path == "ip/hotspot/ip-binding" for method, path, _ in session.calls)


def test_routeros_refuses_unmanaged_binding(app, monkeypatch):
    session = FakeSession({"ip/arp": [{"address": "192.168.88.20"}], "ip/dhcp-server/lease": [], "ip/hotspot/ip-binding": [{".id": "*1", "comment": "manual"}]})
    monkeypatch.setattr("services.network.requests.Session", lambda: session)
    settings = {"router_host": "router.local", "router_username": "api", "router_password": "secret", "router_api_ssl": "1"}
    with app.app_context():
        network = RouterOSNetwork(settings)
        with pytest.raises(RuntimeError, match="unmanaged IP binding"):
            network.authorize("02:00:00:00:00:01")


def test_routeros_http_is_rejected_in_production(app, monkeypatch):
    monkeypatch.setenv("APP_ENV", "production")
    settings = {"router_host": "router.local", "router_username": "api", "router_password": "secret", "router_api_ssl": "0"}
    with app.app_context(), pytest.raises(RuntimeError, match="must use HTTPS"):
        RouterOSNetwork(settings)
