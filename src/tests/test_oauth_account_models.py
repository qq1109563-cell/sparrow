from __future__ import annotations

import copy
import time
from types import SimpleNamespace

import pytest

from src import config, cooldown, model_metadata, model_pricing, oauth_manager, oauth_model_discovery, state_db
from src.channel.antigravity_oauth_channel import AntigravityOAuthChannel
from src.channel.oauth_channel import OAuthChannel
from src.channel.openai_oauth_channel import OpenAIOAuthChannel
from src.channel.xai_oauth_channel import XAIOAuthChannel
from src.openai import codex_constants


class Response:
    def __init__(self, payload, status=200):
        self.payload, self.status_code = payload, status
    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")
    def json(self): return self.payload


def test_openai_codex_request_headers_url_and_parser(monkeypatch):
    seen = {}
    def get(url, **kwargs):
        seen.update(url=url, **kwargs)
        return Response({"models": [
            {
                "slug": "gpt-visible",
                "visibility": "list",
                "service_tiers": [
                    {"id": "priority", "name": "Fast", "description": "1.5x", "secret": "drop"},
                    {"id": "ultrafast", "name": "Ultrafast"},
                    {"id": "ultrafast", "name": "duplicate"},
                    {"id": "hyperspeed", "name": "Hyperspeed"},
                    {"name": "missing-id"},
                ],
                "minimal_client_version": "0.144.0",
                "additional_speed_tiers": ["fast"],
                "available_in_plans": ["plus", "pro"],  # not an entitlement signal; dropped
            },
            {"slug": "gpt-no-tiers", "visibility": "list", "service_tiers": []},
            {"slug": "gpt-hidden", "visibility": "hide"},
        ]})
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", get)
    result = oauth_model_discovery.discover_openai({
        "access_token": "tok", "workspace_id": "ws",
    })
    assert result.models == ["gpt-visible", "gpt-no-tiers", "gpt-hidden"]
    assert seen["url"] == "https://chatgpt.com/backend-api/codex/models?client_version=0.180.0"
    assert seen["headers"]["authorization"] == "Bearer tok"
    assert seen["headers"]["ChatGPT-Account-ID"] == "ws"
    assert seen["headers"]["originator"] == "codex_cli_rs"
    assert seen["headers"]["user-agent"].startswith("codex_cli_rs/0.180.0 ")
    assert result.catalog["models"] == [{
        "id": "gpt-visible",
        "serviceTiers": [
            {"id": "priority", "name": "Fast", "description": "1.5x"},
            {"id": "ultrafast", "name": "Ultrafast"},
            {"id": "hyperspeed", "name": "Hyperspeed"},
        ],
        "minimalClientVersion": "0.144.0",
        "additionalSpeedTiers": ["fast"],
    }, {
        "id": "gpt-no-tiers",
        "serviceTiers": [],
    }, {"id": "gpt-hidden", "visibility": "hide"}]


