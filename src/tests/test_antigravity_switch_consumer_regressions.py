"""Switch consumers: local cancellation is not an upstream failure.

Run only via isolated_pytest.py. Synthetic credentials and fake HTTP/native
transports select the pre-send interleaving; production final guards still run.
"""
from __future__ import annotations

import copy
import json
import time

import pytest

from src import config, cooldown, oauth_manager as om, state_db
from src.channel import registry
from src.management_control import ManagementError, ManagementErrorCode
from src.management_control.context import ManagementContext
from src.management_auth.principal import ManagementPrincipal, AuthMethod
from src.management_control.oauth import OAuthControl
from src.oauth import antigravity as ag, quota_reset_timer
from src.tests.test_antigravity_channel_switch import _ag_account


@pytest.fixture
def scene(monkeypatch):
    original = copy.deepcopy(config.get())
    state_db.init()
    monkeypatch.setattr(config, "_reload_callbacks", [])
    monkeypatch.delenv("PARROT_NO_REFRESH", raising=False)
    monkeypatch.setattr(quota_reset_timer, "_timers", {})
    monkeypatch.setattr(om, "_DUE_QUOTA_REFRESH_AT", {})
    registry.install_config_reload_hook()
    account = dict(_ag_account("switch-consumer@example.test"),
                   expired="2000-01-01T00:00:00Z",
                   last_model_sync_attempt="2000-01-01T00:00:00Z",
                   last_model_sync_error="previous upstream error")
    config.update(lambda c: c.update(
        oauthAccounts=[account], channels=[], oauth={"mockMode": False},
        quotaMonitor={"enabled": True}, antigravityOAuth={**c["antigravityOAuth"], "enabled": True}))
    cooldown.clear_all()
    try:
        yield om.get_account_key(account)
    finally:
        cooldown.clear_all()
        config.update(lambda c: (c.clear(), c.update(copy.deepcopy(original))))


def close():
    config.update(lambda c: c["antigravityOAuth"].update(enabled=False))


def presend_close(monkeypatch, *, native):
    attempted, sent = [], []
    config.update(lambda c: c["antigravityOAuth"].setdefault("tlsFingerprint", {}).update(enabled=native))

    def transport(*args, **kwargs):
        attempted.append(str(args[1] if native else args[0]))
        close()  # Admission passed; no request bytes have been handed off yet.
        if native:
            kwargs["extensions"]["parrot_before_native_handoff"]()
        else:
            kwargs["extensions"]["trace"]("http11.send_request_headers.started", {})
        sent.append(args)
        raise AssertionError("closed channel must not physically send")

    if native:
        from src.transports import go_tls
        monkeypatch.setattr(go_tls, "request_sync", transport)
    else:
        monkeypatch.setattr(ag.network, "post_sync", transport)
    return attempted, sent


@pytest.fixture
def failure_notifications(monkeypatch):
    notices = []
    monkeypatch.setattr(om.reporting, "refresh_failed", lambda *a, **kw: notices.append((a, kw)))
    monkeypatch.setattr(om.reporting, "quota", lambda *a, **kw: notices.append((a, kw)))
    return notices


@pytest.mark.parametrize("native", [False, True], ids=["http", "native"])
@pytest.mark.asyncio
async def test_proactive_presend_close_skips_without_failure(scene, monkeypatch, native, failure_notifications):
    attempted, sent = presend_close(monkeypatch, native=native)
    before = copy.deepcopy(om.get_account(scene))
    result = await om.proactive_refresh_once()
    assert len(attempted) == 1 and sent == []
    assert failure_notifications == []
    assert result == {"switch-consumer@example.test": "skipped:channel_disabled"}
    assert om.get_account(scene) == before
    print("PROACTIVE", native, result, "sent=0 failed_notifications=0 account_unchanged=True")


