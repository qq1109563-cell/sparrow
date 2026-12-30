"""Account-native WorkBuddy type/rates through the real catalog and account data."""
from __future__ import annotations

import copy

import pytest

from src import config, oauth_manager as om, oauth_model_discovery, state_db
from src.oauth.workbuddy import auth, catalog, common, runtime
from src.tests.test_workbuddy_lifecycle import account


@pytest.mark.parametrize("value,expected", [
    ("x0.00", "0.00"), ("x0.00 credits", "0.00"), ("x0.11 credits", "0.11"),
    ("x1.39", "1.39"), (" ×0.25 ", "0.25"), (0, "0"), (1.5, "1.5"),
    ("x0.000000000000000001", "0.000000000000000001"),
    (None, None), ("", None), (True, None), (False, None), ("free", None),
    ("x-1", None), ("xNaN", None), ("xInfinity", None), (float("nan"), None),
    ({"credits": "x0"}, None), ("x0<script>", None), ("x0.1x", None),
])
def test_credit_multiplier_is_explicit_finite_nonnegative(value, expected):
    assert catalog.credit_multiplier(value) == expected


@pytest.mark.parametrize("realm,profile", [("cn", "cli"), ("global", "workbuddy-cli"), ("global", "ide")])
def test_discovery_preserves_account_rates_without_changing_routing(monkeypatch, realm, profile):
    payload = {"models": [{"id": "free", "credits": "x0.00 credits", "modelId": "free-wire"},
                          {"id": "paid", "credits": "x0.11"}, {"id": "unknown", "credits": ""}],
               "agents": [{"name": "craft" if profile == "ide" else "cli", "models": ["free", "paid", "unknown"]}]}
    monkeypatch.setattr(common, "request", lambda *a, **k: copy.deepcopy(payload))
    account = {"realm": realm, "workbuddy_client_profile": profile}
    result = oauth_model_discovery.discover_workbuddy(account)
    assert result.models == ["free", "paid", "unknown"]
    records = result.catalog["models"]
    assert records[0]["workbuddyCreditMultiplier"] == "0.00"
    assert records[1]["workbuddyCreditMultiplier"] == "0.11"
    assert "workbuddyCreditMultiplier" not in records[2]
    assert records[0]["wireModel"] == ("free-wire" if profile == "ide" else "free")
    assert all("cost" not in record for record in records)








