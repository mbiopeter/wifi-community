"""Mock and RouterOS network adapters."""
import ipaddress
import os
import re
import threading
from urllib.parse import quote

import requests
from database import connect
from flask import current_app


class MockNetwork:
    def __init__(self):
        self.authorized = set()
        self.blocked = set()
        self.policies = {}
        self.lock = threading.Lock()

    def authorize(self, mac, expires_at=None, *, speed_mbps=None, dns_servers=None, family_safety=False, client_ip=None):
        if os.getenv("MOCK_NETWORK_ERROR") == "1":
            raise RuntimeError("Simulated router communication error")
        with self.lock:
            if mac in self.blocked:
                raise RuntimeError("Device is blocked")
            self.authorized.add(mac)
            self.policies[mac] = {"speed_mbps": speed_mbps, "dns_servers": list(dns_servers or []), "family_safety": bool(family_safety)}
        return {"ok": True, "mode": "mock"}

    def maximum_speed_mbps(self):
        return 100

    def health_check(self):
        return {"ok": True, "mode": "mock"}

    def revoke(self, mac):
        with self.lock:
            self.authorized.discard(mac)
            self.policies.pop(mac, None)
        return {"ok": True, "mode": "mock"}

    def block(self, mac):
        with self.lock:
            self.blocked.add(mac)
            self.authorized.discard(mac)
            self.policies.pop(mac, None)

    def unblock(self, mac):
        with self.lock:
            self.blocked.discard(mac)

    def disconnect(self, mac):
        return self.revoke(mac)

    def sessions(self):
        return [{"mac": mac, "status": "authorized"} for mac in sorted(self.authorized)]