def test_openai_gpt6_astra_catalog_shape_is_normalized_without_stringifying_levels(
    monkeypatch,
):
    payload = {"models": [{
        "slug": "gpt-6-astra",
        "visibility": "list",
        "display_name": "GPT-6-Astra",
        "description": "Our most capable model for complex, demanding work.",
        "context_window": 272_000,
        "max_context_window": 872_000,
        "input_modalities": ["text", "image"],
        "support_verbosity": True,
        "supports_reasoning_summary_parameter": True,
        "default_verbosity": "low",
        "tool_mode": "code_mode_only",
        "shell_type": "unified_exec",
        "supports_search_tool": True,
        "multi_agent_version": "v2",
        "multi_agent_reasoning_effort": "xhigh",
        "use_responses_lite": True,
        "default_reasoning_level": "medium",
        "supported_reasoning_levels": [
            {"effort": "low", "description": "lighter"},
            {"effort": "medium", "description": "balanced"},
            {"effort": "high", "description": "deep"},
            {"effort": "xhigh", "description": "extra high"},
            {"effort": "max", "description": "maximum"},
            {"effort": "ultra", "description": "automatic delegation"},
        ],
        "minimal_client_version": "0.153.0",
        "service_tiers": [{"id": "priority", "name": "Fast"}],
    }, {
        "slug": "legacy-reasoning-shape",
        "visibility": "list",
        "supported_reasoning_levels": ["low", "high", "low"],
        "use_responses_lite": False,
        "support_verbosity": False,
        "supports_reasoning_summary_parameter": False,
        "supports_search_tool": False,
    }]}
    monkeypatch.setattr(
        oauth_model_discovery.network, "get_sync",
        lambda *args, **kwargs: Response(payload),
    )

    result = oauth_model_discovery.discover_openai({"access_token": "tok"})
    assert result.client_version == "0.180.0"
    assert result.models == ["gpt-6-astra", "legacy-reasoning-shape"]
    astra, legacy = result.catalog["models"]
    assert astra == {
        "id": "gpt-6-astra",
        "name": "GPT-6-Astra",
        "description": "Our most capable model for complex, demanding work.",
        "contextWindow": 272_000,
        "contextWindowMaxMode": 872_000,
        "inputModalities": ["text", "image"],
        "reasoningEfforts": ["low", "medium", "high", "xhigh", "max", "ultra"],
        "defaultReasoningEffort": "medium",
        "serviceTiers": [{"id": "priority", "name": "Fast"}],
        "minimalClientVersion": "0.153.0",
        "useResponsesLite": True,
        "supportVerbosity": True,
        "supportsReasoningSummaryParameter": True,
        "defaultVerbosity": "low",
        "toolMode": "code_mode_only",
        "shellType": "unified_exec",
        "supportsSearchTool": True,
        "multiAgentVersion": "v2",
        "multiAgentReasoningEffort": "xhigh",
    }
    assert legacy == {
        "id": "legacy-reasoning-shape",
        "reasoningEfforts": ["low", "high"],
        "useResponsesLite": False,
        "supportVerbosity": False,
        "supportsReasoningSummaryParameter": False,
        "supportsSearchTool": False,
    }
    assert "{'effort':" not in repr(result.catalog)


def test_codex_user_agent_and_model_cache_follow_current_runtime(monkeypatch):
    monkeypatch.setattr(codex_constants.platform, "system", lambda: "TestOS")
    monkeypatch.setattr(codex_constants.platform, "release", lambda: "9.1")
    monkeypatch.setattr(codex_constants.platform, "machine", lambda: "test-arch")
    monkeypatch.setenv("TERM_PROGRAM", "TestTerm")
    monkeypatch.setenv("TERM_PROGRAM_VERSION", "2.0")
    ua = codex_constants.codex_cli_user_agent()
    assert ua == "codex_cli_rs/0.180.0 (TestOS 9.1; test-arch) TestTerm/2.0"
    assert oauth_manager.OPENAI_MODEL_SYNC_SUCCESS_TTL_SECONDS == 300
    assert oauth_manager.OAUTH_MODEL_SYNC_SUCCESS_TTL_SECONDS == 21600


def test_openai_codex_profile_config_drives_catalog_query_and_ua(monkeypatch):
    seen = {}
    original = copy.deepcopy(config.get().get("openaiOAuth") or {})
    monkeypatch.setattr(
        oauth_model_discovery, "codex_cli_user_agent",
        lambda provider_cfg: "codex_cli_rs/0.153.4 (Runtime OS; arch) terminal",
    )
    try:
        config.update(lambda cfg: cfg.setdefault("openaiOAuth", {}).update({
            "codexProfileAutoUpdate": False,
            "codexCliVersion": "0.153.4",
            "codexProtocolProfile": "rust-v0.153.4",
        }))
        monkeypatch.setattr(
            oauth_model_discovery.network,
            "get_sync",
            lambda url, **kwargs: seen.update(url=url, **kwargs) or Response({
                "models": [{"slug": "gpt-future", "visibility": "list"}],
            }),
        )
        result = oauth_model_discovery.discover_openai({"access_token": "tok"})
        assert result.models == ["gpt-future"]
        assert seen["url"].endswith("?client_version=0.153.4")
        assert seen["headers"]["user-agent"] == (
            "codex_cli_rs/0.153.4 (Runtime OS; arch) terminal"
        )
    finally:
        config.update(lambda cfg: cfg.__setitem__("openaiOAuth", original))


