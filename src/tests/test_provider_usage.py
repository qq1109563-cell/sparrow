"""API Provider usage adapter/cache/coordinator/UI contract tests."""
from __future__ import annotations

import os as _os, sys as _sys
_sys.path.insert(0, _os.path.dirname(_os.path.dirname(_os.path.dirname(_os.path.abspath(__file__)))))
from src.tests import _isolation
_isolation.isolate()

import asyncio
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from decimal import Decimal
from types import SimpleNamespace

import httpx
import pytest


def _import_modules():
    from src import config, provider_usage, state_db
    from src.channel import registry
    from src.providers.catalog import get_preset
    return {"config": config, "provider_usage": provider_usage, "state_db": state_db,
            "registry": registry, "catalog_get": get_preset}


def _ch(provider="deepseek", preset="standard", key="secret-key", name="one"):
    return SimpleNamespace(provider_id=provider, provider_preset_id=preset, api_key=key,
                           type="api", key=f"api:{name}", display_name=name, models=[])


@pytest.fixture(autouse=True)
def setup(m):
    m["state_db"].init()
    for row in m["state_db"].provider_usage_load_all():
        m["state_db"].provider_usage_delete(row["account_id"])
    with m["provider_usage"]._GUARD:
        m["provider_usage"]._INFLIGHT.clear()
        m["provider_usage"]._RUNTIME.clear()


def test_exact_catalog_mapping_is_7_providers_16_presets(m):
    pu = m["provider_usage"]
    assert len(pu.SPECS) == 16
    assert {p for p, _ in pu.SPECS} == {"zhipu", "kimi", "deepseek", "openrouter", "minimax", "siliconflow", "opencode-go"}
    for pair in pu.SPECS:
        assert m["catalog_get"](*pair) is not None
    assert pu.spec_for(_ch("zhipu", "api-cn")) is None
    assert pu.spec_for(_ch(None, None)) is None
    assert pu.spec_for(_ch("custom", "standard")) is None


def test_opencode_go_usage_parser_and_shared_identity(m):
    pu = m["provider_usage"]
    ch_resp = _ch("opencode-go", "responses", "go-key-1", "go-resp")
    ch_chat = _ch("opencode-go", "chat", "go-key-1", "go-chat")
    ch_anth = _ch("opencode-go", "anthropic", "go-key-1", "go-anth")
    assert pu.account_id(ch_resp) == pu.account_id(ch_chat) == pu.account_id(ch_anth)
    payload = {
        "usage": {
            "rolling": {"status": "ok", "percent": 30, "resetsAt": "2027-01-02T15:00:00.000Z"},
            "weekly": {"status": "rate-limited", "percent": 100, "resetsAt": "2027-01-04T00:00:00.000Z"},
            "monthly": {"status": "ok", "percent": 50.5, "resetsAt": "2027-02-01T00:00:00.000Z"},
        }
    }
    snap = pu.parse_payload(pu.spec_for(ch_chat), payload)
    assert snap["source"] == "opencode-go"
    assert [w["id"] for w in snap["windows"]] == ["rolling_5h", "weekly_7d", "monthly_30d"]
    assert [w["used_percent"] for w in snap["windows"]] == [30.0, 100.0, 50.5]
    assert snap["windows"][1]["status"] == "rate-limited"
    assert all("+08:00" in w["reset_at"] for w in snap["windows"])
    # Unwrapped shape also supported
    unwrapped = pu.parse_payload(pu.spec_for(ch_resp), payload["usage"])
    assert len(unwrapped["windows"]) == 3


@pytest.mark.parametrize("invalid", [None, "NaN", "Inf", float("-inf"), "", True])
def test_opencode_go_percent_windows(m, invalid):
    pu = m["provider_usage"]
    spec = pu.SPECS["opencode-go", "chat"]
    snap = pu.parse_payload(spec, {
        "rolling": {"percent": " 30 % "},
        "weekly": {"percent": invalid, "status": "ok"},
        "monthly": {"resetsAt": "2027-02-01T00:00:00.000Z"},
    })
    assert [(w["id"], w["used_percent"]) for w in snap["windows"]] == [("rolling_5h", 30)]
    snap = pu.parse_payload(spec, {"rolling": {"percent": -1}, "weekly": {"percent": "120%"}})
    assert [w["used_percent"] for w in snap["windows"]] == [0, 100]