@pytest.mark.parametrize("native", [False, True], ids=["http", "native"])
@pytest.mark.parametrize("phase", ["token", "catalog"])
@pytest.mark.asyncio
async def test_catalog_presend_close_keeps_sync_error_and_backoff(scene, monkeypatch, native, phase, failure_notifications):
    if phase == "catalog":
        config.update(lambda c: c["oauthAccounts"][0].update(expired="2999-01-01T00:00:00Z"))
    attempted, sent = presend_close(monkeypatch, native=native)
    before = copy.deepcopy(om.get_account(scene))
    assert om._model_sync_due(before)
    result = await om.oauth_model_sync_once(force=True, notify_changes=False)
    assert len(attempted) == 1 and sent == []
    assert result[0]["action"] == "skipped:channel_disabled"
    assert om.get_account(scene) == before
    assert failure_notifications == []
    # Reopening must not inherit a synthetic failure's new retry delay.
    config.update(lambda c: c["antigravityOAuth"].update(enabled=True))
    assert om._model_sync_due(om.get_account(scene))
    print("CATALOG", phase, native, result, "sent=0 sync_state_unchanged=True still_due=True")


@pytest.mark.parametrize("native", [False, True], ids=["http", "native"])
@pytest.mark.parametrize("entry", ["scheduled", "unscheduled", "due"])
@pytest.mark.parametrize("phase", ["token", "quota_rpc"])
@pytest.mark.asyncio
async def test_quota_presend_close_cancels_without_backoff(scene, monkeypatch, native, entry, phase, failure_notifications):
    om.set_disabled_by_quota(scene, None, observation={
        "source": "antigravity_account_quota", "reason": "INSUFFICIENT_G1_CREDITS_BALANCE"})
    if phase == "quota_rpc":
        config.update(lambda c: c["oauthAccounts"][0].update(expired="2999-01-01T00:00:00Z"))
    attempted, sent = presend_close(monkeypatch, native=native)
    before = copy.deepcopy(om.get_account(scene))
    cache_before = state_db.quota_load(scene)
    state_key = om.account_state_key(before)
    # Preserve existing failure history, but admit this otherwise due attempt.
    timer = quota_reset_timer._Timer(failures=2, retry_at=0.0)
    quota_reset_timer._timers[state_key] = timer
    previous_timer = copy.deepcopy(timer)
    if entry == "due":
        result = await om.refresh_due_quota_windows_once()
    else:
        result = await om.quota_monitor_once(scheduled=entry == "scheduled")
    assert len(attempted) == 1 and sent == []
    assert result == {"switch-consumer@example.test": "skipped:channel_disabled"}
    assert timer == previous_timer and not timer.in_flight
    assert om.get_account(scene) == before
    assert state_db.quota_load(scene) == cache_before
    assert failure_notifications == []
    print("QUOTA", entry, phase, native, result, "sent=0 failures=2 retry_at=0 cache/account_unchanged=True")


@pytest.mark.parametrize("native", [False, True], ids=["http", "native"])
def test_manual_token_presend_close_is_local_rejection(scene, monkeypatch, native, failure_notifications):
    attempted, sent = presend_close(monkeypatch, native=native)
    before = copy.deepcopy(om.get_account(scene))
    with pytest.raises(ManagementError) as caught:
        OAuthControl().refresh_token(ManagementContext("switch-consumer-request", ManagementPrincipal.administrator(subject_id="switch-consumer", auth_method=AuthMethod.MANAGEMENT_KEY)), scene)
    assert len(attempted) == 1 and sent == []
    assert caught.value.code is ManagementErrorCode.INVALID_OPERATION_STATE
    assert caught.value.retryable is False
    assert om.get_account(scene) == before and failure_notifications == []
    print("MANUAL_TOKEN", native, caught.value.code.value, "sent=0 retryable=False")


def wait(store, ctx, operation):
    deadline = time.monotonic() + 5
    while time.monotonic() < deadline:
        current = store.get(ctx, operation.id)
        if current.status.value not in {"queued", "running"}:
            return current
        time.sleep(.005)
    pytest.fail("model-center sync did not finish")


