from __future__ import annotations

import asyncio
import copy
import json
import threading
import time
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace

import httpx
import pytest

from ._isolation import isolate

isolate()

from src import config, cooldown, model_metadata, notifier, oauth_manager, state_db  # noqa: E402
from src.channel import registry  # noqa: E402
from src.channel.compatibility import apply_reasoning_effort_capability  # noqa: E402
from src.channel.cursor_oauth_channel import CursorOAuthChannel  # noqa: E402
from src.cursor_bridge import agent_pb2  # noqa: E402
from src.cursor_bridge import catalog as cursor_catalog  # noqa: E402
from src.cursor_bridge import runtime as cursor_runtime  # noqa: E402
from src.cursor_bridge.models import CursorModel  # noqa: E402
from src.cursor_bridge.request_builder import build_run_request_bytes  # noqa: E402
from src.cursor_bridge.usage import (  # noqa: E402
    CursorPlanUsage,
    CursorSpendLimit,
    CursorUsage,
)
from src.oauth import cursor as cursor_provider  # noqa: E402
from src.openai.transform.guard import GuardError  # noqa: E402
from src.transform import cc_mimicry  # noqa: E402


def _catalog() -> dict:
    return cursor_catalog.build_catalog([
        CursorModel(
            id="claude-fable-5",
            name="Claude Fable 5",
            reasoning=True,
            context_window=300_000,
            context_window_max_mode=1_000_000,
            max_tokens=64_000,
            supports_images=True,
            supports_max_mode=True,
            supports_agent=True,
            legacy_slugs=(
                "claude-fable-5-low",
                "claude-fable-5-medium",
                "claude-fable-5-thinking-medium",
                "claude-fable-5-thinking-high",
                "claude-fable-5-thinking-xhigh",
                "claude-fable-5-thinking-max",
            ),
            default_on=True,
        ),
        CursorModel(
            id="composer-2.5",
            name="Composer 2.5",
            reasoning=True,
            context_window=200_000,
            max_tokens=64_000,
            supports_images=False,
            supports_max_mode=True,
            supports_agent=True,
            legacy_slugs=("composer-2.5-fast",),
            default_on=True,
        ),
        CursorModel(
            id="gpt-5.5",
            name="GPT-5.5",
            reasoning=True,
            context_window=272_000,
            max_tokens=64_000,
            supports_images=True,
            supports_max_mode=True,
            supports_agent=True,
            legacy_slugs=(
                "gpt-5.5-low",
                "gpt-5.5-medium",
                "gpt-5.5-extra-high-fast",
            ),
        ),
    ], fetched_at="2026-08-18T00:00:00Z")


def _account() -> dict:
    catalog = _catalog()
    return {
        "email": "cursor-test@local",
        "label": "Cursor Test",
        "provider": "cursor",
        "type": "cursor",
        "subject": "cursor-user-1",
        "sub": "cursor-user-1",
        "access_token": "test-access",
        "refresh_token": "test-refresh",
        "expired": "2099-01-01T00:00:00Z",
        "enabled": True,
        "disabled_reason": None,
        "models": [item["id"] for item in catalog["models"]],
        "cursor_model_catalog": catalog,
        "plan_type": "Ultra",
    }


def _install_account() -> dict:
    account = _account()
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [account],
        "oauth": {"mockMode": True},
    }))
    return account


def setup_function(_function):
    cursor_runtime.stop()
    state_db.init()
    cooldown.init()
    cooldown.clear_all()
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [],
        "oauth": {"mockMode": True},
        "modelBindings": {"defaults": {}, "scoped": {}},
        "modelMetadataOverrides": {"defaults": {}, "scoped": {}},
    }))




def test_cursor_variant_resolution_uses_real_native_slug_shapes():
    records = {item["id"]: item for item in _catalog()["models"]}
    assert cursor_catalog.resolve_variant(
        records["claude-fable-5"], reasoning_effort="medium", thinking=True,
    ) == "claude-fable-5-thinking-medium"
    assert cursor_catalog.resolve_variant(
        records["claude-fable-5"], reasoning_effort="low", thinking=False,
    ) == "claude-fable-5-low"
    assert cursor_catalog.resolve_variant(
        records["claude-fable-5"], reasoning_effort="xhigh", thinking=True,
    ) == "claude-fable-5-thinking-xhigh"
    assert cursor_catalog.resolve_variant(
        records["claude-fable-5"], reasoning_effort="max", thinking=True,
    ) == "claude-fable-5-thinking-max"
    assert cursor_catalog.resolve_variant(
        records["composer-2.5"], fast=True,
    ) == "composer-2.5-fast"
    assert cursor_catalog.resolve_variant(
        records["gpt-5.5"], reasoning_effort="xhigh", fast=True,
    ) == "gpt-5.5-extra-high-fast"


@pytest.mark.parametrize(
    ("slug", "effort", "thinking", "fast"),
    [
        ("fixture-model-thinking-max", "max", True, False),
        ("fixture-model-max-thinking", "max", True, False),
        ("fixture-model-fast-max", "max", False, True),
        ("fixture-model-max-fast", "max", False, True),
        ("fixture-model-fast-extra-high", "xhigh", False, True),
    ],
)
def test_cursor_variant_parser_preserves_reverse_and_fast_suffix_orders(
    slug, effort, thinking, fast,
):
    record = cursor_catalog.record_from_model(CursorModel(
        id="fixture-model",
        name="Fixture model",
        reasoning=True,
        context_window=200_000,
        max_tokens=32_000,
        supports_images=False,
        supports_max_mode=True,
        legacy_slugs=(slug,),
    ))
    assert record["variants"] == [{
        "id": slug,
        "effort": effort,
        "fast": fast,
        "thinking": thinking,
    }]
    assert cursor_catalog.resolve_variant(
        record,
        reasoning_effort=effort,
        thinking=thinking,
        fast=fast,
    ) == slug


