from __future__ import annotations

import copy

from ._isolation import isolate

isolate()

from src import config, model_metadata, model_pricing  # noqa: E402


def _set_binding_config(*, defaults=None, scoped=None, compression="", legacy=None):
    config.update(lambda cfg: cfg.update({
        "modelBindings": {
            "defaults": copy.deepcopy(defaults or {}),
            "scoped": copy.deepcopy(scoped or {}),
        },
        "compressionModel": compression,
        "modelMetadata": copy.deepcopy(legacy or {}),
    }))


def test_catalog_exposes_exact_metadata_and_complete_cost_entry():
    model_pricing.reset_for_tests()
    model_pricing.initialize()
    raw = model_pricing.catalog_model("openai/gpt-5.4")
    metadata = model_pricing.catalog_metadata("openai/gpt-5.4")
    assert raw is not None and metadata is not None
    assert metadata["contextWindow"] == raw["limit"]["context"]
    assert metadata["maxOutputTokens"] == raw["limit"]["output"]
    context_thresholds = [
        tier["tier"]["size"] for tier in raw["cost"]["tiers"]
        if tier.get("tier", {}).get("type") == "context"
    ]
    assert metadata["compactTriggerTokens"] == min(context_thresholds)
    assert metadata["cost"] == raw["cost"]
    assert model_pricing.catalog_model("gpt-5.4") is None
    descriptor = next(item for item in model_pricing.catalog_models() if item["key"] == "openai/gpt-5.4")
    assert descriptor["id"] == "gpt-5.4"
    assert descriptor["provider_id"] == "openai"
    assert descriptor["provider_name"]
    assert model_pricing.canonical_official_model("gpt-5.4") == "openai/gpt-5.4"
    assert model_pricing.canonical_official_model("GPT-5.4") == "openai/gpt-5.4"
    assert model_pricing.canonical_official_model("gpt-5") != "anthropic/gpt-5"


def test_catalog_derives_compact_trigger_when_context_tier_is_absent(monkeypatch):
    raw = {
        "id": "demo-model",
        "name": "Demo Model",
        "limit": {"context": 1_000_000, "output": 128_000},
        "cost": {"input": 1, "output": 2},
    }
    monkeypatch.setattr(
        model_pricing, "catalog_model", lambda _key: copy.deepcopy(raw),
    )

    metadata = model_pricing.catalog_metadata("demo/demo-model")

    assert metadata is not None
    assert metadata["compactTriggerTokens"] == 697_600


def test_effective_binding_priority_and_api_alias_outbound_guard():
    _set_binding_config(
        defaults={
            "client-alias": {"target": "openai/gpt-5.4", "source": "auto"},
        },
        scoped={
            "api:Vendor": {
                "client-alias": {
                    "target": "xai/grok-4.5",
                    "outboundModel": "Vendor-Real-Model",
                    "source": "manual",
                },
            },
        },
    )
    default = model_metadata.resolve_binding("client-alias")
    scoped = model_metadata.resolve_binding(
        "client-alias", scope_key="api:Vendor", outbound_model="Vendor-Real-Model",
    )
    stale_scoped = model_metadata.resolve_binding(
        "client-alias", scope_key="api:Vendor", outbound_model="Changed-Real-Model",
    )
    assert default is not None and default.target == "openai/gpt-5.4"
    assert scoped is not None and scoped.target == "xai/grok-4.5"
    assert scoped.outbound_model == "Vendor-Real-Model"
    assert stale_scoped is not None and stale_scoped.target == default.target


def test_auto_sync_uses_canonical_exact_dedupes_visible_models_and_preserves_scoped():
    _set_binding_config(scoped={
        "api:A": {
            "gpt-5.4": {
                "target": "xai/grok-4.5", "outboundModel": "real-a", "source": "manual",
            },
        },
    })
    items = [
        model_metadata.ModelInventoryItem("api:A", "api", "A", "gpt-5.4", "real-a"),
        model_metadata.ModelInventoryItem("oauth:openai:user", "oauth", "User", "gpt-5.4", "gpt-5.4"),
        model_metadata.ModelInventoryItem("api:B", "api", "B", "friendly-alias", "gpt-5.4"),
    ]
    result = model_metadata.auto_sync_metadata(items)
    assert result == {
        "scanned": 2,
        "created": ["gpt-5.4"],
        "updated": [],
        "unchanged": [],
        "unmatched": ["friendly-alias"],
        "success": 1,
    }
    assert model_metadata.resolve_binding("gpt-5.4").target == "openai/gpt-5.4"
    assert model_metadata.resolve_binding(
        "gpt-5.4", scope_key="api:A", outbound_model="real-a",
    ).target == "xai/grok-4.5"