def test_claude_headers_pagination_and_empty_error(monkeypatch):
    calls = []
    payloads = [
        {"data": [{"id": "claude-a", "display_name": "Claude A", "max_input_tokens": 200000, "max_tokens": 8192, "capabilities": {"supported": {"reasoning": True, "vision": True}, "effort_levels": ["low", "high"]}}], "has_more": True, "last_id": "p 1"},
        {"data": [{"id": "claude-b"}], "has_more": False},
    ]
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", lambda url, **kw: calls.append((url, kw)) or Response(payloads.pop(0)))
    result = oauth_model_discovery.discover_claude({"access_token": "tok"})
    assert result.models == ["claude-a", "claude-b"]
    assert "after_id=p%201" in calls[1][0]
    assert calls[0][1]["headers"]["anthropic-version"] == "2023-06-01"
    assert calls[0][1]["headers"]["anthropic-beta"] == "oauth-2025-04-20"
    assert result.catalog["models"][0] == {"id": "claude-a", "name": "Claude A", "contextWindow": 200000, "maxOutputTokens": 8192, "reasoning": True, "reasoningEfforts": ["low", "high"], "supportsImages": True}
    assert result.catalog["models"][1] == {"id": "claude-b"}
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", lambda *a, **k: Response({"data": [], "has_more": False}))
    with pytest.raises(ValueError, match="empty"):
        oauth_model_discovery.discover_claude({"access_token": "tok"})


@pytest.mark.parametrize("base_url", ["https://api.x.ai", "https://api.x.ai/v1"])
def test_xai_language_catalog_is_authoritative_and_models_only_enriches(monkeypatch, base_url):
    calls = []
    def get(url, **kwargs):
        calls.append(url)
        if url.endswith("language-models"):
            return Response({"data": [{"id": "text-a", "aliases": ["a"]}]})
        return Response({"data": [
            {"id": "text-a", "context_length": 131072},
            {"id": "must-not-be-added", "context_length": 1},
        ]})
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", get)
    result = oauth_model_discovery.discover_xai({"access_token": "tok", "base_url": base_url})
    assert calls == ["https://api.x.ai/v1/language-models", "https://api.x.ai/v1/models"]
    assert result.models == ["text-a"]
    assert result.catalog["models"] == [{"id": "text-a", "contextWindow": 131072, "aliases": ["a"]}]


def test_claude_pagination_uses_one_decreasing_total_budget(monkeypatch):
    timeouts = []
    payloads = [
        {"data": [{"id": "a"}], "has_more": True, "last_id": "a"},
        {"data": [{"id": "b"}], "has_more": False},
    ]

    def get(_url, **kwargs):
        timeouts.append(kwargs["timeout"])
        time.sleep(0.01)
        return Response(payloads.pop(0))

    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", get)
    result = oauth_model_discovery.discover_claude(
        {"access_token": "tok"}, timeout=0.1,
    )
    assert result.models == ["a", "b"]
    assert 0 < timeouts[1] < timeouts[0] <= 0.1


def test_xai_enrichment_budget_exhaustion_keeps_authoritative_success(monkeypatch):
    calls = []

    def get(url, **kwargs):
        calls.append((url, kwargs["timeout"]))
        if url.endswith("language-models"):
            time.sleep(0.02)
            return Response({"data": [{"id": "grok-text"}]})
        pytest.fail("enrichment must not start after the total budget is exhausted")

    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", get)
    result = oauth_model_discovery.discover_xai(
        {"access_token": "tok", "base_url": "https://api.x.ai"}, timeout=0.005,
    )
    assert result.models == ["grok-text"]
    assert result.catalog["models"] == [{"id": "grok-text"}]
    assert len(calls) == 1