def test_cursor_max_suffix_is_reasoning_effort_independent_from_max_context():
    record = next(item for item in _catalog()["models"] if item["id"] == "claude-fable-5")
    max_variant = next(item for item in record["variants"] if item["id"].endswith("-max"))
    metadata = cursor_catalog.metadata_from_record(record)

    assert max_variant["effort"] == "max"
    assert "max_mode" not in max_variant
    assert record["reasoning_efforts"] == ["low", "medium", "high", "xhigh", "max"]
    assert metadata["reasoningEfforts"] == ["low", "medium", "high", "xhigh", "max"]
    assert metadata["contextWindow"] == 300_000
    assert metadata["contextWindowMaxMode"] == 1_000_000

    # Persisted catalogs are repaired from legacy_slugs without a refresh.
    stale = copy.deepcopy(record)
    stale["reasoning_efforts"] = ["low", "medium", "high", "xhigh"]
    for variant in stale["variants"]:
        if variant["id"].endswith("-max"):
            variant["effort"] = None
            variant["max_mode"] = True
    corrected = cursor_catalog.catalog_records({"schema": 1, "models": [stale]})[0]
    corrected_max = next(item for item in corrected["variants"] if item["id"].endswith("-max"))
    assert corrected["reasoning_efforts"] == ["low", "medium", "high", "xhigh", "max"]
    assert corrected_max["effort"] == "max"
    assert "max_mode" not in corrected_max

    # A canonical base that itself contains "max" must not invent an effort.
    codex = cursor_catalog.record_from_model(CursorModel(
        id="gpt-5.1-codex-max",
        name="GPT-5.1 Codex Max",
        reasoning=True,
        context_window=200_000,
        max_tokens=32_000,
        supports_images=False,
        supports_max_mode=True,
        legacy_slugs=("gpt-5.1-codex-max-high",),
    ))
    assert codex["reasoning_efforts"] == ["high"]

    # Read-time repair must also remove a stale effort invented from the
    # canonical ``codex-max`` base in an already persisted catalog.
    stale_codex = copy.deepcopy(codex)
    stale_codex["reasoning_efforts"] = ["max", "high"]
    stale_codex["variants"] = [{
        "id": "gpt-5.1-codex-max-high",
        "effort": "max",
        "fast": False,
        "thinking": False,
    }]
    repaired_codex = cursor_catalog.catalog_records({
        "schema": 1,
        "models": [stale_codex],
    })[0]
    assert repaired_codex["reasoning_efforts"] == ["high"]
    assert repaired_codex["variants"] == [{
        "id": "gpt-5.1-codex-max-high",
        "effort": "high",
        "fast": False,
        "thinking": False,
    }]

    unknown = cursor_catalog.record_from_model(CursorModel(
        id="unknown-cursor-model",
        name="Unknown Cursor model",
        reasoning=True,
        context_window=200_000,
        max_tokens=32_000,
        supports_images=False,
        supports_max_mode=True,
        legacy_slugs=("unknown-cursor-model-max",),
    ))
    payload = {"reasoning_effort": "max"}
    assert apply_reasoning_effort_capability(
        payload, unknown["reasoning_efforts"], protocol="openai-chat",
    ) is False
    assert payload["reasoning_effort"] == "max"
    assert cursor_catalog.resolve_variant(
        unknown, reasoning_effort="max", thinking=True,
    ) == "unknown-cursor-model-max"


def test_cursor_fable_5_1_exposes_and_routes_real_max_effort():
    record = cursor_catalog.record_from_model(CursorModel(
        id="claude-fable-5-1",
        name="Claude Fable 5.1",
        reasoning=True,
        context_window=300_000,
        context_window_max_mode=1_000_000,
        max_tokens=64_000,
        supports_images=True,
        supports_max_mode=True,
        legacy_slugs=(
            "claude-fable-5-1-low",
            "claude-fable-5-1-medium",
            "claude-fable-5-1-high",
            "claude-fable-5-1-xhigh",
            "claude-fable-5-1-max",
            "claude-fable-5-1-thinking-low",
            "claude-fable-5-1-thinking-medium",
            "claude-fable-5-1-thinking-high",
            "claude-fable-5-1-thinking-xhigh",
            "claude-fable-5-1-thinking-max",
        ),
    ))
    assert record["reasoning_efforts"] == ["low", "medium", "high", "xhigh", "max"]
    assert cursor_catalog.resolve_variant(
        record, reasoning_effort="max", thinking=False,
    ) == "claude-fable-5-1-max"
    assert cursor_catalog.resolve_variant(
        record, reasoning_effort="max", thinking=True,
    ) == "claude-fable-5-1-thinking-max"
    metadata = cursor_catalog.metadata_from_record(record)
    assert metadata["contextWindow"] == 300_000
    assert metadata["contextWindowMaxMode"] == 1_000_000
    assert metadata["vision"] is False
    assert metadata["supportsImages"] is False
    assert metadata["cursorUpstreamVision"] is True


def test_cursor_models_dev_binding_keeps_cursor_transport_metadata_authoritative():
    account = _install_account()
    scope = "oauth:cursor:cursor-user-1"
    native = model_metadata.resolve_binding(
        "claude-fable-5",
        scope_key=scope,
        outbound_model="claude-fable-5-thinking-medium",
    )
    assert native is not None and native.authority == "account-upstream"
    assert native.metadata["vision"] is False
    assert native.metadata["supportsImages"] is False
    assert native.metadata["cursorUpstreamVision"] is True
    account_record = next(
        item for item in oauth_manager.account_model_records(account)
        if item["id"] == "claude-fable-5"
    )
    assert account_record["supportsImages"] is False
    assert account_record["cursorUpstreamVision"] is True

    config.update(lambda cfg: cfg.update(modelBindings={
        "defaults": {},
        "scoped": {scope: {"claude-fable-5": {
            "target": "302ai/chatgpt-4o-latest", "source": "manual",
            "outboundModel": "claude-fable-5",
        }}},
    }))
    binding = model_metadata.resolve_binding(
        "claude-fable-5",
        scope_key=scope,
        outbound_model="claude-fable-5-thinking-medium",
    )
    assert binding is not None
    assert binding.authority == "models.dev" and binding.scope_key == scope
    assert binding.target == "302ai/chatgpt-4o-latest"
    assert binding.metadata["contextWindow"] == 300_000
    assert binding.metadata["contextWindowMaxMode"] == 1_000_000
    assert binding.metadata["maxOutputTokens"] == 64_000
    assert binding.metadata["vision"] is False
    assert binding.metadata["supportsImages"] is False
    assert binding.metadata["cursorUpstreamVision"] is True
    assert binding.metadata["reasoningEfforts"] == ["low", "medium", "high", "xhigh", "max"]
    assert "claude-fable-5-thinking-medium" in binding.metadata["variants"]
    assert model_metadata.context_window(
        "claude-fable-5", scope_key=scope,
        outbound_model="claude-fable-5-thinking-medium", use_max_context=True,
    ) == 1_000_000

    result = model_metadata.auto_sync_metadata([
        model_metadata.ModelInventoryItem(
            scope, "oauth", account["label"], "claude-fable-5", "claude-fable-5",
        ),
    ])
    assert result["created"] == []
    assert result["updated"] == []
    assert result["unmatched"] == []


