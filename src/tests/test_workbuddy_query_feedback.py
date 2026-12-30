"""Empty-resource and query regressions; fixture credentials/network only."""
from __future__ import annotations

import copy
import json
import time

import httpx
import pytest

from src import config, oauth_manager as om, state_db
from src.oauth.workbuddy import billing, common, runtime
from src.tests.test_workbuddy_actions import action_env
from src.tests.test_workbuddy_lifecycle import account, observation
from src.tests.test_workbuddy_provider import _package, _page, credential


@pytest.mark.parametrize("realm", ["cn", "global"])
@pytest.mark.parametrize("rows", [None, []])
def test_explicit_empty_packages_are_success_not_a_zero_balance(monkeypatch, realm, rows):
    data = _page(rows, 0)
    data["Response"]["Data"]["TotalDosage"] = 0
    monkeypatch.setattr(common, "request", lambda *a, **k: data)
    entry = credential(realm=realm, domain="www.codebuddy.cn" if realm == "cn" else "www.codebuddy.ai",
                       workbuddy_client_profile="cli" if realm == "cn" else "ide")
    result = billing.fetch_personal_sync(entry)
    assert result["status"] == "empty" and result["complete"] is True
    assert result["packages"] == [] and result["errors"] == {}
    assert not result["credits"]["reliable"]
    assert all(result["credits"][key] is None for key in ("remaining", "capacity", "used", "used_percent"))


@pytest.mark.parametrize("data", [
    {"TotalCount": 0}, {"Accounts": None}, {"TotalCount": 1, "Accounts": None},
    {"TotalCount": False, "Accounts": None}, {"TotalCount": "invalid", "Accounts": None},
    {"TotalCount": 0, "Accounts": {}}, {"TotalCount": 0, "Accounts": [None]},
])
def test_null_without_explicit_zero_or_malformed_accounts_remains_an_error(monkeypatch, data):
    monkeypatch.setattr(common, "request", lambda *a, **k: {"Response": {"Data": data}})
    result = billing.fetch_personal_sync(credential())
    assert result["status"] == "unknown" and result["complete"] is False
    assert result["errors"]["credits"]["kind"] == "invalid_packages"
    assert result["credits"]["remaining"] is None


def test_international_live_empty_envelope_through_wire_and_payment_query(monkeypatch):
    monkeypatch.delenv("DISABLE_OAUTH_NETWORK_CALLS", raising=False)
    monkeypatch.setenv("PARROT_NO_REFRESH", "1")
    monkeypatch.setattr(config, "get", lambda: {"oauth": {"mockMode": False}})
    paths = []
    def wire(request):
        assert request.url.host == "www.codebuddy.ai"
        assert request.method == "POST" and "X-Refresh-Token" not in request.headers
        paths.append(request.url.path)
        if request.url.path == "/v2/billing/meter/get-user-resource":
            return httpx.Response(200, json={"code": 0, "data": {"Response": {"Data": {
                "TotalCount": 0, "TotalDosage": 0, "Accounts": None}}}})
        assert request.url.path == "/v2/billing/meter/get-payment-type"
        return httpx.Response(200, json={"code": 0, "data": {"paymentType": "free"}})
    monkeypatch.setattr(common.network, "sync_client", lambda **k: httpx.Client(transport=httpx.MockTransport(wire)))
    entry = credential(realm="global", domain="www.codebuddy.ai", workbuddy_client_profile="ide")
    before = copy.deepcopy(entry)
    block = billing.fetch_usage_sync(entry["access_token"], account=entry)["workbuddy"]
    assert block["status"] == "empty" and block["complete"] is True and block["errors"] == {}
    assert block["payment_type"] == "free" and block["checkin"] == {"supported": False}
    assert block["credits"]["remaining"] is None and not block.get("last_success_at")
    assert len(paths) == 2 and entry == before


@pytest.mark.parametrize("realm", ["cn", "global"])
def test_empty_drops_old_credit_fallback_but_unknown_retains_it(monkeypatch, realm):
    old = {"realm": realm, "scope": "personal", "last_success_at": 100,
           "credits": {"reliable": True, "remaining": 320}, "packages": [{"name": "old package"}]}
    row = {"raw_data": json.dumps({"workbuddy": old})}
    monkeypatch.setattr(common, "request", lambda *a, **k: _page(None, 0))
    block = billing.fetch_personal_sync(credential())
    block.update(realm=realm, scope="personal", fetched_at=200)
    value = runtime.preserve_snapshot("fixture", {"workbuddy": block}, row)["workbuddy"]
    assert value["status"] == "empty" and value["packages"] == []
    assert value["credits"]["remaining"] is None
    assert not value.get("last_success_credits") and not value.get("last_success_packages")
    assert not value.get("last_success_at")
    block.update(status="unknown", complete=False, errors={"credits": {"kind": "network"}})
    failed = runtime.preserve_snapshot("fixture", {"workbuddy": block}, row)["workbuddy"]
    assert failed["last_success_credits"]["remaining"] == 320
    assert failed["last_success_packages"] == old["packages"] and failed["last_success_at"] == 100


@pytest.mark.parametrize("realm", ["cn", "global"])
def test_empty_packages_neither_disable_account_nor_resume_existing_quota(account, monkeypatch, realm):
    if realm == "global":
        config.update(lambda c: c["oauthAccounts"][0].update(realm=realm, domain="www.workbuddy.ai",
                                                           workbuddy_client_profile="workbuddy-cli"))
        account = om.get_account_key(om.list_accounts()[0])
    monkeypatch.setattr(common, "request", lambda *a, **k: _page(None, 0))
    block = billing.fetch_personal_sync(om.get_account(account))
    usage = observation(account, realm=realm, **block)
    assert om.evaluate_and_toggle_by_usage(account, usage, fresh=True)["action"] == "noop_unknown"
    assert om.get_account(account)["enabled"]
    om.set_disabled_by_quota(account, None)
    assert om.evaluate_and_toggle_by_usage(account, usage, fresh=True)["action"] == "noop_unknown"
    assert om.get_account(account)["disabled_reason"] == "quota"




@pytest.mark.parametrize("error,expected", [
    (common.WorkBuddyError("usage", status=401, code=12153), "请重新登录"),
    (TimeoutError("private-token"), "查询超时"),
    (ValueError("private-token"), "数据格式异常"),
    (OSError("private-token"), "本地数据读取或保存失败"),
    (RuntimeError("private-token"), "请稍后重试"),
])
def test_query_exception_feedback_never_echoes_raw_exception(error, expected):
    text = wb.query_result_text({"realm": "global"}, error=error)
    assert expected in text and "private-token" not in text and "未执行签到" not in text




