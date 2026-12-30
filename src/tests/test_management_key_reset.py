"""Management key reset changes the live key without a restart."""
import copy

import pytest

from src import config
from src.management_auth import AuthMethod, ManagementPrincipal, SessionAuthenticationError
from src.management_control import ManagementContext, ManagementError, ManagementErrorCode
from src.management_control.system import SettingsControl
from src.tests.test_management_api_foundation import FAKE_KEY, build_app


@pytest.fixture
def cfg(monkeypatch):
    value = copy.deepcopy(config.DEFAULT_CONFIG)
    value["management"]["managementKey"] = FAKE_KEY
    monkeypatch.setattr(config, "get", lambda: value)
    monkeypatch.setattr(config, "update", lambda fn: fn(value))
    return value


def test_reset_through_runtime_controls_switches_the_live_key(tmp_path, cfg):
    _app, runtime, _ = build_app(tmp_path)
    settings = runtime.control_owner().system.settings
    context = ManagementContext(request_id="key-reset", actor=ManagementPrincipal.administrator(subject_id="administrator", auth_method=AuthMethod.MANAGEMENT_KEY))
    assert settings.management_key(context) == FAKE_KEY
    old = runtime.sessions.create_from_management_key(FAKE_KEY, source="old", request_id="r1")

    key, revoked = settings.reset_management_key(context)

    assert key.startswith("pmk_") and len(key) == 68 and key != FAKE_KEY
    assert cfg["management"]["managementKey"] == key
    assert settings.management_key(context) == key
    assert revoked == 1
    with pytest.raises(SessionAuthenticationError):
        runtime.sessions.verify(old.credential)
    with pytest.raises(SessionAuthenticationError):
        runtime.sessions.create_from_management_key(FAKE_KEY, source="stale", request_id="r2")
    assert runtime.sessions.create_from_management_key(key, source="new", request_id="r3")
    assert any(row["action"] == "settings.management-key.reset" and row["result"] == "succeeded"
               for row in runtime.state_store.audit_snapshot())


def test_reset_without_a_running_session_service_changes_nothing(cfg):
    settings = SettingsControl()
    with pytest.raises(ManagementError) as exc:
        settings.reset_management_key(ManagementContext(request_id="key-reset-not-ready", actor=ManagementPrincipal.administrator(subject_id="administrator", auth_method=AuthMethod.MANAGEMENT_KEY)))
    assert exc.value.code is ManagementErrorCode.SERVICE_NOT_READY
    assert cfg["management"]["managementKey"] == FAKE_KEY
