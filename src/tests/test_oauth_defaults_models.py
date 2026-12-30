"""OAuth fallback retirement: no static routes, no old writes, real LKG survives."""
from __future__ import annotations

import copy
import importlib.util
import json
from pathlib import Path

import pytest

from src import config, oauth_manager, oauth_model_discovery, state_db
from src.channel import registry
from src.channel.oauth_channel import OAuthChannel
from src.channel.openai_oauth_channel import OpenAIOAuthChannel
from src.channel.xai_oauth_channel import XAIOAuthChannel
from src.channel.antigravity_oauth_channel import AntigravityOAuthChannel
from src.management_control.oauth import OAuthBackend, OAuthControl
from src.openai.codex_constants import current_codex_protocol_profile

RETIRED_OPERATIONS = {
    "getOAuthDefaultModels", "replaceOAuthDefaultModels", "discoverOAuthDefaultModels",
}
CHANNELS = {
    "claude": OAuthChannel, "openai": OpenAIOAuthChannel,
    "xai": XAIOAuthChannel, "antigravity": AntigravityOAuthChannel,
}


def legacy_fields(cfg):
    cfg["oauthDefaultModels"] = ["retired-static"]
    for section in ("openaiOAuth", "xaiOAuth", "antigravityOAuth"):
        cfg.setdefault(section, {})["defaultModels"] = ["retired-static"]
    cfg.setdefault("oauth", {}).setdefault("providers", {}).setdefault("openai", {})["defaultModels"] = ["retired-static"]


def assert_retired(cfg):
    assert "oauthDefaultModels" not in cfg
    for section in ("openaiOAuth", "xaiOAuth", "antigravityOAuth"):
        assert "defaultModels" not in cfg.get(section, {})
    assert "defaultModels" not in cfg.get("oauth", {}).get("providers", {}).get("openai", {})






@pytest.mark.parametrize("provider", CHANNELS)
def test_runtime_ignores_retired_fields_even_without_migration(provider, monkeypatch):
    cfg = copy.deepcopy(config.get())
    legacy_fields(cfg)
    monkeypatch.setattr(config, "get", lambda: cfg)
    account = {"provider": provider, "email": "retired@example.invalid", "project_id": "project", "models": []}
    selected = oauth_manager.account_model_selection(account)
    assert selected["models"] == selected["effective_models"] == selected["records"] == []
    assert selected["source"].endswith(":awaiting-account-catalog")
    channel = CHANNELS[provider](account)
    assert channel.list_client_models() == []
    assert channel.supports_model("retired-static") is None
    profile = current_codex_protocol_profile()
    assert profile.models  # packaged protocol metadata is not retired
    for model in profile.models:
        assert channel.supports_model(model) is None
    account["models"] = ["live-model", "disabled-model"]
    account["disabledModels"] = ["disabled-model"]
    assert CHANNELS[provider](account).list_client_models() == ["live-model"]


def test_load_save_migrates_only_retired_fields(tmp_path, monkeypatch):
    original = copy.deepcopy(config.get())
    legacy_fields(original)
    original.update(
        image_models={"openai": ["image-custom"], "xai": ["grok-image-custom"]},
        video_models={"xai": ["video-custom"]},
        oauthAccounts=[],
        channels=[{"name": "api", "models": [{"alias": "client", "real": "upstream"}]}],
    )
    original["xaiOAuth"]["imageModels"] = ["legacy-image"]
    original["xaiOAuth"]["videoModels"] = ["legacy-video"]
    original["antigravityOAuth"]["imageModels"] = ["ag-image"]
    keep = {key: copy.deepcopy(original[key]) for key in (
        "video_models", "channels", "cursorOAuth", "workbuddyOAuth",
    ) if key in original}
    path = tmp_path / "config.json"
    path.write_text(json.dumps(original))
    monkeypatch.setattr(config, "CONFIG_PATH", str(path))
    monkeypatch.setattr(config, "_cache", None)
    monkeypatch.setattr(config, "_mtime", 0)
    monkeypatch.setattr(config, "_reload_callbacks", [])
    before_bytes = path.read_bytes()
    assert_retired(config.get())
    assert path.read_bytes() == before_bytes
    loaded = config.bootstrap_and_migrate()
    assert_retired(loaded)
    assert_retired(json.loads(path.read_text()))
    for key, value in keep.items():
        assert loaded[key] == value
    assert loaded["openaiOAuth"]["codexIdentity"] == original["openaiOAuth"]["codexIdentity"]
    assert loaded["openaiOAuth"]["codexProtocolProfile"] == original["openaiOAuth"]["codexProtocolProfile"]
    assert loaded["openaiOAuth"]["codexCliVersion"] == original["openaiOAuth"]["codexCliVersion"]
    assert loaded["xaiOAuth"]["imageModels"] == ["legacy-image"]
    assert loaded["xaiOAuth"]["videoModels"] == ["legacy-video"]
    assert "imageModels" not in loaded["antigravityOAuth"]
    assert loaded["image_models"] == {
        "openai": ["image-custom"],
        "xai": ["grok-image-custom"],
        "antigravity": ["ag-image"],
    }
    assert config._migrate_antigravity_image_models(loaded) is False
    assert config._retire_oauth_default_models(loaded) is False
    legacy_fields(loaded)
    config.save()
    assert_retired(loaded)
    assert_retired(json.loads(path.read_text()))
    config.update(legacy_fields)
    assert_retired(config.get())
    assert_retired(json.loads(path.read_text()))
    assert_retired(config.DEFAULT_CONFIG)
    assert_retired(json.loads(Path("config.example.json").read_text()))


def test_antigravity_empty_legacy_image_list_stays_disabled_after_migration():
    legacy = {
        "antigravityOAuth": {"imageModels": []},
        "xaiOAuth": {"imageModels": ["xai-custom"]},
        "images": {"toolModel": "openai-custom"},
    }
    assert config._migrate_antigravity_image_models(legacy) is True
    assert legacy["image_models"]["antigravity"] == []
    assert legacy["image_models"]["xai"] == ["xai-custom"]
    assert "openai-custom" in legacy["image_models"]["openai"]
    assert "imageModels" not in legacy["antigravityOAuth"]
    assert config._migrate_antigravity_image_models(legacy) is False




def test_retired_api_routes_cannot_write_or_create_operations(tmp_path):
    from src.tests.test_management_oauth_api import auth_client, request
    client, headers, runtime, control, backend = auth_client(tmp_path)
    before = copy.deepcopy(backend.accounts)
    operations = len(runtime.operations._items)
    try:
        for family in ("anthropic", "openai", "xai", "antigravity"):
            for method, suffix, body in (
                ("GET", "", None), ("PUT", "", {"models": ["fake"], "cleanupReferences": True}),
                ("POST", "/actions/discover", None),
            ):
                for auth in ({}, headers):
                    response = request(client, method, f"/oauth/default-models/{family}{suffix}", body, auth)
                    assert response.status_code == 404, response.text
        schema = client.app.openapi()
        assert not any("/oauth/default-models" in path for path in schema["paths"])
        assert not any("DefaultModel" in name for name in schema["components"]["schemas"])
        assert backend.accounts == before
        assert len(runtime.operations._items) == operations
    finally:
        client.__exit__(None, None, None)
