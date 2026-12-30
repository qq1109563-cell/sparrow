"""Regular quota reads fill opt-in reset blocks without losing quota/spend."""
import copy
import json

import httpx
import pytest
from src import oauth_manager as om, state_db
from src.oauth import claude_reset as cr
from src.tests.test_claude_reset import env


def test_regular_refresh_does_not_fan_out_and_reuses_explicit_status(env, monkeypatch):
    calls = []
    def get(url, **kw):
        calls.append(url)
        program = "cedar_ember" if "?cedar_ember" in url else "juniper_tide" if "?at_wall" in url else None
        value = {program: copy.deepcopy(env.usage[program])} if program else {
            key: copy.deepcopy(value) for key, value in env.usage.items() if key not in cr.PROGRAMS}
        return httpx.Response(200, json=value, request=httpx.Request("GET", url))
    monkeypatch.setattr(cr.network, "get_sync", get)
    for staged in (False, True):
        result = env.control.refresh_usage_now(env.ctx, env.key, on_stage=(lambda *a: None) if staged else None)
        assert "error" not in result
        raw = json.loads(state_db.quota_load(env.key)["raw_data"])
        assert raw["five_hour"] == env.usage["five_hour"]
        assert raw["extra_usage"] == env.usage["extra_usage"]
        assert "cedar_ember" not in raw
    assert calls == [om.OAUTH_USAGE_URL, om.OAUTH_USAGE_URL]
    env.control.refresh_claude_reset_status(env.ctx, env.key)
    env.control.refresh_usage_now(env.ctx, env.key)
    raw = json.loads(state_db.quota_load(env.key)["raw_data"])
    assert raw["cedar_ember"] == env.usage["cedar_ember"]
    assert raw["claude_reset_queries"]["cedar_ember"]["state"] == "cached"
    assert calls == [om.OAUTH_USAGE_URL, om.OAUTH_USAGE_URL,
                     om.OAUTH_USAGE_URL + "?cedar_ember=1&skip_spend=1", om.OAUTH_USAGE_URL]
    assert not env.posts


def test_quota_save_preserves_reset_blocks_and_populates_card_and_detail_sections(env):
    from src.management_control.oauth import usage_sections

    state_db.quota_save(env.key, om.flatten_usage({
        "five_hour": {"utilization": 10.0, "resets_at": "2030-01-01T05:00:00Z"},
        "seven_day": {"utilization": 14.0, "resets_at": "2030-01-07T00:00:00Z"},
    }))
    expected = om.account_state_key(om.get_account(env.key))
    state_db.quota_patch_claude_reset_status(env.key, {
        "cedar_ember": {
            "eligible": True,
            "at_limit": False,
            "grants": [
                {"id": "launch-2610-fable-week", "type": "full", "gives_back_weekly": True, "resets_left": 1, "resets_total": 1, "paused": False},
                {"id": "full-reset-2611", "type": "full", "gives_back_weekly": False, "resets_left": 1, "resets_total": 1, "paused": False},
            ],
            "weekly_resets_at": "2030-01-07T00:00:00Z",
        },
        "juniper_tide": {"eligible": False, "available": False, "ineligible_reason": "not_at_wall"},
        "claude_reset_queries": {"cedar_ember": {"state": "known", "fetched_at": 1000}},
    }, expected_state_key=expected)

    # Subsequent ordinary /api/oauth/usage refresh (after 60s memory cache expiry)
    # must NOT wipe out persisted cedar_ember / juniper_tide in state_db.
    state_db.quota_save(env.key, om.flatten_usage({
        "five_hour": {"utilization": 25.0, "resets_at": "2030-01-01T05:00:00Z"},
        "seven_day": {"utilization": 20.0, "resets_at": "2030-01-07T00:00:00Z"},
    }))
    row = state_db.quota_load(env.key)
    raw = json.loads(row["raw_data"])
    assert row["five_hour_util"] == 25.0
    assert len(raw["cedar_ember"]["grants"]) == 2
    assert raw["juniper_tide"]["ineligible_reason"] == "not_at_wall"

    plan_facts = env.control._plan_facts("claude", om.get_account(env.key), row)
    assert plan_facts["reset_credit_count"] == 2
    sec = usage_sections._claude_reset(raw)
    assert sec is not None
    assert sec["items"][0]["remaining"] == 2
    assert sec["items"][0]["note"] == "Fable 卡 ×1 · 全量卡 ×1"
    assert sec["items"][0]["resets_at"] is None
    assert sec["items"][1]["note"] == "not_at_wall"