@pytest.mark.parametrize("catalog_state", ["empty", "missing-record"])
def test_cursor_missing_native_record_fails_closed_despite_legacy_model_and_binding(
    catalog_state,
):
    account = _account()
    if catalog_state == "empty":
        account["cursor_model_catalog"] = {}
        expected_models = []
    else:
        account["cursor_model_catalog"]["models"] = [
            item for item in account["cursor_model_catalog"]["models"]
            if item["id"] == "composer-2.5"
        ]
        expected_models = ["composer-2.5"]
    # Preserve the historical list to reproduce the dangerous mixed state.
    assert "claude-fable-5" in account["models"]
    scope = "oauth:cursor:cursor-user-1"
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [account],
        "modelBindings": {
            "defaults": {"claude-fable-5": {
                "target": "302ai/chatgpt-4o-latest",
                "source": "auto",
            }},
            "scoped": {},
        },
    }))
    saved = oauth_manager.get_account("cursor:cursor-user-1")

    selection = oauth_manager.account_model_selection(saved)
    assert selection["models"] == expected_models
    assert [item["id"] for item in selection["records"]] == expected_models
    assert CursorOAuthChannel(saved).list_client_models() == expected_models
    assert model_metadata.resolve_binding(
        "claude-fable-5",
        scope_key=scope,
        outbound_model="claude-fable-5",
    ) is None
    assert model_metadata.get_metadata(
        "claude-fable-5",
        scope_key=scope,
        outbound_model="claude-fable-5",
    ) == {}


def test_cursor_channel_maps_chat_and_anthropic_controls(monkeypatch):
    account = _install_account()

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    channel = CursorOAuthChannel(account)

    chat_req = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "hello"}],
            "reasoning_effort": "medium",
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="chat",
    ))
    chat_body = json.loads(chat_req.body)
    assert chat_body["model"] == "claude-fable-5-thinking-medium"
    assert chat_req.translator_ctx["cursor_client_model"] == "claude-fable-5"
    assert chat_req.translator_ctx["cursor_actual_model"] == "claude-fable-5-thinking-medium"
    assert chat_req.headers[cursor_runtime._ACCOUNT_HEADER] == "cursor:cursor-user-1"

    fast_req = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "hello"}],
            "service_tier": "priority",
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="chat",
    ))
    assert json.loads(fast_req.body)["model"] == "claude-fable-5-medium"

    anthropic_req = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "system": "You are helpful",
            "messages": [{"role": "user", "content": "hello"}],
            "max_tokens": 1024,
            "thinking": {"type": "enabled", "budget_tokens": 8000},
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="anthropic",
    ))
    anthropic_body = json.loads(anthropic_req.body)
    assert anthropic_body["reasoning_effort"] == "medium"
    assert anthropic_body["model"] == "claude-fable-5-thinking-medium"
    assert anthropic_req.translator_ctx["response_translator"] == "anthropic_to_chat"

    explicit_max_req = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "maximum"}],
            "thinking": {"type": "adaptive"},
            "output_config": {"effort": "max"},
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="anthropic",
    ))
    explicit_max_body = json.loads(explicit_max_req.body)
    assert explicit_max_body["reasoning_effort"] == "max"
    assert explicit_max_body["model"] == "claude-fable-5-thinking-max"
    assert explicit_max_req.translator_ctx["cursor_actual_model"] == "claude-fable-5-thinking-max"

    explicit_xhigh_req = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "extra high"}],
            "thinking": {"type": "enabled"},
            "output_config": {"effort": "xhigh"},
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="anthropic",
    ))
    explicit_xhigh_body = json.loads(explicit_xhigh_req.body)
    assert explicit_xhigh_body["reasoning_effort"] == "xhigh"
    assert explicit_xhigh_body["model"] == "claude-fable-5-thinking-xhigh"

    responses_req = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "instructions": "Be concise",
            "input": "hello",
            "reasoning": {"effort": "medium"},
            "stream": False,
        },
        "claude-fable-5",
        ingress_protocol="responses",
    ))
    responses_body = json.loads(responses_req.body)
    assert responses_body["model"] == "claude-fable-5-thinking-medium"
    assert responses_req.translator_ctx["response_translator"] == "responses_to_chat"


def _cursor_effort_request(ingress: str, model: str, effort: str | None = None) -> dict:
    body = {"model": model, "stream": True}
    if ingress == "responses":
        body.update({"input": "hello", "max_output_tokens": 128})
        if effort is not None:
            body["reasoning"] = {"effort": effort}
    else:
        body.update({"messages": [{"role": "user", "content": "hello"}], "max_tokens": 128})
        if effort is not None:
            if ingress == "anthropic":
                body["output_config"] = {"effort": effort}
            else:
                body["reasoning_effort"] = effort
    return body