def test_antigravity_merges_prod_and_daily_with_daily_metadata_precedence(monkeypatch):
    calls = []
    prod_url = "https://prod.example/base/v1internal:fetchAvailableModels"
    daily_url = "https://daily.example/base/v1internal:fetchAvailableModels"
    payloads = {
        prod_url: {"models": {
            "shared": {"displayName": "Prod Shared", "maxTokens": 100000},
            "prod-only": {"displayName": "Prod Only"},
        }},
        daily_url: {"models": {
            "shared": {"displayName": "Daily Shared", "maxTokens": 200000, "supportsThinking": True},
            "gemini-3.8-flash-low": {"displayName": "Gemini 3.8 Flash Low"},
            "gemini-3.8-flash-medium": {"displayName": "Gemini 3.8 Flash Medium"},
            "gemini-3.8-flash-high": {"displayName": "Gemini 3.8 Flash High"},
            "gemini-image": {},
            "explicit-image": {"capabilities": ["image"]},
            "chat_20706": {},
        }},
    }

    def post(url, **kwargs):
        calls.append((url, kwargs))
        return Response(payloads[url])

    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "request_sync", lambda method, url, **kw: post(url, **kw))
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "api_base_url", lambda: "https://prod.example/base/")
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "daily_api_base_url", lambda: "https://daily.example/base")
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "image_models", lambda: ["gemini-image"])
    assert not hasattr(oauth_model_discovery.antigravity_provider, "default_models")

    result = oauth_model_discovery.discover_antigravity(
        {"access_token": "tok", "project_id": "p", "request_base_url": "https://daily.example/base"}, timeout=0.2, proxy_channel="oauth:test",
    )

    assert result.models == [
        "shared", "gemini-3.8-flash-low",
        "gemini-3.8-flash-medium", "gemini-3.8-flash-high",
    ]
    assert "gemini-3.8-flash" not in result.models
    assert all(m["id"] != "prod-only" for m in result.catalog["models"])
    shared = dict(result.catalog["models"][0])
    assert shared.pop("antigravityAvailability") == "generation"
    sources = shared.pop("antigravitySources")
    assert [s["endpoint"] for s in sources] == ["daily"]
    assert [s["baseUrl"] for s in sources] == ["https://daily.example/base"]
    assert all(type(s["observedAt"]) is int for s in sources)
    assert shared == {
        "id": "shared", "name": "Daily Shared", "contextWindow": 200000,
        "reasoning": True, "supportsThinking": True,
    }
    assert [url for url, _kwargs in calls] == [daily_url]
    assert 0 < calls[0][1]["timeout"] <= 0.2
    for _url, kwargs in calls:
        assert kwargs["json"] == {"project": "p"}
        assert kwargs["headers"]["authorization"] == "Bearer tok"
        assert "accept" not in {k.lower() for k in kwargs["headers"]}
        assert kwargs["headers"]["accept-encoding"] == "gzip"
        assert kwargs["headers"]["content-type"] == "application/json"
        assert kwargs["headers"]["user-agent"]
        assert "x-goog-api-client" not in kwargs["headers"]
        assert kwargs["proxy_purpose"] == "oauth_antigravity"
        assert kwargs["proxy_channel"] == "oauth:test"


@pytest.mark.parametrize("active", ["daily", "prod"])
@pytest.mark.parametrize("failure_kind", ["ok", "http_error", "no_text_models"])
def test_antigravity_only_active_endpoint_success_can_update_models(
    monkeypatch, active, failure_kind,
):
    calls = []

    def post(method, url, **kwargs):
        calls.append((url, kwargs))
        if failure_kind == "http_error":
            return Response({}, 503)
        if failure_kind == "no_text_models":
            return Response({"models": {
                "gemini-image": {},
                "explicit-image": {"type": "image"},
            }})
        return Response({"models": {
            "gemini-text": {"supportedGenerationMethods": ["generateContent"]},
            # Real upstream records commonly omit generic modality metadata.
            "new-upstream-text": {"displayName": "New Upstream Text", "maxTokens": 1000000, "maxOutputTokens": 64000, "supportsThinking": True, "supportsImages": True, "tag": "preview"},
        }})

    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "request_sync", post)
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "api_base_url", lambda: "https://prod.example")
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "daily_api_base_url", lambda: "https://daily.example")
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "image_models", lambda: ["gemini-image"])

    base = "https://daily.example" if active == "daily" else "https://prod.example"
    account = {"access_token": "tok", "project_id": "p", "request_base_url": base}
    if failure_kind == "http_error":
        with pytest.raises((RuntimeError, ValueError)):
            oauth_model_discovery.discover_antigravity(account)
        assert [url for url, _ in calls] == [f"{base}/v1internal:fetchAvailableModels"]
        return
    if failure_kind == "no_text_models":
        result = oauth_model_discovery.discover_antigravity(account)
        assert result.models == []
        assert result.catalog["antigravityCatalogComplete"] is True
        assert [url for url, _ in calls] == [f"{base}/v1internal:fetchAvailableModels"]
        return
    result = oauth_model_discovery.discover_antigravity(account)

    assert result.models == ["gemini-text", "new-upstream-text"]
    record = dict(result.catalog["models"][1])
    assert record.pop("antigravityAvailability") == "generation"
    sources = record.pop("antigravitySources")
    assert len(sources) == 1
    assert sources[0]["endpoint"] == active
    assert record == {"id": "new-upstream-text", "name": "New Upstream Text", "tagline": "preview", "contextWindow": 1000000, "maxOutputTokens": 64000, "reasoning": True, "supportsThinking": True, "supportsImages": True}
    assert [url for url, _kwargs in calls] == [f"{base}/v1internal:fetchAvailableModels"]