@pytest.mark.asyncio
@pytest.mark.parametrize("status", [200, 404, 302, 401, 500])
async def test_opencode_go_usage_http_contract(m, monkeypatch, status):
    from src.providers import opencode_go
    pu = m["provider_usage"]
    urls = []
    monkeypatch.setenv("OPENCODE_USER_AGENT_VERSION", "2.3.4")

    def handle(request):
        urls.append(str(request.url))
        assert request.method == "GET"
        assert request.headers["Authorization"] == "Bearer go-test-key"
        assert request.headers["User-Agent"] == opencode_go.user_agent()
        return httpx.Response(status if len(urls) == 1 else 200,
                              headers={"Location": "https://example.invalid/"},
                              json={"rolling": {"percent": "30%"}})

    def client(**kwargs):
        assert kwargs["follow_redirects"] is False
        return httpx.AsyncClient(transport=httpx.MockTransport(handle), follow_redirects=kwargs["follow_redirects"])

    monkeypatch.setattr(pu.network, "async_client", client)
    spec = pu.SPECS["opencode-go", "chat"]
    if status in (200, 404):
        snap = await pu.fetch(spec, "go-test-key")
        assert snap["windows"][0]["used_percent"] == 30
    else:
        with pytest.raises(httpx.HTTPStatusError) as exc:
            await pu.fetch(spec, "go-test-key")
        assert exc.value.response.status_code == status
    expected = ["https://opencode.ai/inference/go/v1/usage"]
    if status == 404:
        expected.append("https://opencode.ai/zen/go/v1/usage")
    assert urls == expected


def test_account_identity_is_hmac_and_scoped(m):
    pu = m["provider_usage"]
    a = pu.account_id(_ch("deepseek", "standard", "same"))
    b = pu.account_id(_ch("deepseek", "standard", "same", "two"))
    c = pu.account_id(_ch("openrouter", "standard", "same"))
    assert a == b and a != c and "same" not in a
    assert len(a) == 68 and a.startswith("pu1:")
    secret = m["state_db"].schema_meta_get("provider_usage_hmac_secret_v1")
    assert secret and "same" not in secret


def test_balance_adapters_preserve_decimals_and_drop_pii(m):
    pu = m["provider_usage"]
    cases = [
        (_ch("kimi", "api-cn"), {"data": {"available_balance": "12.3400", "voucher_balance": "2", "cash_balance": "10.34", "currency": "CNY"}}, 3),
        (_ch("deepseek"), {"is_available": True, "balance_infos": [{"currency": "CNY", "total_balance": "9.90", "granted_balance": "1.20", "topped_up_balance": "8.70"}]}, 3),
        (_ch("openrouter"), {"data": {"usage_daily": 1.25, "usage_weekly": "2.5", "usage_monthly": 3, "usage": "10", "byok_usage": "0.5", "limit": "20", "limit_remaining": "10", "is_free_tier": False, "rate_limit": {"requests": 1}}}, 7),
        (_ch("minimax", "api-cn"), {"available_balance": "5.00", "owed_amount": "0.10"}, 2),
        (_ch("siliconflow", "api-cn"), {"data": {"totalBalance": "8.00", "chargeBalance": "3", "balance": "5", "status": "active", "id": "PII", "name": "Alice", "email": "a@b.c", "image": "x"}}, 3),
    ]
    for ch, payload, count in cases:
        snap = pu.parse_payload(pu.spec_for(ch), payload)
        assert len(snap["balances"]) == count
        encoded = json.dumps(snap)
        assert "rate_limit" not in encoded and "PII" not in encoded and "Alice" not in encoded and "a@b.c" not in encoded
    assert cases[0][1]["data"]["available_balance"] == "12.3400"
    assert pu.parse_payload(pu.spec_for(cases[0][0]), cases[0][1])["balances"][0]["value"] == "12.3400"