@pytest.mark.parametrize("ingress", ["chat", "responses", "anthropic"])
@pytest.mark.parametrize("thinking_only", [False, True])
def test_cursor_claude_default_matches_explicit_high(monkeypatch, ingress, thinking_only):
    account = _install_account()
    model = "claude-fable-5"
    expected = "claude-fable-5-thinking-high"
    if thinking_only:
        model = "claude-haiku-4-5"
        expected = "claude-4.5-haiku-thinking"
        record = copy.deepcopy(account["cursor_model_catalog"]["models"][0])
        record.update({
            "id": model,
            "legacy_slugs": ["claude-4.5-haiku", expected],
        })
        account["cursor_model_catalog"]["models"].append(record)
        account["models"].append(model)

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    channel = CursorOAuthChannel(account)
    source = _cursor_effort_request(ingress, model)
    original = copy.deepcopy(source)
    default_req = asyncio.run(channel.build_upstream_request(source, model, ingress_protocol=ingress))
    explicit_req = asyncio.run(channel.build_upstream_request(
        _cursor_effort_request(ingress, model, "high"), model, ingress_protocol=ingress,
    ))
    default_body = json.loads(default_req.body)
    assert source == original
    assert default_body == json.loads(explicit_req.body)
    assert default_body["model"] == expected
    assert default_body["reasoning_effort"] == "high"
    assert default_req.translator_ctx["cursor_client_model"] == model
    assert default_req.translator_ctx["cursor_actual_model"] == expected
    assert expected in channel.cursor_metadata(model)["variants"]
    if thinking_only:
        assert "defaultReasoningEffort" not in channel.cursor_metadata(model)
        assert channel.cursor_metadata(model)["reasoningEfforts"] == []


@pytest.mark.parametrize("ingress", ["chat", "responses", "anthropic"])
@pytest.mark.parametrize("effort", ["low", "medium", "high", "xhigh", "max"])
def test_cursor_claude_default_preserves_explicit_effort(monkeypatch, ingress, effort):
    account = _install_account()

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    request = asyncio.run(CursorOAuthChannel(account).build_upstream_request(
        _cursor_effort_request(ingress, "claude-fable-5", effort),
        "claude-fable-5", ingress_protocol=ingress,
    ))
    body = json.loads(request.body)
    expected = "claude-fable-5-low" if effort == "low" else f"claude-fable-5-thinking-{effort}"
    assert body["reasoning_effort"] == effort
    assert body["model"] == expected


@pytest.mark.parametrize(
    ("ingress", "controls", "expected"),
    [
        ("chat", {"reasoning_effort": "none"}, "claude-fable-5-low"),
        ("responses", {"reasoning": {"effort": "minimal"}}, "claude-fable-5-low"),
        ("chat", {"service_tier": "priority"}, "claude-fable-5-medium"),
        ("responses", {"_parrot_wants_fast_mode": True}, "claude-fable-5-medium"),
        ("anthropic", {"thinking": {"type": "disabled"}}, "claude-fable-5-medium"),
        ("anthropic", {"thinking": {"type": "enabled", "budget_tokens": 8000}}, "claude-fable-5-thinking-medium"),
    ],
)
def test_cursor_claude_default_preserves_thinking_and_fast(monkeypatch, ingress, controls, expected):
    account = _install_account()

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    source = _cursor_effort_request(ingress, "claude-fable-5")
    source.update(controls)
    request = asyncio.run(CursorOAuthChannel(account).build_upstream_request(
        source, "claude-fable-5", ingress_protocol=ingress,
    ))
    assert json.loads(request.body)["model"] == expected


@pytest.mark.parametrize("ingress", ["chat", "responses", "anthropic"])
@pytest.mark.parametrize("model", ["composer-2.5", "gpt-5.5"])
def test_cursor_claude_default_does_not_change_other_models(monkeypatch, ingress, model):
    account = _install_account()

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    request = asyncio.run(CursorOAuthChannel(account).build_upstream_request(
        _cursor_effort_request(ingress, model), model, ingress_protocol=ingress,
    ))
    body = json.loads(request.body)
    assert body["model"] == model
    assert "reasoning_effort" not in body


@pytest.mark.parametrize(
    ("model", "expected"),
    [("claude-fable-5", "high"), ("composer-2.5", None), ("gpt-5.5", "medium")],
)
def test_cursor_claude_default_metadata_matches_channel_policy(model, expected):
    channel = CursorOAuthChannel(_install_account())
    assert channel.cursor_metadata(model).get("defaultReasoningEffort") == expected


def test_cursor_channel_does_not_claim_image_transport():
    from src.protocols.matrix import capabilities_for_channel

    channel = CursorOAuthChannel(_install_account())
    caps = capabilities_for_channel(channel)
    assert caps.supports_images is False
    assert channel.cursor_metadata("claude-fable-5")["vision"] is False


def test_cursor_build_request_rejects_image_blocks(monkeypatch):
    account = _install_account()

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    channel = CursorOAuthChannel(account)

    with pytest.raises(GuardError) as exc:
        asyncio.run(channel.build_upstream_request(
            {
                "model": "claude-fable-5",
                "messages": [{"role": "user", "content": [
                    {"type": "text", "text": "what is this"},
                    {"type": "image_url", "image_url": {"url": "https://example.com/a.png"}},
                ]}],
            },
            "claude-fable-5",
            ingress_protocol="chat",
        ))
    assert exc.value.scope == "candidate"
    assert exc.value.status == 400
    assert "image input is not available" in exc.value.message


def test_cursor_usage_normalization_uses_cents_not_reported_total_percent():
    raw = CursorUsage(
        plan_name="Ultra",
        subscription_status="active",
        billing_cycle_end="1789574199000",
        plan_usage=CursorPlanUsage(
            total_spend_cents=572,
            remaining_cents=39_428,
            limit_cents=40_000,
            auto_percent_used=0.281,
            api_percent_used=0.02,
            total_percent_used=0.2288,
        ),
        spend_limit=CursorSpendLimit(
            individual_limit_cents=1000,
            individual_remaining_cents=1000,
            limit_type="user",
        ),
        auto_bucket_models=("composer-2.5",),
    )
    usage = cursor_provider.normalize_usage(raw)
    cursor = usage["cursor"]
    assert round(cursor["total_utilization"], 4) == 1.43
    assert cursor["reported_total_percent_used"] == 0.2288
    assert cursor["billing_cycle_end"] == "2026-09-16T15:56:39Z"
    assert cursor["auto_bucket_models"] == ["composer-2.5"]