@pytest.mark.parametrize("failure_kind", ["http_error", "no_text_models"])
def test_antigravity_distinguishes_empty_success_from_endpoint_failure(monkeypatch, failure_kind):
    calls = []

    def post(method, url, **kwargs):
        calls.append((url, kwargs))
        if failure_kind == "http_error":
            return Response({}, 503)
        return Response({"models": {
            "gemini-image": {},
            "explicit-image": {"capabilities": ["image"]},
            "chat_20706": {},
        }})

    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "request_sync", post)
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "api_base_url", lambda: "https://prod.example")
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "daily_api_base_url", lambda: "https://daily.example")
    monkeypatch.setattr(oauth_model_discovery.antigravity_provider, "image_models", lambda: ["gemini-image"])

    account = {"access_token": "tok", "project_id": "p", "request_base_url": "https://daily.example"}
    if failure_kind == "http_error":
        with pytest.raises((RuntimeError, ValueError), match="HTTP 503"):
            oauth_model_discovery.discover_antigravity(account)
    else:
        result = oauth_model_discovery.discover_antigravity(account)
        assert result.models == []
        assert result.catalog["antigravityCatalogComplete"] is True
    assert [url for url, _ in calls] == ["https://daily.example/v1internal:fetchAvailableModels"]


def test_cursor_adapter_delegates_existing_catalog(monkeypatch):
    monkeypatch.setattr(oauth_model_discovery.cursor_provider, "fetch_model_catalog_sync", lambda token: {"models": [{"id": "cursor-a"}]})
    result = oauth_model_discovery.discover_cursor({"access_token": "tok"})
    assert result.models == ["cursor-a"]


@pytest.mark.parametrize("provider", ["openai", "claude", "xai", "antigravity", "cursor"])
@pytest.mark.parametrize("failure", ["empty", "http_error", "timeout"])
def test_discovery_adapters_empty_error_and_timeout_policy(monkeypatch, provider, failure):
    if failure == "timeout":
        def response(*args, **kwargs): raise TimeoutError("mock timeout")
    elif failure == "http_error":
        def response(*args, **kwargs): return Response({}, 503)
    else:
        payload = {
            "openai": {"models": []},
            "claude": {"data": [], "has_more": False},
            "xai": {"data": []},
            "antigravity": {"models": {}},
            "cursor": {"models": []},
        }[provider]
        def response(*args, **kwargs): return Response(payload)
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", response)
    monkeypatch.setattr(oauth_model_discovery.network, "post_sync", response)
    if provider == "antigravity":
        from src.oauth import antigravity as ag_provider
        from src.transports import go_tls
        monkeypatch.setattr(ag_provider, "is_oauth_enabled", lambda cfg=None: True)
        monkeypatch.setattr(go_tls, "request_sync", lambda method, url, **kwargs: response(url, **kwargs))
    if provider == "cursor":
        if failure == "timeout":
            monkeypatch.setattr(oauth_model_discovery.cursor_provider, "fetch_model_catalog_sync", lambda token: (_ for _ in ()).throw(TimeoutError("mock timeout")))
        elif failure == "http_error":
            monkeypatch.setattr(oauth_model_discovery.cursor_provider, "fetch_model_catalog_sync", lambda token: (_ for _ in ()).throw(RuntimeError("HTTP 503")))
        else:
            monkeypatch.setattr(oauth_model_discovery.cursor_provider, "fetch_model_catalog_sync", lambda token: {"models": []})
    account = {"provider": provider, "access_token": "tok", "project_id": "p", "base_url": "https://example.invalid"}
    if provider == "antigravity" and failure == "empty":
        result = oauth_model_discovery.ADAPTERS[provider](account)
        assert result.models == []
        assert result.catalog["antigravityCatalogComplete"] is True
    else:
        with pytest.raises(Exception):
            oauth_model_discovery.ADAPTERS[provider](account)