def test_plan_parsers_do_not_invent_units_or_unlimited_exhaustion(m):
    pu = m["provider_usage"]
    kimi = pu.parse_payload(pu.spec_for(_ch("kimi", "code")), {"usage": {"used": 7}, "limits": [{"name": "rolling", "used": 7, "limit": 10, "resetAt": "tomorrow"}]})
    assert kimi["windows"][0]["label"] == "rolling" and "token" not in json.dumps(kimi).lower()
    mini = pu.parse_payload(pu.spec_for(_ch("minimax", "token-cn")), {"model_remains": [
        {"model_name": "m1", "current_interval": {"status": "unlimited", "total": 0, "usage": 99},
         "weekly": {"total": 100, "usage": 25, "remaining": 75, "reset_time": "soon"}},
        {"model_name": "m2", "current_interval": {"total": 10, "usage": 2}},
    ]})
    assert len(mini["windows"]) == 3
    assert "used_percent" not in mini["windows"][0]
    assert mini["windows"][1]["used_percent"] == 25
    assert not any(w["label"] == "合计" for w in mini["windows"])


def test_zhipu_unit_mapping_mcp_total_bjt_and_whitelist(m):
    pu = m["provider_usage"]
    spec = pu.spec_for(_ch("zhipu", "coding-cn"))
    snap = pu.parse_payload(spec, {"data": {"limits": [
        {"type": "TOKENS_LIMIT", "unit": 3, "number": 5, "percentage": 74, "currentValue": 740, "usage": 1000, "nextResetTime": 1700000000000},
        {"type": "TOKENS_LIMIT", "unit": 6, "number": 1, "percentage": 23, "currentValue": 230, "usage": 1000, "nextResetTime": 1700604800000},
        {"type": "TIME_LIMIT", "unit": 5, "number": 1, "percentage": 5, "currentValue": 233, "usage": 4000, "remaining": 3767, "nextResetTime": 1701209600000, "usageDetails": [{"identity": "discard"}]},
    ], "unknown": {"huge": "raw"}}}, kind="quota")
    assert [w["id"] for w in snap["windows"]] == ["tokens_5h", "tokens_7d", "mcp_month"]
    assert snap["windows"][2]["used"] == "233" and snap["windows"][2]["total"] == "4000"
    assert snap["windows"][0]["reset_at"] == "2023-11-15T06:13:20+08:00"
    encoded = json.dumps(snap)
    assert "discard" not in encoded and "huge" not in encoded and "raw" not in encoded


def test_minimax_absolute_reset_uses_epoch_ms_not_duration_and_keeps_unlimited(m):
    pu = m["provider_usage"]
    snap = pu.parse_payload(pu.spec_for(_ch("minimax", "token-cn")), {"model_remains": [{
        "model_name": "m1", "current_interval_total_count": 0,
        "current_interval_usage_count": 99, "current_interval_status": "unlimited",
        "start_time": 1699996400000, "end_time": 1700000000000, "remains_time": 123456,
        "current_weekly_total_count": 100, "current_weekly_usage_count": 25,
        "weekly_start_time": 1700000000000, "weekly_end_time": 1700604800000,
        "weekly_remains_time": 654321,
    }]})
    current, weekly = snap["windows"]
    assert current["status"] == "unlimited" and "used_percent" not in current
    assert current["reset_at"] == current["end_at"] == "2023-11-15T06:13:20+08:00"
    assert weekly["reset_at"] == weekly["end_at"] == "2023-11-22T06:13:20+08:00"
    assert "123456" not in json.dumps(snap) and "654321" not in json.dumps(snap)


def test_failure_retains_success_cache_and_is_secret_free(m):
    pu, db = m["provider_usage"], m["state_db"]
    ch = _ch(key="TOP-SECRET")
    aid = pu.account_id(ch)
    old = {"source": "deepseek", "balances": [{"label": "总余额", "value": "9.9"}], "windows": [], "counters": [], "notices": [], "partial": False}
    db.provider_usage_save_success(aid, "deepseek", old)
    db.provider_usage_save_error(aid, "deepseek", "上游拒绝当前 Key", int(time.time() * 1000) + 60000)
    row = db.provider_usage_load(aid)
    assert json.loads(row["snapshot_json"]) == old
    assert row["last_error"] == "上游拒绝当前 Key"
    assert "TOP-SECRET" not in json.dumps(row)
    assert pu.cached(ch)["status"] in {"fresh", "stale_error"}