def test_cursor_quota_cools_only_affected_pool_and_recovers():
    account = _install_account()
    state_db.init()
    cooldown.init()
    account_key = "cursor:cursor-user-1"
    reset = (datetime.now(timezone.utc) + timedelta(days=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
    usage = {
        "cursor": {
            "auto_percent_used": 96.0,
            "api_percent_used": 20.0,
            "billing_cycle_end": reset,
            "auto_bucket_models": ["composer-2.5"],
        },
        "openai": {"thirty_day": {"utilization": 30.0, "resets_at": reset}},
    }
    result = oauth_manager.evaluate_and_toggle_by_usage(account_key, usage, threshold=95)
    channel_key = f"oauth:{account_key}"
    assert result["action"] == "cursor_pool_cooldown"
    assert cooldown.is_blocked(channel_key, "composer-2.5")
    assert not cooldown.is_blocked(channel_key, "claude-fable-5")
    assert oauth_manager.get_account(account_key)["enabled"] is True

    usage["cursor"]["auto_percent_used"] = 10.0
    recovered = oauth_manager.evaluate_and_toggle_by_usage(account_key, usage, threshold=95, fresh=True)
    assert recovered["action"] == "cursor_pool_recovered"
    assert not cooldown.is_blocked(channel_key, "composer-2.5")


def test_cursor_web_profile_uses_synthesized_workos_cookie(monkeypatch):
    config.update(lambda cfg: cfg.setdefault("oauth", {}).__setitem__("mockMode", False))
    token = cursor_provider._mock_jwt("auth0|user_profile", int(time.time() * 1000) + 3600_000)

    def handler(request: httpx.Request) -> httpx.Response:
        assert str(request.url) == "https://cursor.com/api/auth/me"
        assert request.headers["cookie"] == (
            f"WorkosCursorSessionToken=user_profile%3A%3A{token}"
        )
        return httpx.Response(200, json={
            "id": "user_profile",
            "sub": "auth0|user_profile",
            "email": "real-cursor@example.com",
            "email_verified": True,
            "name": "Cursor User",
        })

    transport = httpx.MockTransport(handler)
    monkeypatch.setattr(
        cursor_provider,
        "_http_client",
        lambda **_kwargs: httpx.Client(transport=transport),
    )
    profile = cursor_provider.fetch_profile_sync(token, account_key="cursor:auth0|user_profile")
    assert profile == {
        "id": "user_profile",
        "sub": "auth0|user_profile",
        "email": "real-cursor@example.com",
        "name": "Cursor User",
        "email_verified": True,
    }


@pytest.mark.parametrize("entry_point", ["sync", "compat_async"])
def test_cursor_model_refresh_updates_real_profile_without_changing_subject(monkeypatch, entry_point):
    _install_account()
    monkeypatch.setattr(cursor_provider, "fetch_model_catalog_sync", lambda _token: _catalog())
    monkeypatch.setattr(cursor_provider, "fetch_profile_sync", lambda *_args, **_kwargs: {
        "id": "cursor-web-user-1",
        "sub": "cursor-user-1",
        "email": "real-cursor@example.com",
        "name": "Cursor User",
        "email_verified": True,
    })

    if entry_point == "compat_async":
        monkeypatch.setattr(oauth_manager, "mock_mode_enabled", lambda: False)
        result = asyncio.run(oauth_manager.refresh_cursor_models(
            "cursor:cursor-user-1", force=True, min_interval_seconds=0,
        ))
    else:
        result = oauth_manager.refresh_cursor_models_sync(
            "cursor:cursor-user-1", force=True, min_interval_seconds=0,
        )
    account = oauth_manager.get_account("cursor:cursor-user-1")
    assert result["action"] == "updated", result
    assert result["profile_updated"] is True
    assert account["subject"] == "cursor-user-1"
    assert account["email"] == "real-cursor@example.com"
    assert account["label"] == "real-cursor@example.com"
    assert account["cursor_profile_name"] == "Cursor User"
    assert account["cursor_profile_id"] == "cursor-web-user-1"
    assert account["cursor_email_verified"] is True


def test_cursor_profile_refresh_survives_model_catalog_timeout(monkeypatch):
    _install_account()

    def model_timeout(_token):
        raise TimeoutError("AvailableModels timed out")

    monkeypatch.setattr(cursor_provider, "fetch_model_catalog_sync", model_timeout)
    monkeypatch.setattr(cursor_provider, "fetch_profile_sync", lambda *_args, **_kwargs: {
        "id": "cursor-web-user-1",
        "sub": "cursor-user-1",
        "email": "real-cursor@example.com",
        "name": "Cursor User",
        "email_verified": True,
    })

    result = oauth_manager.refresh_cursor_models_sync(
        "cursor:cursor-user-1", force=True, min_interval_seconds=0,
    )
    account = oauth_manager.get_account("cursor:cursor-user-1")
    assert result["action"] == "profile_updated"
    assert result["model_error"] == "TimeoutError"
    assert account["models"] == ["claude-fable-5", "composer-2.5", "gpt-5.5"]
    assert account["email"] == "real-cursor@example.com"
    assert account["cursor_profile_name"] == "Cursor User"


def test_cursor_relogin_profile_failure_preserves_verified_display_identity():
    account = _account()
    account.update({
        "email": "real-cursor@example.com",
        "label": "real-cursor@example.com",
        "cursor_profile_name": "Cursor User",
        "cursor_profile_id": "cursor-web-user-1",
        "cursor_email_verified": True,
    })
    oauth_manager.add_account(account)

    fallback = _account()
    oauth_manager.add_account(fallback)
    saved = oauth_manager.get_account("cursor:cursor-user-1")
    assert saved["email"] == "real-cursor@example.com"
    assert saved["label"] == "real-cursor@example.com"
    assert saved["cursor_profile_id"] == "cursor-web-user-1"














def test_cursor_max_context_default_persists_and_survives_relogin():
    oauth_manager.add_account(_account())
    account_key = "cursor:cursor-user-1"
    # Every account model with a distinct Max Context tier defaults on.
    assert oauth_manager.cursor_max_context_default(account_key, "claude-fable-5")

    assert oauth_manager.set_cursor_max_context_default(
        account_key, "claude-fable-5", False,
    ) is False
    assert not oauth_manager.cursor_max_context_default(account_key, "claude-fable-5")
    assert oauth_manager.cursor_max_context_disabled_models(account_key) == {
        "claude-fable-5",
    }
    with pytest.raises(ValueError, match="no separate Max Context"):
        oauth_manager.set_cursor_max_context_default(account_key, "composer-2.5", True)

    # Re-login payload omits local UI preferences; the disabled exception survives.
    oauth_manager.add_account(_account())
    assert not oauth_manager.cursor_max_context_default(account_key, "claude-fable-5")
    assert oauth_manager.set_cursor_max_context_default(
        account_key, "claude-fable-5", True,
    ) is True
    assert oauth_manager.cursor_max_context_default(account_key, "claude-fable-5")
    assert oauth_manager.cursor_max_context_disabled_models(account_key) == set()


def test_cursor_max_context_tri_state_applies_to_all_three_ingress(monkeypatch):
    account = _account()
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [account],
        "oauth": {"mockMode": True},
    }))

    async def valid_token(_account_key):
        return account["access_token"]

    monkeypatch.setattr(oauth_manager, "ensure_valid_token", valid_token)
    channel = CursorOAuthChannel(account)
    cases = (
        ("chat", {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "hello"}],
            "stream": True,
        }),
        ("responses", {
            "model": "claude-fable-5",
            "input": "hello",
            "stream": True,
        }),
        ("anthropic", {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "hello"}],
            "max_tokens": 128,
            "stream": True,
        }),
    )
    for ingress, body in cases:
        request = asyncio.run(channel.build_upstream_request(
            body, "claude-fable-5", ingress_protocol=ingress,
        ))
        assert json.loads(request.body)["cursor_long_context"] is True
        assert request.translator_ctx["cursor_long_context"] is True

    explicit_off = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "messages": [{"role": "user", "content": "hello"}],
            cc_mimicry.PARROT_WANTS_CONTEXT_1M_KEY: False,
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="chat",
    ))
    assert "cursor_long_context" not in json.loads(explicit_off.body)
    assert explicit_off.translator_ctx["cursor_long_context"] is False

    explicit_on = asyncio.run(channel.build_upstream_request(
        {
            "model": "claude-fable-5",
            "input": "hello",
            cc_mimicry.PARROT_WANTS_CONTEXT_1M_KEY: True,
            "stream": True,
        },
        "claude-fable-5",
        ingress_protocol="responses",
    ))
    assert json.loads(explicit_on.body)["cursor_long_context"] is True

    with pytest.raises(GuardError, match="does not expose a separate Max Context tier"):
        asyncio.run(channel.build_upstream_request(
            {
                "model": "composer-2.5",
                "messages": [{"role": "user", "content": "hello"}],
                cc_mimicry.PARROT_WANTS_CONTEXT_1M_KEY: True,
                "stream": True,
            },
            "composer-2.5",
            ingress_protocol="chat",
        ))