@pytest.fixture
def account_config():
    state_db.init()
    before = copy.deepcopy(config.get())
    def setup(cfg):
        cfg["oauthDefaultModels"] = ["claude-default"]
        cfg.setdefault("openaiOAuth", {})["defaultModels"] = ["gpt-default"]
        cfg["oauthAccounts"] = [
            {"provider": "openai", "type": "openai", "email": "a@x", "workspace_id": "ws-a", "access_token": "ta", "refresh_token": "ra", "expired": "2999-01-01T00:00:00Z", "models": ["old"], "disabledModels": ["old"]},
            {"provider": "openai", "type": "openai", "email": "b@x", "workspace_id": "ws-b", "access_token": "tb", "refresh_token": "rb", "expired": "2999-01-01T00:00:00Z", "models": ["old"], "disabledModels": []},
        ]
    config.update(setup)
    yield
    config.update(lambda cfg: (cfg.clear(), cfg.update(copy.deepcopy(before))))


@pytest.mark.asyncio
async def test_fresh_replaces_lkg_failure_and_empty_preserve(monkeypatch, account_config):
    monkeypatch.setattr(oauth_manager, "mock_mode_enabled", lambda: False)
    monkeypatch.setattr(oauth_manager, "ensure_valid_token", lambda key: _async_value("ta"))
    monkeypatch.setattr(oauth_manager.oauth_model_discovery, "discover", lambda account, timeout: oauth_model_discovery.DiscoveryResult(["new"], {}, "upstream:codex"))
    out = await oauth_manager.refresh_account_models("openai:a@x:ws-a")
    assert out["action"] == "updated"
    assert oauth_manager.get_account("openai:a@x:ws-a")["models"] == ["new"]
    assert oauth_manager.get_account("openai:a@x:ws-a")["disabledModels"] == ["old"]
    monkeypatch.setattr(oauth_manager.oauth_model_discovery, "discover", lambda *a, **k: (_ for _ in ()).throw(TimeoutError("late")))
    await oauth_manager.refresh_account_models("openai:a@x:ws-a")
    assert oauth_manager.get_account("openai:a@x:ws-a")["models"] == ["new"]
    monkeypatch.setattr(oauth_manager.oauth_model_discovery, "discover", lambda *a, **k: oauth_model_discovery.DiscoveryResult([], {}, "upstream:codex"))
    await oauth_manager.refresh_account_models("openai:a@x:ws-a")
    assert oauth_manager.get_account("openai:a@x:ws-a")["models"] == ["new"]


async def _async_value(value): return value


def test_empty_catalog_disabled_isolation_and_four_channels(account_config):
    def mutate(cfg):
        cfg["oauthAccounts"][0]["models"] = []
        cfg["oauthAccounts"][0]["disabledModels"] = ["gpt-default"]
    config.update(mutate)
    selection = oauth_manager.account_model_selection("openai:a@x:ws-a")
    assert selection["models"] == []
    assert selection["effective_models"] == []
    # Retired defaults cannot be restored by account state.
    assert "defaultModels" not in config.get()["openaiOAuth"]
    assert oauth_manager.account_disabled_models("openai:b@x:ws-b") == set()

    common = {"email": "x", "access_token": "t", "refresh_token": "r", "models": ["m1", "m2"], "disabledModels": ["m2"]}
    channels = [
        OAuthChannel({**common, "provider": "claude"}),
        OpenAIOAuthChannel({**common, "provider": "openai"}),
        XAIOAuthChannel({**common, "provider": "xai", "subject": "s"}),
        AntigravityOAuthChannel({**common, "provider": "antigravity", "project_id": "p"}),
    ]
    for channel in channels:
        assert channel.list_client_models() == ["m1"]
        assert channel.supports_model("m1") == "m1"
        assert channel.supports_model("m2") is None