@pytest.mark.asyncio
async def test_zhipu_business_error_preserves_last_good_snapshot(m, monkeypatch):
    """HTTP 200 + 业务 code=500 必须视为失败，不得用空快照覆盖上次可用数据。

    实测智谱监控接口在故障时返回 HTTP 200，body 为
    ``{"code": 500, "msg": "Internal service error", "success": false}`` 且无
    ``data.limits``。若按成功解析，三类端点各得空结果、无 failures，界面上的
    用量会突然消失。
    """
    pu, db = m["provider_usage"], m["state_db"]
    ch = _ch("zhipu", "coding-global", key="business-error")
    aid, spec = pu.account_id(ch), pu.spec_for(ch)

    # 先写入一次可用快照。
    good = pu._merge(spec, [pu.parse_payload(
        spec, {"code": 200, "success": True,
               "data": {"limits": [{"type": "TOKENS_LIMIT", "unit": 3, "number": 5,
                                    "percentage": 42}]}},
        kind="quota")], [])
    db.provider_usage_save_success(aid, spec.adapter, good)

    async def business_fail(client, url, key, *, raw_auth=False):
        return {"code": 500, "msg": "Internal service error", "success": False}

    monkeypatch.setattr(pu, "_get", business_fail)
    with pytest.raises(pu.ProviderUsageError) as caught:
        await pu.fetch(spec, "key")
    assert caught.value.failure.message == "智谱用量接口返回业务错误（code=500）"

    # fetch 只负责抛错；上次快照不得被这次失败破坏（落盘由 worker 的
    # provider_usage_save_error 负责，它保留原 snapshot_json 只更新 last_error）。
    row = db.provider_usage_load(aid)
    assert json.loads(row["snapshot_json"]) == good

    # worker 的失败落盘路径：保留快照本体，只叠加错误信息。
    db.provider_usage_save_error(aid, spec.adapter, caught.value.failure.message, None)
    after = db.provider_usage_load(aid)
    assert json.loads(after["snapshot_json"]) == good
    assert after["last_error"] == "智谱用量接口返回业务错误（code=500）"


def test_zhipu_business_code_success_and_failure_are_distinguished(m):
    """业务码白名单：200/0 为成功，500 及未知码按失败处理。"""
    pu = m["provider_usage"]
    spec = pu.spec_for(_ch("zhipu", "coding-global"))
    limits = [{"type": "TOKENS_LIMIT", "unit": 3, "number": 5, "percentage": 42}]

    parsed = pu.parse_payload(spec, {"code": 200, "success": True, "data": {"limits": limits}}, kind="quota")
    assert [w["id"] for w in parsed["windows"]] == ["tokens_5h"]

    for bad in ({"code": 500, "success": False, "msg": "Internal service error"},
                {"code": 429, "success": False},
                {"code": "500", "success": False},
                {"code": 500, "success": False, "data": {"limits": []}}):
        with pytest.raises(pu.BusinessError):
            pu.parse_payload(spec, bad, kind="quota")

    # 无业务码字段时不误判（保持原有宽松解析，不影响旧形态响应）。
    assert pu.parse_payload(spec, {"limits": limits}, kind="quota")["windows"]


def test_business_error_maps_to_readable_message(m):
    """业务错误必须给出可读文案，而不是通用兜底。"""
    pu = m["provider_usage"]
    message, retry = pu._friendly_error(pu.BusinessError("智谱用量接口返回业务错误（code=500）"))
    assert message == "智谱用量接口返回业务错误（code=500）"
    assert retry is None


@pytest.mark.asyncio
async def test_zhipu_all_failed_preserves_429_retry_after_delta_and_http_date(m, monkeypatch):
    pu = m["provider_usage"]
    spec = pu.spec_for(_ch("zhipu", "coding-cn"))
    now = 1_700_000_000
    monkeypatch.setattr(pu.time, "time", lambda: now)
    headers = [
        {"Retry-After": "120"},
        {"Retry-After": "Tue, 14 Nov 2023 22:18:20 GMT"},  # now + 300s
        {},
    ]
    calls = 0
    async def fail_get(client, url, key, *, raw_auth=False):
        nonlocal calls
        response = __import__("httpx").Response(
            429, headers=headers[calls], content=b"SECRET RESPONSE BODY",
            request=__import__("httpx").Request("GET", url),
        )
        calls += 1
        raise __import__("httpx").HTTPStatusError("limited", request=response.request, response=response)
    monkeypatch.setattr(pu, "_get", fail_get)
    with pytest.raises(pu.ProviderUsageError) as caught:
        await pu.fetch(spec, "TOP-SECRET-KEY")
    assert caught.value.failure.message == "上游请求频率受限"
    assert caught.value.failure.retry_after == 300
    assert "SECRET" not in str(caught.value)