def test_legacy_exact_metadata_and_compression_migrate_without_fuzzy_guess():
    _set_binding_config(legacy={
        "gpt-5.4": {"contextWindow": 1, "compressionModel": True},
        "friendly-gpt": {"contextWindow": 999999},
    })
    result = model_metadata.migrate_legacy_config()
    cfg = config.get()
    assert result == {"bindings": 1, "compression": 1}
    assert cfg["compressionModel"] == "gpt-5.4"
    assert cfg["modelBindings"]["defaults"]["gpt-5.4"]["target"] == "openai/gpt-5.4"
    assert "friendly-gpt" not in cfg["modelBindings"]["defaults"]
    # Runtime limits are catalog values, not the old hand-entered value.
    assert model_metadata.context_window("gpt-5.4") > 1
    assert model_metadata.delete_binding("gpt-5.4") is True
    # The completed migration marker prevents deleted legacy config from
    # resurrecting a default binding through read-through compatibility.
    assert model_metadata.resolve_binding("gpt-5.4") is None
    assert model_metadata.get_compression_model() == "gpt-5.4"


def test_pricing_binding_requires_effective_metadata_binding_and_freezes_scoped_tariff():
    _set_binding_config()
    unbound = model_pricing.build_pricing_binding(
        channel_key="api:A", channel_type="api",
        upstream_protocol="openai-responses",
        outbound_model_id="gpt-5.4", client_visible_model="alias",
    )
    assert unbound.tariff is None
    assert unbound.pricing_key is None
    assert unbound.binding_source == "unbound"

    model_metadata.set_binding(
        "alias", "openai/gpt-5.4", scope_key="api:A",
        outbound_model="gpt-5.4", source="test",
    )
    frozen = model_pricing.build_pricing_binding(
        channel_key="api:A", channel_type="api",
        upstream_protocol="openai-responses",
        outbound_model_id="gpt-5.4", client_visible_model="alias",
    )
    model_metadata.set_binding(
        "alias", "xai/grok-4.5", scope_key="api:A",
        outbound_model="gpt-5.4", source="test",
    )
    next_binding = model_pricing.build_pricing_binding(
        channel_key="api:A", channel_type="api",
        upstream_protocol="openai-responses",
        outbound_model_id="gpt-5.4", client_visible_model="alias",
    )
    assert frozen.pricing_key == "openai/gpt-5.4" and frozen.tariff is not None
    assert next_binding.pricing_key == "xai/grok-4.5" and next_binding.tariff is not None
    assert frozen.binding_json != next_binding.binding_json


def test_compact_selection_is_independent_and_limits_use_effective_binding():
    _set_binding_config(
        defaults={"compact-alias": {"target": "openai/gpt-5.2-pro", "source": "auto"}},
        scoped={
            "oauth:xai:user": {
                "compact-alias": {
                    "target": "xai/grok-4.5", "outboundModel": "grok-real", "source": "manual",
                },
            },
        },
        compression="compact-alias",
    )
    assert model_metadata.get_compression_model() == "compact-alias"
    default_limit = model_metadata.context_window("compact-alias")
    scoped_limit = model_metadata.context_window(
        "compact-alias", scope_key="oauth:xai:user", outbound_model="grok-real",
    )
    assert default_limit == model_pricing.catalog_metadata("openai/gpt-5.2-pro")["contextWindow"]
    assert scoped_limit == model_pricing.catalog_metadata("xai/grok-4.5")["contextWindow"]
    assert scoped_limit != default_limit
    default_metadata = model_pricing.catalog_metadata("openai/gpt-5.2-pro")
    assert default_metadata is not None
    default_trigger = (
        (default_metadata["contextWindow"] - default_metadata["maxOutputTokens"]) * 4
    ) // 5
    assert model_metadata.compact_trigger_tokens("compact-alias") == default_trigger
    default_hard_limit = model_metadata.safe_prompt_limit("compact-alias")
    assert default_hard_limit is not None and default_hard_limit >= default_trigger
    assert model_metadata.should_compact("compact-alias", default_trigger)
    assert model_metadata.can_fit_for_compact("compact-alias", default_trigger)
    assert not model_metadata.can_fit_for_compact("compact-alias", default_hard_limit + 1)
    scoped_trigger = model_metadata.compact_trigger_tokens(
        "compact-alias", scope_key="oauth:xai:user", outbound_model="grok-real",
    )
    assert scoped_trigger == model_pricing.catalog_metadata("xai/grok-4.5")["compactTriggerTokens"]
    scoped_hard_limit = model_metadata.safe_prompt_limit(
        "compact-alias", scope_key="oauth:xai:user", outbound_model="grok-real",
    )
    assert scoped_hard_limit is not None and scoped_hard_limit >= scoped_trigger
    assert model_metadata.summary_reserve_tokens(
        "compact-alias", scope_key="oauth:xai:user", outbound_model="grok-real",
    ) <= model_metadata.max_output_tokens(
        "compact-alias", scope_key="oauth:xai:user", outbound_model="grok-real",
    )


