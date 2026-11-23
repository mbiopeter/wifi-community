"""Network adapter interface. Mock mode is development-only; RouterOS is a seam for deployment."""
import os
import threading


class MockNetwork:
    def __init__(self):
        self.authorized = set()
        self.blocked = set()
        self.lock = threading.Lock()

    def authorize(self, mac, expires_at=None):
        if os.getenv("MOCK_NETWORK_ERROR") == "1":
            raise RuntimeError("Simulated router communication error")
        with self.lock:
            if mac in self.blocked:
                raise RuntimeError("Device is blocked")
            self.authorized.add(mac)
        return {"ok": True, "mode": "mock"}

    def revoke(self, mac):
        with self.lock:
            self.authorized.discard(mac)
        return {"ok": True, "mode": "mock"}

    def block(self, mac):
        with self.lock:
            self.blocked.add(mac)
            self.authorized.discard(mac)

    def unblock(self, mac):
        with self.lock:
            self.blocked.discard(mac)

    def disconnect(self, mac):
        return self.revoke(mac)

    def sessions(self):
        return [{"mac": mac, "status": "authorized"} for mac in sorted(self.authorized)]


class RouterOSNetwork:
    """Fail-closed placeholder: requires router-specific tested configuration before enabling."""
    def __init__(self):
        raise RuntimeError("RouterOS adapter is not configured/tested. Keep NETWORK_MODE=mock only for development.")


def get_network():
    mode = os.getenv("NETWORK_MODE", "mock").lower()
    if mode == "mock":
        return _mock
    if mode == "mikrotik":
        return RouterOSNetwork()
    raise RuntimeError(f"Unsupported NETWORK_MODE: {mode}")


_mock = MockNetwork()