@pytest.mark.asyncio
async def test_zhipu_partial_429_saves_snapshot_and_persists_retry_deadline(m, monkeypatch):
    pu, db = m["provider_usage"], m["state_db"]
    ch = _ch("zhipu", "coding-cn", key="partial")
    aid, spec = pu.account_id(ch), pu.spec_for(ch)
    snap = pu._merge(spec, [pu.parse_payload(spec, {"data": {"limits": []}}, kind="quota")],
                     [pu.UpstreamFailure("上游请求频率受限", 600)])
    monkeypatch.setattr(pu, "fetch", lambda spec, key: asyncio.sleep(0, result=dict(snap)))
    monkeypatch.setattr(pu, "_still_live", lambda account: account == aid)
    await pu.start()
    try:
        assert pu.schedule_refresh(ch)
        for _ in range(100):
            if aid not in pu._INFLIGHT: break
            await asyncio.sleep(.01)
        row, runtime = db.provider_usage_load(aid), pu._RUNTIME[aid]
        saved = json.loads(row["snapshot_json"])
        assert saved["partial"] is True and "_retry_after_seconds" not in saved
        assert row["retry_after"] == runtime["retry_after"]
        assert runtime["next_refresh_at"] == runtime["retry_after"]
        assert runtime["retry_after"] >= int(time.time() * 1000) + 598_000
    finally:
        await pu.stop()


def test_registry_key_change_and_delete_last_account_clean_cache(m):
    pu, db, registry, config = m["provider_usage"], m["state_db"], m["registry"], m["config"]
    original = json.loads(json.dumps(config.get()))
    try:
        def add(name, key):
            registry.add_api_channel({
                "name": name, "baseUrl": "https://api.deepseek.com", "apiKey": key,
                "protocol": "anthropic", "providerId": "deepseek",
                "providerPresetId": "standard", "models": [], "enabled": True,
            })
        add("usage-life-a", "old-shared")
        add("usage-life-b", "old-shared")
        first = registry.get_channel("api:usage-life-a")
        old_aid = pu.account_id(first)
        db.provider_usage_save_success(old_aid, "deepseek", {"source": "deepseek"})
        assert registry.delete_api_channel("usage-life-a")
        assert db.provider_usage_load(old_aid) is not None  # still shared
        registry.update_api_channel("usage-life-b", {"apiKey": "replacement"})
        assert db.provider_usage_load(old_aid) is None
        replacement = registry.get_channel("api:usage-life-b")
        new_aid = pu.account_id(replacement)
        db.provider_usage_save_success(new_aid, "deepseek", {"source": "deepseek"})
        assert registry.delete_api_channel("usage-life-b")
        assert db.provider_usage_load(new_aid) is None
    finally:
        config.update(lambda cfg: (cfg.clear(), cfg.update(original)))
        registry.rebuild_from_config()


def test_account_cleanup_keeps_shared_then_deletes_last_cache_and_runtime(m, monkeypatch):
    pu, db, registry = m["provider_usage"], m["state_db"], m["registry"]
    first, second = _ch(key="shared-cleanup", name="first"), _ch(key="shared-cleanup", name="second")
    aid = pu.account_id(first)
    db.provider_usage_save_success(aid, "deepseek", {"source": "deepseek"})
    pu._RUNTIME[aid] = {"last_attempt": 1, "next_refresh_at": 2, "retry_after": 0}
    live = [second]
    monkeypatch.setattr(registry, "all_channels", lambda: list(live))
    assert not pu.cleanup_account_if_orphaned(aid)
    assert db.provider_usage_load(aid) is not None and aid in pu._RUNTIME
    live.clear()
    assert pu.cleanup_account_if_orphaned(aid)
    assert db.provider_usage_load(aid) is None and aid not in pu._RUNTIME