def test_oauth_effective_metadata_scoped_default_upstream_and_vision_false(monkeypatch):
    scope = "oauth:openai:a@example.com:ws"
    upstream = {
        "id": "account-model", "name": "Upstream display",
        "description": "upstream description", "contextWindow": 872_000,
        "maxOutputTokens": 90_000, "supportsImages": True,
        "inputModalities": ["text", "image"], "reasoningEfforts": ["high"],
    }
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [{
            "provider": "openai", "email": "a@example.com", "workspace_id": "ws",
            "models": ["account-model"],
            "account_model_catalog": {"models": [upstream]},
        }],
        "modelBindings": {
            "defaults": {"account-model": {"target": "demo/default", "source": "manual"}},
            "scoped": {scope: {"account-model": {
                "target": "demo/scoped", "source": "manual",
                "outboundModel": "account-model",
            }}},
        },
        "modelMetadata": {},
    }))
    metadata = {
        "demo/default": {"contextWindow": 400_000, "vision": True},
        "demo/scoped": {
            "contextWindow": 200_000, "maxOutputTokens": 20_000,
            "vision": False, "reasoningEfforts": ["low", "medium"],
        },
    }
    monkeypatch.setattr(model_pricing, "catalog_metadata", lambda target: metadata.get(target))

    scoped = model_metadata.resolve_binding(
        "account-model", scope_key=scope, outbound_model="account-model",
    )
    assert scoped is not None and scoped.target == "demo/scoped"
    assert scoped.metadata["contextWindow"] == 200_000
    assert scoped.metadata["maxOutputTokens"] == 20_000
    assert scoped.metadata["vision"] is False
    assert scoped.metadata["supportsImages"] is False
    assert scoped.metadata["inputModalities"] == ["text"]
    # The bound catalog and provider-native directory disagree; effective
    # capability is the safe intersection and provenance explains the hard limit.
    assert scoped.metadata["reasoningEfforts"] == []
    assert scoped.constrained_by["reasoningEfforts"] == ("native-hard",)
    assert scoped.metadata["description"] == "upstream description"

    config.update(lambda cfg: cfg["modelBindings"]["scoped"].clear())
    default = model_metadata.resolve_binding(
        "account-model", scope_key=scope, outbound_model="account-model",
    )
    assert default is not None and default.target == "demo/default"
    assert default.metadata["contextWindow"] == 400_000

    config.update(lambda cfg: cfg["modelBindings"]["defaults"].clear())
    native = model_metadata.resolve_binding(
        "account-model", scope_key=scope, outbound_model="account-model",
    )
    assert native is not None and native.authority == "account-upstream"
    assert native.metadata["contextWindow"] == 872_000
    assert native.metadata["vision"] is True


def test_oauth_default_fallback_binding_never_uses_stale_account_catalog(monkeypatch):
    scope = "oauth:openai:a@example.com:ws"
    config.update(lambda cfg: cfg.update({
        "oauthAccounts": [{
            "provider": "openai", "email": "a@example.com", "workspace_id": "ws",
            "models": [],
            "account_model_catalog": {"models": [{
                "id": "fallback-model", "contextWindow": 872_000,
                "supportsImages": True,
            }]},
        }],
        "modelBindings": {
            "defaults": {"fallback-model": {"target": "demo/default", "source": "manual"}},
            "scoped": {},
        },
        "modelMetadata": {},
    }))
    monkeypatch.setattr(
        model_pricing, "catalog_metadata",
        lambda target: {"contextWindow": 400_000, "vision": False}
        if target == "demo/default" else None,
    )
    bound = model_metadata.resolve_binding(
        "fallback-model", scope_key=scope, outbound_model="fallback-model",
    )
    assert bound is not None and bound.metadata == {
        "contextWindow": 400_000, "vision": False,
        "supportsImages": False,
    }
    config.update(lambda cfg: cfg["modelBindings"]["defaults"].clear())
    assert model_metadata.resolve_binding(
        "fallback-model", scope_key=scope, outbound_model="fallback-model",
    ) is None


