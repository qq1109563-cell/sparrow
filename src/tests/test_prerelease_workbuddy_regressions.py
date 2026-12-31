"""WorkBuddy policy and production management API regressions."""
from __future__ import annotations


from src.tests.test_workbuddy_management_api import api
from src.tests.test_workbuddy_lifecycle import account



def test_policy_describes_real_login_regions_and_accepted_profiles(api, monkeypatch):
    call, _, ledger, ctl, *_ = api
    response = call("GET", "/oauth/workbuddy/settings")
    assert response.status_code == 200, response.text
    policy = response.json()["data"]
    assert policy["browserLoginRealms"] == ["cn", "global"]
    assert policy["importRealms"] == []
    assert policy["clientProfile"] == "cli"
    assert policy["clientProfilesByRealm"] == {"cn": "cli", "global": "workbuddy-cli"}
    assert policy["supportedClientProfilesByRealm"] == {"cn": ["cli"], "global": ["workbuddy-cli"]}
    calls = []
    def start(*, realm="cn", client_profile="cli"):
        calls.append((realm, client_profile))
        return {"realm": realm, "workbuddy_client_profile": client_profile, "status": "pending", "auth_url": "https://login.invalid", "state": "fixture"}
    monkeypatch.setattr(ctl.backend, "workbuddy_start_login", start)
    for realm in policy["browserLoginRealms"]:
        response = call("POST", "/oauth/login-flows", {"provider": "workbuddy", "realm": realm,
                        "clientProfile": policy["clientProfilesByRealm"][realm]})
        assert response.status_code == 201, response.text
        data = response.json()["data"]
        assert call("POST", "/oauth/login-flows/" + data["flowId"] + "/cancel",
                    {"flowSecret": data["flowSecret"]}).status_code == 204
    # Legacy IDE accounts retain relogin support, but cannot be newly added.
    rejected = call("POST", "/oauth/login-flows", {"provider": "workbuddy", "realm": "global",
                    "clientProfile": "ide"})
    assert rejected.status_code == 422, rejected.text
    assert calls == [("cn", "cli"), ("global", "workbuddy-cli")]
    assert ledger["calls"] == 0
    assert policy["autoCheckinDefault"] is True and not policy["autoTrial"]