def test_cursor_long_context_reaches_requested_model_protobuf():
    raw = build_run_request_bytes(
        model_id="claude-fable-5-thinking-high",
        system_prompt="",
        user_text="hello",
        turns=[],
        conversation_id="conv-max-context",
        checkpoint=None,
        mcp_tools=[],
        long_context=True,
    )
    message = agent_pb2.AgentClientMessage()
    message.ParseFromString(raw)
    requested = message.run_request.requested_model
    assert requested.model_id == "claude-fable-5-thinking-high"
    assert requested.max_mode is True
    assert message.run_request.model_details.max_mode is True
    assert [(item.id, item.value) for item in requested.parameters] == [
        ("long_context", "true"),
    ]


def test_cursor_builder_keeps_max_context_independent_from_max_effort():
    effort_only = build_run_request_bytes(
        model_id="claude-fable-5-thinking-max",
        system_prompt="",
        user_text="hello",
        turns=[],
        conversation_id="conv-max-effort",
        checkpoint=None,
        mcp_tools=[],
        long_context=False,
    )
    message = agent_pb2.AgentClientMessage()
    message.ParseFromString(effort_only)
    run = message.run_request
    assert run.requested_model.model_id == "claude-fable-5-thinking-max"
    assert run.requested_model.max_mode is False
    assert run.model_details.max_mode is False
    assert list(run.requested_model.parameters) == []

    effort_and_context = build_run_request_bytes(
        model_id="claude-fable-5-thinking-max",
        system_prompt="",
        user_text="hello",
        turns=[],
        conversation_id="conv-max-effort-and-context",
        checkpoint=None,
        mcp_tools=[],
        long_context=True,
    )
    message.ParseFromString(effort_and_context)
    run = message.run_request
    assert run.requested_model.model_id == "claude-fable-5-thinking-max"
    assert run.requested_model.max_mode is True
    assert run.model_details.max_mode is True
    assert [(item.id, item.value) for item in run.requested_model.parameters] == [
        ("long_context", "true"),
    ]


def test_cursor_context_markers_and_openai_ingress_normalization():
    from src.openai import handler as openai_handler

    assert cc_mimicry.strip_context_1m_model_marker(
        "claude-fable-5~1000000"
    ) == "claude-fable-5"
    assert cc_mimicry.request_context_1m_override(
        {"model": "claude-fable-5~1000000"},
        original_model="claude-fable-5~1000000",
    ) is True
    assert cc_mimicry.request_context_1m_override(
        {"model": "claude-fable-5", "long_context": False},
        original_model="claude-fable-5",
    ) is False
    assert cc_mimicry.request_context_1m_override(
        {"model": "claude-fable-5"},
        original_model="claude-fable-5",
    ) is None

    for ingress_line in ("openai-chat", "openai-responses"):
        body = {"model": "claude-fable-5~1000000"}
        assert openai_handler._normalize_model_context_controls(
            body, ingress_line,
        ) == "claude-fable-5"
        assert body["model"] == "claude-fable-5"
        assert body[cc_mimicry.PARROT_WANTS_CONTEXT_1M_KEY] is True

        disabled = {"model": "claude-fable-5", "long_context": False}
        openai_handler._normalize_model_context_controls(disabled, ingress_line)
        assert disabled[cc_mimicry.PARROT_WANTS_CONTEXT_1M_KEY] is False