@pytest.mark.parametrize("all_sources", [False, True], ids=["single", "all"])
def test_model_center_closed_sync_is_local_rejection(scene, monkeypatch, all_sources, failure_notifications):
    from src.management_control.models import ModelCenterControl, ModelSourceRef, ModelSourceType
    from src.management_control.operations import OperationStore
    calls = []
    monkeypatch.setattr(ag, "request_sync", lambda *a, **kw: calls.append(a))
    close()
    before = copy.deepcopy(om.get_account(scene))
    ctx = ManagementContext("switch-consumer-request", ManagementPrincipal.administrator(subject_id="switch-consumer", auth_method=AuthMethod.MANAGEMENT_KEY))
    store = OperationStore(max_workers=1)
    try:
        control = ModelCenterControl(operations=store, oauth=OAuthControl())
        source = None if all_sources else ModelSourceRef(ModelSourceType.OAUTH, scene)
        current = wait(store, ctx, control.start_upstream_sync(ctx, source))
        # Keep the existing per-source batch contract: a local refusal is not
        # an upstream failure or an uncertain remote operation.
        row, = current.result["items"]
        assert row["errorCode"] == "INVALID_OPERATION_STATE"
        assert "远端操作结果未确认" not in row.get("errorMessage", "")
        assert calls == [] and failure_notifications == []
        assert om.get_account(scene) == before
        print("MODEL_CENTER_CLOSED", all_sources, json.dumps(current.result, ensure_ascii=False), "sent=0")
    finally:
        store.close()


def test_notification_closed_sync_is_local_rejection(scene, monkeypatch, failure_notifications):
    calls = []
    monkeypatch.setattr(ag, "request_sync", lambda *a, **kw: calls.append(a))
    close()
    before = copy.deepcopy(om.get_account(scene))
    with pytest.raises(ManagementError) as caught:
        OAuthControl().notification_operation(ManagementContext("switch-consumer-request", ManagementPrincipal.administrator(subject_id="switch-consumer", auth_method=AuthMethod.MANAGEMENT_KEY)), scene, before, "sync_models")
    assert caught.value.code is ManagementErrorCode.INVALID_OPERATION_STATE
    assert not caught.value.retryable
    assert calls == [] and failure_notifications == [] and om.get_account(scene) == before
    print("NOTIFICATION_SYNC_CLOSED", caught.value.code.value, "sent=0")


def test_manual_real_upstream_failure_is_not_hidden(scene, monkeypatch):
    async def failed(*a, **kw):
        raise RuntimeError("synthetic upstream failure")
    control = OAuthControl()
    monkeypatch.setattr(control.backend, "force_refresh", failed)
    with pytest.raises(ManagementError) as caught:
        control.refresh_token(ManagementContext("switch-consumer-request", ManagementPrincipal.administrator(subject_id="switch-consumer", auth_method=AuthMethod.MANAGEMENT_KEY)), scene)
    assert caught.value.code is ManagementErrorCode.UPSTREAM_ERROR
    assert caught.value.retryable


@pytest.mark.parametrize("native", [False, True], ids=["http", "native"])
@pytest.mark.parametrize("all_accounts", [False, True], ids=["single", "all"])
def test_manual_usage_presend_close_is_local_or_skipped(scene, monkeypatch, native, all_accounts, failure_notifications):
    from src.management_control.operations import OperationStore
    attempted, sent = presend_close(monkeypatch, native=native)
    before = copy.deepcopy(om.get_account(scene))
    cache_before = state_db.quota_load(scene)
    control, ctx = OAuthControl(), ManagementContext("switch-consumer-request", ManagementPrincipal.administrator(subject_id="switch-consumer", auth_method=AuthMethod.MANAGEMENT_KEY))
    store = OperationStore(max_workers=1)
    try:
        operation = (control.refresh_all_usage(ctx, store) if all_accounts
                     else control.refresh_usage(ctx, scene, store))
        current = wait(store, ctx, operation)
        assert len(attempted) == 1 and sent == []
        if all_accounts:
            assert current.result["failed"] == 0 and current.result["skipped"] == 1
            assert current.result["accounts"] == [{"accountId": scene, "status": "skipped", "reason": "channel_disabled"}]
        else:
            assert current.error.code is ManagementErrorCode.INVALID_OPERATION_STATE
            assert not current.error.retryable
        assert failure_notifications == [] and om.get_account(scene) == before
        assert state_db.quota_load(scene) == cache_before
        print("MANUAL_USAGE", all_accounts, native, "sent=0 local_rejection_or_skip=True cache_unchanged=True")
    finally:
        store.close()


@pytest.mark.parametrize("native", [False, True], ids=["http", "native"])
@pytest.mark.asyncio
async def test_local_close_does_not_emit_upstream_failure_diagnostic(scene, monkeypatch, native, caplog):
    attempted, sent = presend_close(monkeypatch, native=native)
    await om.proactive_refresh_once()
    assert len(attempted) == 1 and sent == []
    assert not [r for r in caplog.records if r.name == "src.safe_diagnostics" and "management_failure" in r.message]