def test_capability_fallback_merges_raw_layers_before_deriving_limits(monkeypatch):
    from src.model_registry import runtime
    monkeypatch.setattr(runtime, "current", lambda: None)
    monkeypatch.setattr(runtime, "_registry", None)
    cfg = {
        "modelBindings": {}, "modelMetadata": {},
        "modelMetadataOverrides": {
            "defaults": {"wire": {"fields": {"contextWindow": 500, "toolCall": True}},
                         "alias": {"fields": {"contextWindow": 1000}}},
            "scoped": {"api:Test": {
                "wire": {"outboundModel": "wire", "fields": {"contextWindow": 2000}},
                "alias": {"outboundModel": "wire", "fields": {"vision": False}},
            }},
        },
    }
    monkeypatch.setattr(config, "get", lambda: cfg)
    base = {"contextWindow": 100000, "maxInputTokens": 90000,
            "compactTriggerTokens": 80000, "vision": True,
            "inputModalities": ["text", "image", "pdf"], "unknownField": "unchanged"}
    monkeypatch.setattr(model_pricing, "canonical_official_model", lambda m: "test/wire")
    monkeypatch.setattr(model_pricing, "binding_snapshot", lambda target: {"metadata": base})

    def resolve():
        return model_metadata.resolve_binding(
            "alias", scope_key="api:Test", outbound_model="wire", fallback_to_outbound=True)

    bound = resolve()
    assert bound.metadata["contextWindow"] == 2000  # source wire beats public alias
    assert bound.metadata["maxInputTokens"] == 2000  # not the intermediate wire/public 500
    assert bound.metadata["compactTriggerTokens"] == 2000
    assert bound.metadata["inputModalities"] == ["text", "pdf"]
    assert bound.metadata["supportsImages"] is False
    assert bound.metadata["unknownField"] == "unchanged"
    assert bound.metadata["toolCall"] is True
    assert bound.constrained_by["maxInputTokens"] == ("contextWindow",)
    cfg["modelMetadataOverrides"]["scoped"]["api:Test"]["alias"]["fields"]["contextWindow"] = 1000
    assert resolve().metadata["maxInputTokens"] == 1000
    # Stale alias overrides cannot follow a repointed outbound model.
    cfg["modelMetadataOverrides"]["scoped"]["api:Test"]["alias"]["outboundModel"] = "old-wire"
    assert resolve().metadata["contextWindow"] == 2000
    assert resolve().metadata["vision"] is True
    assert base["maxInputTokens"] == 90000


def test_capability_fallback_keeps_override_only_wire_and_explicit_alias_binding(monkeypatch):
    from src.model_registry import runtime
    monkeypatch.setattr(runtime, "_registry", None)
    cfg = {"modelBindings": {}, "modelMetadata": {}, "modelMetadataOverrides": {
        "defaults": {"wire": {"fields": {"contextWindow": 32768}}},
        "scoped": {"api:Test": {"wire": {"outboundModel": "wire", "fields": {"vision": True}}}},
    }}
    monkeypatch.setattr(config, "get", lambda: cfg)
    monkeypatch.setattr(model_pricing, "canonical_official_model", lambda m: None)
    def resolve():
        return model_metadata.resolve_binding(
            "alias", scope_key="api:Test", outbound_model="wire", fallback_to_outbound=True)
    assert resolve().metadata == {"contextWindow": 32768, "vision": True, "supportsImages": True}
    cfg["modelBindings"] = {"defaults": {"alias": {"target": "test/alias", "source": "manual"}}}
    monkeypatch.setattr(model_pricing, "catalog_metadata", lambda target: {"contextWindow": 4000})
    assert resolve().metadata == {"contextWindow": 4000}
    cfg["modelBindings"] = {}
    cfg["modelMetadataOverrides"] = {}
    assert resolve() is None  # unknown stays unknown
