from __future__ import annotations

import asyncio
from contextlib import contextmanager

import pytest
from fastapi.testclient import TestClient

from src.management_auth import AuthMethod, ManagementPrincipal
from src.management_control import (
    BoundedAuditSink,
    ManagementContext,
    ManagementError,
    ManagementErrorCode,
)
from src.management_control.operations import OperationStatus
from src.management_control.system import SettingsControl
from src.tests.management_system_network_support import (
    FakeConfig,
    bearer,
    build_p6_app,
    create_session,
)

PREFIX = "/api/management/v1"
MARKER = "exception-boundary-apiToken-credential"

def _management_context() -> ManagementContext:
    return ManagementContext(
        request_id="exception-boundary",
        actor=ManagementPrincipal.administrator(
            subject_id="boundary-admin",
            auth_method=AuthMethod.MANAGEMENT_KEY,
            session_id="boundary-session",
        ),
    )


def _assert_safe_dependency(exc: ManagementError) -> None:
    assert exc.code is ManagementErrorCode.DEPENDENCY_UNAVAILABLE
    assert exc.retryable is True
    assert MARKER not in str(exc)

def _assert_failed_audit(audit, *, action: str, prior: int = 0) -> None:
    records = [row for row in audit.snapshot() if row.action == action]
    assert len(records) == prior + 1
    assert records[-1].result == "failed"
    assert MARKER not in repr(records[-1])

class _StagedConfig(FakeConfig):
    def __init__(self, stage: str) -> None:
        super().__init__()
        self.stage = stage
        self.get_calls = 0
        self.failure = RuntimeError(f"config {stage} failed {MARKER}")

    def get(self):
        self.get_calls += 1
        if self.stage == "get" and self.get_calls == 1:
            raise self.failure
        if self.stage == "post_get" and self.get_calls == 2:
            raise self.failure
        return super().get()

    def update(self, mutator, **kwargs):
        if self.stage == "update":
            raise self.failure
        return super().update(mutator, **kwargs)

    @contextmanager
    def serialized_updates(self):
        if self.stage == "enter":
            raise self.failure
        try:
            with super().serialized_updates():
                yield
        finally:
            if self.stage == "exit":
                raise self.failure

def test_settings_get_config_and_reader_failures_are_stable_http_and_direct(tmp_path):
    app, _runtime, fixture = build_p6_app(tmp_path)
    with TestClient(app) as client:
        headers = bearer(create_session(client))

        failure = RuntimeError(f"settings get failed {MARKER}")
        fixture.config.get = lambda: (_ for _ in ()).throw(failure)
        response = client.get(PREFIX + "/settings/timeouts", headers=headers)
        assert response.status_code == 503, response.text
        assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"
        assert MARKER not in response.text

    config = FakeConfig()
    control = SettingsControl(config=config)
    reader_failure = RuntimeError(f"settings reader failed {MARKER}")
    control._timeouts = lambda _cfg: (_ for _ in ()).throw(reader_failure)
    with pytest.raises(ManagementError) as caught:
        control.get(_management_context(), "timeouts")
    _assert_safe_dependency(caught.value)

    with pytest.raises(ManagementError) as missing:
        control.get(_management_context(), "not-a-resource")
    assert missing.value.code is ManagementErrorCode.RESOURCE_NOT_FOUND



@pytest.mark.parametrize(
    ("case", "path"),
    (
        ("settings_config", "/network"),
        ("settings_projection", "/network"),
        ("cache", "/network/dns/cache"),
        ("monitor", "/network/monitor"),
        ("checks", "/network/monitor/checks"),
    ),
)
def test_network_read_gateway_and_projection_failures_are_stable_http(
    tmp_path, case, path,
):
    app, _runtime, fixture = build_p6_app(tmp_path)
    failure = RuntimeError(f"network read {case} failed {MARKER}")
    if case == "settings_config":
        fixture.gateway.config_get = lambda: (
            _ for _ in ()
        ).throw(failure)
    elif case == "settings_projection":
        fixture.controls.network._network = lambda *_args, **_kwargs: (
            _ for _ in ()
        ).throw(failure)
    elif case == "cache":
        fixture.gateway.dns_cache = lambda: (
            _ for _ in ()
        ).throw(failure)
    elif case == "monitor":
        fixture.gateway.monitor_config = lambda: (
            _ for _ in ()
        ).throw(failure)
    else:
        fixture.gateway.checks = lambda: (
            _ for _ in ()
        ).throw(failure)

    with TestClient(app) as client:
        headers = bearer(create_session(client))
        response = client.get(PREFIX + path, headers=headers)
    assert response.status_code == 503, response.text
    assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"
    assert MARKER not in response.text

def _operation_plan_id(runtime, context, operation_id: str) -> str:
    operation = runtime.operations.get(context, operation_id)
    assert operation.status is OperationStatus.SUCCEEDED
    return operation.result["plan"]["id"]

def test_network_gateway_failure_is_stable_and_secret_free_http(tmp_path):
    app, _runtime, fixture = build_p6_app(tmp_path)
    failure = RuntimeError(f"network HTTP sync failed {MARKER}")
    fixture.gateway.sync_system_dns = lambda: (_ for _ in ()).throw(failure)
    with TestClient(app) as client:
        headers = bearer(create_session(client))
        response = client.post(
            PREFIX + "/network/dns/actions/sync-system", headers=headers,
        )
    assert response.status_code == 503, response.text
    assert response.json()["error"]["code"] == "DEPENDENCY_UNAVAILABLE"
    assert MARKER not in response.text
    _assert_failed_audit(fixture.audit, action="network.dns.sync")

@pytest.mark.parametrize("kind", ("dns", "socks5", "monitor"))
def test_network_worker_terminal_failures_are_stable_operations_and_single_audits(
    tmp_path, kind,
):
    _app, runtime, fixture = build_p6_app(tmp_path)
    context = _management_context()
    failure = RuntimeError(f"network {kind} worker failed {MARKER}")
    control = fixture.controls.network
    if kind == "dns":
        fixture.gateway.test_dns = lambda _servers: (
            _ for _ in ()
        ).throw(failure)
        operation = control.start_dns_test(context, ["1.1.1.1"])
        action = "network.dns.test"
    elif kind == "socks5":
        async def fail_socks5(_url):
            raise failure
        fixture.gateway.test_socks5 = fail_socks5
        operation = control.start_socks5_test(
            context, "socks5://proxy.invalid:1080",
        )
        action = "network.socks5.test"
    else:
        fixture.gateway.format_monitor_result = lambda _item: (
            _ for _ in ()
        ).throw(failure)
        operation = control.run_monitor(context)
        action = "network.monitor.run"

    terminal = runtime.operations.get(context, operation.id)
    assert terminal.status is OperationStatus.FAILED
    assert terminal.result is None
    assert terminal.error is not None
    assert terminal.error.code is ManagementErrorCode.DEPENDENCY_UNAVAILABLE
    assert "network." in terminal.error.message and "具体原因尚不确定" in terminal.error.message
    assert "不要盲目重复提交" in terminal.error.message
    assert MARKER not in repr(terminal)
    records = [row for row in fixture.audit.snapshot() if row.action == action]
    assert len(records) == 1
    assert records[0].result == "failed"
    assert MARKER not in repr(records[0])