def test_cursor_max_context_metadata_and_request_budget_use_one_million():

    account = _install_account()
    scope = "oauth:cursor:cursor-user-1"
    normal_limit = model_metadata.safe_prompt_limit(
        "claude-fable-5", scope_key=scope, outbound_model="claude-fable-5",
    )
    max_limit = model_metadata.safe_prompt_limit(
        "claude-fable-5",
        scope_key=scope,
        outbound_model="claude-fable-5",
        use_max_context=True,
    )
    # Hard input fit only subtracts the explicit safety buffer. Output maxima
    # are independent; the descriptive 80% compact trigger is not a fit cap.
    assert normal_limit == 280_000
    assert max_limit == 980_000
    assert model_metadata.context_window(
        "claude-fable-5",
        scope_key=scope,
        outbound_model="claude-fable-5",
        use_max_context=True,
    ) == 1_000_000

    channel = CursorOAuthChannel(account)
    base = {
        "model": "claude-fable-5",
        "_client_visible_model": "claude-fable-5",
        "messages": [{"role": "user", "content": "large prompt"}],
    }
    # Ordinary request budgets have no compaction reserve; safe_prompt_limit
    # above is the separate planning value with its 20k buffer.
    for wants_max, expected in ((False, 300_000), (True, 1_000_000)):
        body = {**base, cc_mimicry.PARROT_WANTS_CONTEXT_1M_KEY: wants_max}
        budget = model_metadata.effective_request_budget(
            "claude-fable-5", scope_key=scope, outbound_model="claude-fable-5",
            request_shape=body, use_max_context=channel.uses_max_context(body, "claude-fable-5"),
        )
        assert budget.effective_input_budget == expected


def test_cursor_output_is_clamped_without_estimated_input_rejection(monkeypatch):
    """Output caps remain enforced independently of advisory input estimates."""
    from src import failover, token_counter

    account = _install_account()
    channel = CursorOAuthChannel(account)
    body = {
        "model": "claude-fable-5",
        "_client_visible_model": "claude-fable-5",
        "max_tokens": 128_000,
        "messages": [{"role": "user", "content": "small prompt"}],
    }
    monkeypatch.setattr(token_counter, "count_request_tokens", lambda *_a, **_kw: 1_000_001)
    clamped = failover._candidate_budget_body(channel, "claude-fable-5", body)
    assert clamped["max_tokens"] == 64_000
    assert body["max_tokens"] == 128_000
    budget = failover._validate_wire_payload_budget(channel, "claude-fable-5", body, clamped, None)
    assert budget is not None and budget.output_within_limit


def test_cursor_compact_trigger_override_may_target_max_context_tier():
    """One stored trigger serves both tiers: it may be set up to the Max
    Context window; a normal-mode request that cannot hold it falls back to
    the normal-tier default instead of compacting only at the hard limit."""
    _install_account()
    scope = "oauth:cursor:cursor-user-1"
    kwargs = {"scope_key": scope, "outbound_model": "claude-fable-5"}
    normal_default = model_metadata.compact_trigger_tokens("claude-fable-5", **kwargs)
    assert normal_default == 188_800  # (300k - 64k) * 0.8, Cursor catalog default

    model_metadata.patch_override_fields(
        "claude-fable-5", set_fields={"compactTriggerTokens": 850_000}, **kwargs,
    )
    effective = model_metadata.get_metadata("claude-fable-5", **kwargs)
    assert effective["contextWindow"] == 300_000
    assert effective["contextWindowMaxMode"] == 1_000_000
    assert effective["compactTriggerTokens"] == 850_000
    binding = model_metadata.resolve_binding("claude-fable-5", **kwargs)
    assert "compactTriggerTokens" not in binding.constrained_by
    normal = model_metadata.effective_request_budget("claude-fable-5", **kwargs)
    assert normal.effective_input_budget == 300_000
    assert normal.compact_trigger_tokens == normal_default
    maximum = model_metadata.effective_request_budget(
        "claude-fable-5", use_max_context=True, **kwargs,
    )
    assert maximum.context_window == 1_000_000
    assert maximum.compact_trigger_tokens == 850_000

    # A trigger that fits the normal tier applies to both tiers unchanged.
    model_metadata.patch_override_fields(
        "claude-fable-5", set_fields={"compactTriggerTokens": 250_000}, **kwargs,
    )
    assert model_metadata.compact_trigger_tokens("claude-fable-5", **kwargs) == 250_000
    assert model_metadata.compact_trigger_tokens(
        "claude-fable-5", use_max_context=True, **kwargs,
    ) == 250_000
    model_metadata.patch_override_fields(
        "claude-fable-5", set_fields={"compactTriggerTokens": 850_000}, **kwargs,
    )

    with pytest.raises(ValueError, match="effectiveInputBudget"):
        model_metadata.patch_override_fields(
            "claude-fable-5", set_fields={"compactTriggerTokens": 1_000_001}, **kwargs,
        )
    # An explicit input cap is still the trigger ceiling for both tiers.
    with pytest.raises(ValueError, match="effectiveInputBudget"):
        model_metadata.patch_override_fields(
            "claude-fable-5",
            set_fields={"maxInputTokens": 300_000, "compactTriggerTokens": 300_001},
            **kwargs,
        )
    # An operator contextWindow caps the Max tier; a trigger patched alongside
    # it is validated against that cap, not the uncapped native Max value.
    with pytest.raises(ValueError, match="effectiveInputBudget"):
        model_metadata.patch_override_fields(
            "claude-fable-5",
            set_fields={"contextWindow": 500_000, "compactTriggerTokens": 850_000},
            **kwargs,
        )
    model_metadata.patch_override_fields(
        "claude-fable-5",
        set_fields={"contextWindow": 500_000, "compactTriggerTokens": 400_000},
        **kwargs,
    )
    capped = model_metadata.effective_request_budget(
        "claude-fable-5", use_max_context=True, **kwargs,
    )
    assert capped.context_window == 500_000 and capped.compact_trigger_tokens == 400_000