def test_batch_disabled_models_preserves_hidden_snapshot_scope(account_config):
    account_key = "openai:a@x:ws-a"
    config.update(lambda cfg: cfg["oauthAccounts"][0].update(
        models=["m1", "m2", "new-after-open"],
        disabledModels=["m1", "hidden-old", "new-after-open"],
    ))
    saved = oauth_manager.set_account_disabled_models(
        account_key, ["m2"], visible_models=["m1", "m2"],
    )
    assert saved == {"m2", "hidden-old", "new-after-open"}
    assert oauth_manager.account_disabled_models(account_key) == saved
    assert oauth_manager.account_disabled_models("openai:b@x:ws-b") == set()
    assert "defaultModels" not in config.get()["openaiOAuth"]
    with pytest.raises(ValueError, match="not in editor snapshot"):
        oauth_manager.set_account_disabled_models(
            account_key, ["not-visible"], visible_models=["m1", "m2"],
        )












def test_relogin_preserves_models_and_disabled(account_config):
    existing = oauth_manager.get_account("openai:a@x:ws-a")
    config.update(lambda cfg: cfg["oauthAccounts"][0].update(account_model_catalog={"schema": 1, "models": [{"id": "old", "contextWindow": 1000}]}))
    existing = oauth_manager.get_account("openai:a@x:ws-a")
    incoming = {**existing, "access_token": "fresh"}
    incoming.pop("models", None); incoming.pop("disabledModels", None); incoming.pop("account_model_catalog", None)
    oauth_manager.add_account(incoming)
    saved = oauth_manager.get_account("openai:a@x:ws-a")
    assert saved["models"] == ["old"]
    assert saved["disabledModels"] == ["old"]
    assert saved["account_model_catalog"]["models"][0]["contextWindow"] == 1000


def test_openai_catalog_is_allowlisted_and_raw_payload_is_not_retained(monkeypatch):
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", lambda *a, **k: Response({"models": [{
        "slug": "gpt-rich", "visibility": "list", "display_name": "GPT Rich",
        "description": "Useful", "context_window": 200000, "max_context_window": 1000000,
        "max_output_tokens": 32000, "input_modalities": ["text", "image"],
        "reasoning": True, "reasoning_levels": ["low", "high"], "supports_images": True,
        "base_instructions": "literal account instructions", "model_messages": {"huge": "UNRELATED MODEL PRODUCT DATA"},
    }] }))
    result = oauth_model_discovery.discover_openai({"access_token": "tok"})
    assert result.models == ["gpt-rich"]
    assert result.catalog == {"schema": 2, "clientVersion": "0.180.0", "models": [{
        "id": "gpt-rich", "name": "GPT Rich", "description": "Useful",
        "baseInstructions": "literal account instructions",
        "contextWindow": 200000, "contextWindowMaxMode": 1000000,
        "maxOutputTokens": 32000, "inputModalities": ["text", "image"],
        "reasoning": True, "reasoningEfforts": ["low", "high"], "supportsImages": True,
    }]}
    assert "UNRELATED MODEL PRODUCT DATA" not in repr(result.catalog)


def test_xai_enrichment_failure_is_nonfatal(monkeypatch):
    calls = []
    def get(url, **kwargs):
        calls.append(url)
        if url.endswith("/models"): raise TimeoutError("optional endpoint down")
        return Response({"data": [{"id": "grok-a", "aliases": ["stable"]}]})
    monkeypatch.setattr(oauth_model_discovery.network, "get_sync", get)
    result = oauth_model_discovery.discover_xai({"access_token": "tok", "base_url": "https://api.x.ai/v1"})
    assert result.models == ["grok-a"]
    assert result.catalog["models"] == [{"id": "grok-a", "aliases": ["stable"]}]
    assert calls == ["https://api.x.ai/v1/language-models", "https://api.x.ai/v1/models"]