@pytest.mark.asyncio
async def test_singleflight_same_key_and_lifecycle_late_result(m, monkeypatch):
    pu, db = m["provider_usage"], m["state_db"]
    ch1, ch2 = _ch(name="one"), _ch(name="two")
    calls = []
    gate = asyncio.Event()
    async def fake_fetch(spec, key, *, channel_key=""):
        calls.append((spec.adapter, key))
        await gate.wait()
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", fake_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: True)
    await pu.start()
    try:
        assert pu.schedule_refresh(ch1)
        assert not pu.schedule_refresh(ch2)
        await asyncio.sleep(0)
        gate.set()
        aid = pu.account_id(ch1)
        for _ in range(100):
            if db.provider_usage_load(aid) is not None: break
            await asyncio.sleep(.01)
        assert len(calls) == 1 and db.provider_usage_load(aid)["snapshot_json"]

        # 渠道被删除/换 Key 后，迟到成功不得写入。
        ch3 = _ch(key="late", name="late")
        late_aid = pu.account_id(ch3)
        monkeypatch.setattr(pu, "_still_live", lambda aid: False)
        assert pu.schedule_refresh(ch3)
        for _ in range(100):
            if late_aid not in pu._INFLIGHT: break
            await asyncio.sleep(.01)
        assert db.provider_usage_load(late_aid) is None

        # 迟到失败同样不得创建 error-only 行。
        failed = _ch(key="late-error", name="late-error")
        failed_aid = pu.account_id(failed)
        async def fail_fetch(spec, key, *, channel_key=""):
            raise RuntimeError("上游服务暂时不可用")
        monkeypatch.setattr(pu, "fetch", fail_fetch)
        assert pu.schedule_refresh(failed)
        for _ in range(100):
            if failed_aid not in pu._INFLIGHT: break
            await asyncio.sleep(.01)
        assert db.provider_usage_load(failed_aid) is None
    finally:
        await pu.stop()


def test_startup_refresh_schedules_each_supported_account_once(m, monkeypatch):
    pu = m["provider_usage"]
    channels = [
        _ch("deepseek", "standard", key="shared", name="one"),
        _ch("deepseek", "standard", key="shared", name="two"),
        _ch("openrouter", "standard", key="shared", name="router"),
        _ch("custom", "standard", key="ignored", name="custom"),
    ]
    scheduled = []
    monkeypatch.setattr(
        pu, "schedule_refresh",
        lambda channel, *, force=False: scheduled.append((channel.display_name, force)) or True,
    )

    result = pu.schedule_startup_refresh(channels)

    assert result == {
        "supported_channels": 3,
        "supported_accounts": 2,
        "scheduled_accounts": 2,
    }
    assert scheduled == [("one", True), ("router", True)]


@pytest.mark.asyncio
async def test_schedule_returns_before_slow_provider(m, monkeypatch):
    pu = m["provider_usage"]
    gate = asyncio.Event()
    async def slow_fetch(spec, key, *, channel_key=""):
        await gate.wait()
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", slow_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: False)
    await pu.start()
    try:
        started = time.monotonic()
        assert pu.schedule_refresh(_ch(key="slow-provider"))
        assert time.monotonic() - started < .1
        gate.set()
        await asyncio.sleep(.01)
    finally:
        await pu.stop()


def test_runtime_not_started_returns_false_without_inflight(m):
    pu = m["provider_usage"]
    ch = _ch(key="offline")
    assert not pu.schedule_refresh(ch)
    assert pu.account_id(ch) not in pu._INFLIGHT


def test_no_token_refresh_keeps_usage_enabled_and_lifecycle_order(m, monkeypatch):
    pu = m["provider_usage"]
    monkeypatch.setenv("PARROT_NO_REFRESH", "1")
    assert pu.is_enabled()
    monkeypatch.setenv("PARROT_NO_REFRESH", "0")
    assert pu.is_enabled()
    server_path = _os.path.join(_os.path.dirname(_os.path.dirname(_os.path.dirname(__file__))), "server.py")
    with open(server_path, encoding="utf-8") as handle:
        source = handle.read()
    assert source.index("registry.install_config_reload_hook()") < source.index("await provider_usage.start()")
    assert source.index("await provider_usage.start()") < source.index("provider_usage.schedule_startup_refresh()")
    stop_pos = source.index("await provider_usage.stop()")
    assert stop_pos < source.index("_finalize_state_store()", stop_pos)