def test_cursor_context_window_equal_to_max_tier_is_rejected_as_no_op():
    """contextWindow is the normal tier and can only be lowered; storing the
    Max Context size there is silently clamped back, which reads as a lost
    save. Reject it with an explanation instead."""
    _install_account()
    kwargs = {"scope_key": "oauth:cursor:cursor-user-1", "outbound_model": "claude-fable-5"}
    with pytest.raises(ValueError, match="no effect") as error:
        model_metadata.patch_override_fields(
            "claude-fable-5", set_fields={"contextWindow": 1_000_000}, **kwargs,
        )
    assert "native 300000" in str(error.value) and "between 300000 and 1000000" in str(error.value)
    with pytest.raises(ValueError, match="native ceiling 1000000"):
        model_metadata.patch_override_fields(
            "claude-fable-5", set_fields={"contextWindow": 1_000_001}, **kwargs,
        )
    # Between the tiers it caps Max Context; at/below normal it tightens normal.
    model_metadata.patch_override_fields(
        "claude-fable-5", set_fields={"contextWindow": 500_000}, **kwargs,
    )
    effective = model_metadata.get_metadata("claude-fable-5", **kwargs)
    assert effective["contextWindow"] == 300_000 and effective["contextWindowMaxMode"] == 500_000
    model_metadata.patch_override_fields(
        "claude-fable-5", set_fields={"contextWindow": 200_000}, **kwargs,
    )
    effective = model_metadata.get_metadata("claude-fable-5", **kwargs)
    assert effective["contextWindow"] == 200_000 and effective["contextWindowMaxMode"] == 200_000
    # A model without a distinct Max tier keeps the plain native-ceiling rule.
    model_metadata.patch_override_fields(
        "composer-2.5", set_fields={"contextWindow": 200_000},
        scope_key="oauth:cursor:cursor-user-1", outbound_model="composer-2.5",
    )


def test_cursor_drops_catalog_max_input_tokens_absent_from_account_catalog(monkeypatch):
    """A models.dev maxInputTokens (e.g. 922k for openai/gpt-5.5) must not leak
    into a Cursor binding: it would be clamped to the normal window and pin the
    Max Context budget there while the bridge actually sends 1M."""
    oauth_manager.add_account(_account())
    model = "claude-fable-5"
    scope = "oauth:cursor:cursor-user-1"
    kwargs = {"scope_key": scope, "outbound_model": model}
    config.update(lambda cfg: cfg.update(modelBindings={
        "defaults": {},
        "scoped": {scope: {model: {
            "target": "demo/leaky-input", "source": "manual", "outboundModel": model,
        }}},
    }))
    monkeypatch.setattr(
        model_metadata.model_pricing, "catalog_metadata",
        lambda target: (
            {"contextWindow": 400_000, "maxInputTokens": 922_000, "inputPricePer1M": 5}
            if target == "demo/leaky-input" else None
        ),
    )
    effective = model_metadata.get_metadata(model, **kwargs)
    assert "maxInputTokens" not in effective
    assert effective["contextWindow"] == 300_000 and effective["inputPricePer1M"] == 5
    binding = model_metadata.resolve_binding(model, **kwargs)
    assert "maxInputTokens" not in binding.constrained_by
    assert "maxInputTokens" not in binding.value_source
    normal = model_metadata.effective_request_budget(model, **kwargs)
    maximum = model_metadata.effective_request_budget(model, use_max_context=True, **kwargs)
    assert normal.effective_input_budget == 300_000 and normal.compact_trigger_tokens == 188_800
    assert maximum.effective_input_budget == 1_000_000 and maximum.compact_trigger_tokens == 748_800
    # An operator input cap is still honoured as an independent ceiling.
    model_metadata.patch_override_fields(model, set_fields={"maxInputTokens": 250_000}, **kwargs)
    tightened = model_metadata.effective_request_budget(model, use_max_context=True, **kwargs)
    assert tightened.max_input_tokens == tightened.effective_input_budget == 250_000








def test_cursor_disabled_models_filter_channel_and_survive_refresh_and_relogin(
    monkeypatch,
):
    oauth_manager.add_account(_account())
    account_key = "cursor:cursor-user-1"

    saved = oauth_manager.set_cursor_disabled_models(account_key, {"gpt-5.5"})
    assert saved == {"gpt-5.5"}
    assert oauth_manager.cursor_disabled_models(account_key) == {"gpt-5.5"}

    account = oauth_manager.get_account(account_key)
    channel = CursorOAuthChannel(account)
    assert "gpt-5.5" not in channel.list_client_models()
    assert channel.supports_model("gpt-5.5") is None
    assert channel.supports_model("claude-fable-5") == "claude-fable-5"
    with pytest.raises(GuardError, match="disabled or unavailable"):
        asyncio.run(channel.build_upstream_request(
            {"model": "gpt-5.5", "messages": [{"role": "user", "content": "hi"}]},
            "gpt-5.5",
            ingress_protocol="chat",
        ))

    # Normal model refresh and re-login payloads omit this local preference.
    monkeypatch.setattr(cursor_provider, "fetch_model_catalog_sync", lambda _token: _catalog())
    monkeypatch.setattr(cursor_provider, "fetch_profile_sync", lambda *_args, **_kwargs: {})
    refreshed = oauth_manager.refresh_cursor_models_sync(
        account_key, force=True, min_interval_seconds=0,
    )
    assert refreshed["action"] == "updated"
    assert oauth_manager.cursor_disabled_models(account_key) == {"gpt-5.5"}
    oauth_manager.add_account(_account())
    assert oauth_manager.cursor_disabled_models(account_key) == {"gpt-5.5"}
    with pytest.raises(ValueError, match="Cursor model not found"):
        oauth_manager.set_cursor_disabled_models(account_key, {"not-in-catalog"})

    all_models = set(oauth_manager.get_account(account_key)["models"])
    oauth_manager.set_cursor_disabled_models(account_key, all_models)
    assert CursorOAuthChannel(oauth_manager.get_account(account_key)).list_client_models() == []

    assert oauth_manager.set_cursor_disabled_models(account_key, set()) == set()
    assert CursorOAuthChannel(oauth_manager.get_account(account_key)).supports_model(
        "gpt-5.5"
    ) == "gpt-5.5"