class RouterOSNetwork:
    """RouterOS v7 REST adapter for hotspot bindings, simple queues, and DNS."""
    def __init__(self, settings):
        self.host = settings.get("router_host", "").strip()
        self.username = settings.get("router_username", "").strip()
        password = settings.get("router_password", "")
        self.port = int(settings.get("router_port") or (443 if settings.get("router_api_ssl") == "1" else 80))
        self.secure = settings.get("router_api_ssl", "1") == "1"
        if not (self.host and self.username and password):
            raise RuntimeError("Save the RouterOS address, username, and password in Settings first.")
        if str(os.getenv("APP_ENV", "development")).lower() == "production" and not self.secure:
            raise RuntimeError("RouterOS REST must use HTTPS in production.")
        scheme = "https" if self.secure else "http"
        self.base_url = f"{scheme}://{self.host}:{self.port}/rest"
        self.session = requests.Session()
        self.session.auth = (self.username, password)
        try:
            ca_bundle = current_app.config.get("ROUTER_CA_BUNDLE", "")
        except RuntimeError:
            ca_bundle = os.getenv("ROUTER_CA_BUNDLE", "")
        self.session.verify = ca_bundle or self.secure

    def _request(self, method, path, *, params=None, body=None):
        response = self.session.request(method, f"{self.base_url}/{path.lstrip('/')}", params=params, json=body, timeout=6)
        if response.status_code == 404:
            if method == "DELETE":
                return None
            raise RuntimeError(f"RouterOS REST resource was not found: {path}")
        response.raise_for_status()
        if not response.content:
            return None
        return response.json()

    def health_check(self):
        resource = self._request("GET", "system/resource")
        if not isinstance(resource, dict) or str(resource.get("version", "")).strip() == "":
            raise RuntimeError("RouterOS returned an incomplete system resource record")
        return {"ok": True, "version": resource["version"], "board": resource.get("board-name", "")}

    def _client_ip(self, mac, fallback=None):
        rows = self._request("GET", "ip/arp", params={"mac-address": mac}) or []
        rows += self._request("GET", "ip/dhcp-server/lease", params={"mac-address": mac}) or []
        for row in rows:
            candidate = row.get("address") or row.get("active-address")
            try:
                return str(ipaddress.ip_address(candidate))
            except (ValueError, TypeError):
                continue
        try:
            address = ipaddress.ip_address(fallback)
            if not address.is_global:
                return str(address)
        except (ValueError, TypeError):
            pass
        raise RuntimeError("RouterOS could not find an IP address for this device. Check its DHCP lease and ARP table.")

    @staticmethod
    def _entry_id(row):
        return row.get(".id") or row.get("id")

    def _upsert_binding(self, mac, client_ip, kind="bypassed"):
        comment = f"wifi-app:{kind}:{mac}"
        rows = self._request("GET", "ip/hotspot/ip-binding", params={"mac-address": mac}) or []
        managed = [row for row in rows if str(row.get("comment", "")).startswith("wifi-app:")]
        if rows and not managed:
            raise RuntimeError("RouterOS has an unmanaged IP binding for this device; resolve it before changing access")
        body = {"mac-address": mac, "type": kind, "comment": comment}
        if client_ip:
            body["address"] = client_ip
        if managed and self._entry_id(managed[0]):
            self._request("PATCH", f"ip/hotspot/ip-binding/{quote(self._entry_id(managed[0]), safe='')}", body=body)
        else:
            self._request("PUT", "ip/hotspot/ip-binding", body=body)

    def _apply_speed(self, mac, client_ip, speed_mbps):
        name = f"wifi-app-{mac.replace(':', '').lower()}"
        rows = self._request("GET", "queue/simple", params={"name": name}) or []
        if not speed_mbps:
            for row in rows:
                entry_id = self._entry_id(row)
                if entry_id:
                    self._request("DELETE", f"queue/simple/{quote(entry_id, safe='')}")
            return
        maximum = self.maximum_speed_mbps()
        speed = min(max(1, int(speed_mbps)), maximum)
        body = {"name": name, "target": f"{client_ip}/32", "max-limit": f"{speed}M/{speed}M", "comment": f"wifi-app:queue:{mac}"}
        if rows and self._entry_id(rows[0]):
            self._request("PATCH", f"queue/simple/{quote(self._entry_id(rows[0]), safe='')}", body=body)
        else:
            self._request("PUT", "queue/simple", body=body)

    def _apply_dns(self, dns_servers):
        if dns_servers:
            self._request("POST", "ip/dns/set", body={"servers": ",".join(dns_servers), "allow-remote-requests": "yes"})

    def authorize(self, mac, expires_at=None, *, speed_mbps=None, dns_servers=None, family_safety=False, client_ip=None):
        if not re.fullmatch(r"(?:[0-9A-F]{2}:){5}[0-9A-F]{2}", str(mac).upper()):
            raise ValueError("Invalid device MAC address")
        mac = str(mac).upper()
        address = self._client_ip(mac, client_ip)
        self._apply_dns(dns_servers)
        self._apply_speed(mac, address, speed_mbps)
        try:
            self._upsert_binding(mac, address)
        except Exception:
            self._apply_speed(mac, address, None)
            raise
        return {"ok": True, "mode": "mikrotik", "client_ip": address, "speed_mbps": speed_mbps, "family_safety": bool(family_safety)}

    def _delete_managed(self, path, params):
        for row in self._request("GET", path, params=params) or []:
            comment = str(row.get("comment", ""))
            entry_id = self._entry_id(row)
            named_app_queue = path == "queue/simple" and row.get("name") == params.get("name") and str(params.get("name", "")).startswith("wifi-app-")
            if entry_id and (comment.startswith("wifi-app:") or named_app_queue):
                self._request("DELETE", f"{path}/{quote(entry_id, safe='')}")

    def revoke(self, mac):
        mac = str(mac).upper()
        self.disconnect(mac)
        self._delete_managed("ip/hotspot/ip-binding", {"mac-address": mac})
        self._delete_managed("queue/simple", {"name": f"wifi-app-{mac.replace(':', '').lower()}"})
        return {"ok": True, "mode": "mikrotik"}

    def block(self, mac):
        mac = str(mac).upper()
        rows = self._request("GET", "ip/arp", params={"mac-address": mac}) or []
        address = rows[0].get("address", "") if rows else ""
        self._upsert_binding(mac, address, "blocked")
        self.disconnect(mac)

    def unblock(self, mac):
        self._delete_managed("ip/hotspot/ip-binding", {"mac-address": str(mac).upper()})

    def disconnect(self, mac):
        mac = str(mac).upper()
        rows = self._request("GET", "ip/hotspot/active", params={"mac-address": mac}) or []
        for row in rows:
            entry_id = self._entry_id(row)
            if entry_id:
                self._request("POST", "ip/hotspot/active/remove", body={"numbers": entry_id})
        return {"ok": True, "mode": "mikrotik"}

    def sessions(self):
        rows = self._request("GET", "ip/hotspot/active") or []
        return [
            {
                "router_session_id": self._entry_id(row) or "",
                "mac": str(row.get("mac-address", "")).upper(),
                "ip": row.get("address", ""),
                "user": row.get("user", ""),
                "uptime": row.get("uptime", ""),
                "upload_bytes": int(row.get("bytes-in", 0) or 0),
                "download_bytes": int(row.get("bytes-out", 0) or 0),
                "status": "active",
            }
            for row in rows
        ]

    def maximum_speed_mbps(self):
        rows = self._request("GET", "interface/ethernet") or []
        candidates = []
        pattern = re.compile(r"(\d+(?:\.\d+)?)\s*(k|m|g)?(?:bit/s|bps)", re.IGNORECASE)
        for row in rows:
            monitor = self._request("POST", "interface/ethernet/monitor", body={"numbers": row.get("name", ""), "once": ""}) if row.get("name") else []
            monitored_rate = (monitor[0].get("rate") if isinstance(monitor, list) and monitor else "")
            for value in (monitored_rate, row.get("rate"), row.get("speed"), row.get("advertise")):
                for amount, unit in pattern.findall(str(value or "")):
                    factor = {"k": 0.001, "m": 1, "g": 1000}.get(unit.lower(), 1)
                    candidates.append(int(float(amount) * factor))
                for amount, unit in re.findall(r"(\d+(?:\.\d+)?)\s*([MG])(?:-baseT|-full|-half)", str(value or ""), re.IGNORECASE):
                    candidates.append(int(float(amount) * (1000 if unit.upper() == "G" else 1)))
        return max(1, max(candidates)) if candidates else 100


def get_network():
    try:
        db = connect()
    except RuntimeError:
        settings = {}
    else:
        from services.credentials import decrypt_router_secret, migrate_legacy_router_secret
        migrate_legacy_router_secret(db)
        settings = {row["key"]: row["value"] for row in db.execute("SELECT key,value FROM settings WHERE key LIKE 'router_%'").fetchall()}
    mode = os.getenv("NETWORK_MODE", "mock").lower()
    if settings.get("router_host") and settings.get("router_mode") == "mikrotik":
        settings["router_password"] = decrypt_router_secret(settings.get("router_password", ""))
        try:
            current_app.config["NETWORK_MODE"] = "mikrotik"
        except RuntimeError:
            pass
        return RouterOSNetwork(settings)
    if mode == "mock":
        if os.getenv("APP_ENV", "development").lower() == "production":
            raise RuntimeError("Configure a MikroTik router in admin Settings before authorizing customer devices in production.")
        return _mock
    if mode == "mikrotik":
        raise RuntimeError("Configure the MikroTik router in admin Settings.")
    raise RuntimeError(f"Unsupported NETWORK_MODE: {mode}")


_mock = MockNetwork()