@pytest.mark.asyncio
async def test_single_queue_one_scheduler_three_workers_idempotent_and_threadsafe(m, monkeypatch):
    pu = m["provider_usage"]
    gate = asyncio.Event()
    calls = []
    async def fake_fetch(spec, key, *, channel_key=""):
        calls.append(key)
        await gate.wait()
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", fake_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: False)
    await pu.start()
    try:
        queue = pu._QUEUE
        scheduler = pu._SCHEDULER_TASK
        workers = list(pu._WORKER_TASKS)
        assert isinstance(queue, asyncio.Queue)
        assert scheduler is not None and scheduler.get_name() == "provider-usage-scheduler"
        assert len(workers) == 3 and all(not task.done() for task in workers)
        await pu.start()
        assert pu._QUEUE is queue and pu._SCHEDULER_TASK is scheduler and pu._WORKER_TASKS == workers

        # schedule_refresh 自身不能创建 thread 或 per-refresh task。
        with monkeypatch.context() as mp:
            mp.setattr(pu.threading, "Thread", lambda *a, **k: pytest.fail("refresh created a thread"))
            before = set(asyncio.all_tasks())
            assert pu.schedule_refresh(_ch(key="main-loop"))
            await asyncio.sleep(0)
            assert set(asyncio.all_tasks()) == before

        # 其他非 loop 线程可快速、安全预约到同一个 queue。
        result = []
        started = time.monotonic()
        thread = threading.Thread(target=lambda: result.append(pu.schedule_refresh(_ch(key="worker-thread"))))
        thread.start()
        thread.join(timeout=1)
        assert result == [True] and time.monotonic() - started < .2
        for _ in range(20):
            if len(calls) == 2: break
            await asyncio.sleep(.005)
        assert set(calls) == {"main-loop", "worker-thread"}
        gate.set()
    finally:
        await pu.stop()
    assert pu._QUEUE is None and pu._SCHEDULER_TASK is None and pu._WORKER_TASKS == []
    assert not pu._INFLIGHT and not pu._RUNTIME


@pytest.mark.asyncio
async def test_fixed_three_worker_concurrency_limit(m, monkeypatch):
    pu = m["provider_usage"]
    gate = asyncio.Event()
    active = maximum = completed = 0
    async def fake_fetch(spec, key, *, channel_key=""):
        nonlocal active, maximum, completed
        active += 1
        maximum = max(maximum, active)
        try:
            await gate.wait()
        finally:
            active -= 1
            completed += 1
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", fake_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: False)
    await pu.start()
    try:
        for i in range(9):
            assert pu.schedule_refresh(_ch(key=f"key-{i}", name=str(i)))
        for _ in range(100):
            if active == 3: break
            await asyncio.sleep(.01)
        assert active == maximum == 3
        gate.set()
        for _ in range(100):
            if completed == 9: break
            await asyncio.sleep(.01)
        assert completed == 9 and maximum == 3
    finally:
        await pu.stop()


def test_adapter_ttls_are_deadlines_not_timers(m):
    pu, db = m["provider_usage"], m["state_db"]
    for ch in (_ch("openrouter", "standard", key="ttl-60"), _ch("deepseek", "standard", key="ttl-300")):
        aid, spec = pu.account_id(ch), pu.spec_for(ch)
        db.provider_usage_save_success(aid, spec.adapter, {"source": spec.adapter})
        runtime = pu._initial_runtime(aid, spec)
        assert runtime["next_refresh_at"] - runtime["last_attempt"] == spec.ttl * 1000
    assert pu.spec_for(_ch("openrouter", "standard")).ttl == 60
    assert pu.spec_for(_ch("deepseek", "standard")).ttl == 300


