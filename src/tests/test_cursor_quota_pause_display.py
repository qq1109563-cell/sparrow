"""Cursor quota pauses are not failed requests; the pool guard stays enforced."""
from __future__ import annotations

import time
from datetime import datetime, timedelta, timezone

import pytest

from src import config, cooldown, oauth_manager, state_db
from src.tests import test_cursor_oauth_integration as fixtures

ACCOUNT = "cursor:cursor-user-1"
CHANNEL = "oauth:" + ACCOUNT
FABLE = "claude-fable-5"
COMPOSER = "composer-2.5"
DISABLED = "gpt-5.5"


@pytest.fixture
def env():
    fixtures.setup_function(None)
    account = fixtures._install_account()
    account["cursor_disabled_models"] = [DISABLED]
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [account],
        "quotaMonitor": {**cfg.get("quotaMonitor", {}), "disableThresholdPercent": 100},
    }))
    reset = datetime.now(timezone.utc) + timedelta(days=27)
    usage = {
        "cursor": {
            "api_percent_used": 100.0, "auto_percent_used": 0.01,
            "billing_cycle_end": reset.isoformat(), "auto_bucket_models": [COMPOSER],
            "limit_cents": 40000, "total_spend_cents": 10018,
            "remaining_cents": 29982, "total_utilization": 25.045,
        },
        "openai": {"thirty_day": {"utilization": 25.045, "resets_at": reset.isoformat()}},
    }
    yield account, usage, int(reset.timestamp() * 1000)
    fixtures.teardown_function(None)


def pause(usage):
    return oauth_manager.evaluate_and_toggle_by_usage(ACCOUNT, usage, threshold=100, fresh=True)


def test_pool_pause_keeps_guard_and_does_not_count_failures(env):
    account, usage, deadline = env
    result = pause(usage)
    assert result["cooled_models"] == 2
    for model in (FABLE, DISABLED):
        assert cooldown.is_blocked(CHANNEL, model)
        saved = state_db.error_load(CHANNEL, model)
        assert saved["error_count"] == 0
        assert saved["cooldown_until"] == deadline
        assert cooldown.get_state(CHANNEL, model)["first_error_at"] is None
    assert not cooldown.is_blocked(CHANNEL, COMPOSER)
    assert oauth_manager.get_account(ACCOUNT)["enabled"] is True
    assert pause(usage)["cooled_models"] == 0
    assert state_db.error_load(CHANNEL, FABLE)["error_count"] == 0

    # The disabled model remains guarded even if subsequently enabled by the user.
    config.update(lambda cfg: cfg["oauthAccounts"][0].update({"cursor_disabled_models": []}))
    assert cooldown.is_blocked(CHANNEL, DISABLED)
    usage["cursor"]["api_percent_used"] = 20
    assert pause(usage)["recovered_models"] == 2
    assert not cooldown.is_blocked(CHANNEL, FABLE)


def test_pause_preserves_real_failure_count_and_ladder_time(env):
    _, usage, _ = env
    cooldown.record_error(CHANNEL, FABLE, "real request failure")
    old = cooldown.get_state(CHANNEL, FABLE)
    pause(usage)
    new = cooldown.get_state(CHANNEL, FABLE)
    assert old["error_count"] == new["error_count"] == 1
    assert old["first_error_at"] == new["first_error_at"]
    assert old["last_advance_at"] == new["last_advance_at"]
    assert state_db.error_load(CHANNEL, FABLE)["error_count"] == 1
    assert cooldown.is_blocked(CHANNEL, FABLE)


def test_zero_count_pause_survives_state_reload(env, monkeypatch):
    _, usage, _ = env
    pause(usage)
    monkeypatch.setattr(cooldown, "_initialized", False)
    monkeypatch.setattr(cooldown, "_entries", {})
    cooldown.init()
    assert cooldown.is_blocked(CHANNEL, FABLE)
    assert cooldown.get_state(CHANNEL, FABLE)["error_count"] == 0


def test_failed_pause_save_does_not_publish_memory_only_guard(env, monkeypatch):
    _, _, deadline = env
    old = cooldown.get_state(CHANNEL, FABLE)
    def fail(*args, **kwargs):
        raise RuntimeError("test write failure")
    monkeypatch.setattr(state_db, "error_save", fail)
    with pytest.raises(RuntimeError, match="test write failure"):
        cooldown.record_quota_pause(CHANNEL, FABLE, "quota", cooldown_until=deadline)
    assert cooldown.get_state(CHANNEL, FABLE) == old
