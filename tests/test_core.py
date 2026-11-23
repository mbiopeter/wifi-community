import sqlite3
from datetime import datetime, timezone

import pytest
from flask import Flask

from routes.customer import normalize_phone
from services.network import MockNetwork
from services.subscription import expiry, new_code


@pytest.mark.parametrize("raw,expected", [
    ("0712345678", "+254712345678"),
    ("0112345678", "+254112345678"),
    ("254712345678", "+254712345678"),
    ("+254112345678", "+254112345678"),
    ("07 1234 5678", "+254712345678"),
])
def test_normalizes_kenyan_numbers(raw, expected):
    assert normalize_phone(raw) == expected


@pytest.mark.parametrize("raw", ["123", "254812345678", "071234567", "+1 555 222 3333"])
def test_rejects_invalid_phone(raw):
    with pytest.raises(ValueError):
        normalize_phone(raw)


def test_code_is_eight_digits_and_unique():
    app = Flask(__name__)
    with app.app_context():
        db = sqlite3.connect(":memory:")
        db.execute("CREATE TABLE reconnection_codes(code TEXT, status TEXT)")
        values = [new_code(db) for _ in range(100)]
        assert all(len(value) == 8 and value.isdigit() for value in values)
        assert len(set(values)) == len(values)


def test_expiry_supports_months_and_weeks():
    start = datetime(2026, 1, 1, tzinfo=timezone.utc)
    assert (expiry(start, 2, "weeks") - start).days == 14
    assert (expiry(start, 1, "months") - start).days == 30


def test_mock_network_authorize_block_revoke():
    network = MockNetwork()
    mac = "02:00:00:00:00:01"
    network.authorize(mac)
    assert mac in {row["mac"] for row in network.sessions()}
    network.block(mac)
    assert mac not in {row["mac"] for row in network.sessions()}
    with pytest.raises(RuntimeError):
        network.authorize(mac)
    network.unblock(mac)
    network.authorize(mac)
    network.revoke(mac)
    assert network.sessions() == []