@pytest.mark.asyncio
async def test_startup_preheat_uses_shared_queue_dedupes_and_respects_retry(m, monkeypatch):
    pu, db = m["provider_usage"], m["state_db"]
    shared1 = _ch(key="shared-startup", name="one")
    shared2 = _ch(key="shared-startup", name="two")
    router = _ch("openrouter", "standard", key="router-startup", name="router")
    backed_off = _ch("deepseek", "standard", key="backoff", name="backoff")
    backed_aid = pu.account_id(backed_off)
    db.provider_usage_save_error(backed_aid, "deepseek", "上游请求频率受限", int(time.time() * 1000) + 120_000)
    calls = []
    async def fake_fetch(spec, key, *, channel_key=""):
        calls.append(key)
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", fake_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: False)
    await pu.start()
    queue = pu._QUEUE
    try:
        result = pu.schedule_startup_refresh([shared1, shared2, router, backed_off])
        assert result == {"supported_channels": 4, "supported_accounts": 3, "scheduled_accounts": 2}
        assert pu._QUEUE is queue
        for _ in range(100):
            if len(calls) == 2: break
            await asyncio.sleep(.01)
        assert set(calls) == {"shared-startup", "router-startup"}
        assert "backoff" not in calls
    finally:
        await pu.stop()


@pytest.mark.asyncio
async def test_ttl_scan_is_memory_only_after_first_seen_and_due_only(m, monkeypatch):
    pu = m["provider_usage"]
    ch = _ch("openrouter", "standard", key="ttl")
    monkeypatch.setattr(pu, "_live_channels", lambda: [ch])
    gate = asyncio.Event()
    async def fake_fetch(spec, key, *, channel_key=""):
        await gate.wait()
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", fake_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: False)
    await pu.start()
    try:
        aid = pu.account_id(ch)
        now_ms = int(time.time() * 1000)
        pu._RUNTIME[aid] = {"last_attempt": now_ms, "next_refresh_at": now_ms + 60_000, "retry_after": 0}
        monkeypatch.setattr(m["state_db"], "provider_usage_load", lambda aid: pytest.fail("TTL tick read SQLite"))
        assert pu._scan(force=False)["scheduled_accounts"] == 0
        pu._RUNTIME[aid]["next_refresh_at"] = now_ms - 1
        assert pu._scan(force=False)["scheduled_accounts"] == 1
        await asyncio.sleep(0)
        gate.set()
    finally:
        await pu.stop()


@pytest.mark.asyncio
async def test_worker_success_error_and_retry_update_deadline_preserve_stale(m, monkeypatch):
    pu, db = m["provider_usage"], m["state_db"]
    success_ch = _ch("openrouter", "standard", key="success")
    error_ch = _ch("deepseek", "standard", key="error")
    stale = {"source": "deepseek", "balances": [{"label": "总余额", "value": "9"}], "windows": [], "counters": [], "notices": [], "partial": False}
    error_aid = pu.account_id(error_ch)
    db.provider_usage_save_success(error_aid, "deepseek", stale)
    response = __import__("httpx").Response(429, headers={"Retry-After": "120"}, request=__import__("httpx").Request("GET", "https://example.invalid"))
    async def fake_fetch(spec, key, *, channel_key=""):
        if key == "error":
            raise __import__("httpx").HTTPStatusError("limited", request=response.request, response=response)
        return {"source": spec.adapter, "balances": [], "windows": [], "counters": [], "notices": [], "partial": False}
    monkeypatch.setattr(pu, "fetch", fake_fetch)
    monkeypatch.setattr(pu, "_still_live", lambda aid: True)
    await pu.start()
    try:
        # Existing success is force-refreshable after manual minimum, while stale survives error.
        db.provider_usage_set_fetched_at(error_aid, int(time.time() * 1000) - 9000)
        assert pu.schedule_refresh(success_ch)
        assert pu.schedule_refresh(error_ch, force=True)
        for _ in range(100):
            if not pu._INFLIGHT: break
            await asyncio.sleep(.01)
        success_rt = pu._RUNTIME[pu.account_id(success_ch)]
        error_rt = pu._RUNTIME[error_aid]
        assert success_rt["next_refresh_at"] > success_rt["last_attempt"]
        assert success_rt["retry_after"] == 0
        assert error_rt["retry_after"] == error_rt["next_refresh_at"]
        assert error_rt["next_refresh_at"] >= int(time.time() * 1000) + 118_000
        row = db.provider_usage_load(error_aid)
        assert json.loads(row["snapshot_json"]) == stale and row["last_error"] == "上游请求频率受限"
    finally:
        await pu.stop()



