"""Official Qoder names become account-local aliases without changing wire IDs."""
import copy
from dataclasses import replace

import httpx
import pytest

from src import config, model_state
from src.channel import registry
from src.channel.qoder_oauth_channel import QoderOAuthChannel
from src.oauth.qoder import catalog
from src.tests import test_protocol_fake_upstreams as fake
from src.tests.test_qoder_channel import env, call, frames, request_body


def test_aliases_use_official_names_not_guessed_vendor_models():
    records = [{"id": key, "name": name} for key, name in (
        ("cmodel", "Cantus"), ("smodel", "Sonus"), ("dmodel", "DeepSeek-V4-Pro"),
        ("dfmodel", "DeepSeek-Flash"), ("gmodel", "GLM-5.3"), ("qfmodel", "Qwen3.8-Flash"))]
    assert catalog.model_aliases(records) == {
        "cmodel": "qoder-cantus", "smodel": "qoder-sonus", "dmodel": "qoder-deepseek-v4-pro",
        "dfmodel": "qoder-deepseek-flash", "gmodel": "qoder-glm-5.3", "qfmodel": "qoder-qwen3.8-flash"}
    assert catalog.model_aliases([{"id": "unknown", "name": "unknown"}]) == {}
    duplicated = [{"id": "first", "name": "Same Name"}, {"id": "second", "name": "Same Name"}]
    aliases = catalog.model_aliases(duplicated)
    assert len(set(aliases.values())) == 2
    assert aliases == catalog.model_aliases(list(reversed(duplicated)))


def test_aliases_follow_each_accounts_catalog_and_preserve_old_ids(env):
    _, channel = env
    first = copy.deepcopy(channel.account)
    first.update(models=["dmodel"], account_model_catalog={"models": [
        {"id": "dmodel", "name": "DeepSeek-V4-Pro", "qoderConfig": {"key": "dmodel"}}]})
    before = copy.deepcopy(first)
    older = copy.deepcopy(first)
    older["account_model_catalog"]["models"][0]["name"] = "DeepSeek-V3"
    current_channel, old_channel = QoderOAuthChannel(first), QoderOAuthChannel(older)
    assert current_channel.list_client_models() == ["qoder-deepseek-v4-pro"]
    assert current_channel.supports_model("qoder-deepseek-v4-pro") == "dmodel"
    assert current_channel.supports_model("dmodel") == "dmodel"
    assert current_channel.supports_model("qoder-deepseek-v3") is None
    assert old_channel.supports_model("qoder-deepseek-v4-pro") is None
    assert old_channel.supports_model("qoder-deepseek-v3") == "dmodel"
    assert first == before
    first["disabledModels"] = ["dmodel"]
    disabled = QoderOAuthChannel(first)
    assert disabled.supports_model("dmodel") is None
    assert disabled.supports_model("qoder-deepseek-v4-pro") is None


@pytest.mark.parametrize("ingress", ["chat", "responses", "anthropic"])
@pytest.mark.parametrize("stream", [False, True])
async def test_alias_calls_keep_original_wire_id_and_readable_response_model(env, ingress, stream):
    _, channel = env
    body = request_body(ingress, stream)
    body["model"] = "qoder-ultimate"
    before = copy.deepcopy(config.get()["oauthAccounts"])
    response, text, seen = await call(env, ingress, body, lambda req:
        httpx.Response(200, stream=fake.ChunkedByteStream(frames()), headers={"content-type": "text/event-stream"}))
    assert response.status_code == 200, text
    assert len(seen) == 1 and seen[0]["model_config"]["key"] == "ultimate"
    assert '"model":"qoder-ultimate"' in text.replace(" ", "")
    assert config.get()["oauthAccounts"] == before
    assert channel.supports_model("ultimate") == "ultimate"


def test_legacy_global_disable_and_hide_apply_to_alias_discovery(env):
    _, channel = env
    assert registry._model_discovery_visible(channel, "qoder-ultimate")
    config.update(lambda current: model_state.set_visible_in_config(current, ["ultimate"], False))
    assert not registry._model_discovery_visible(channel, "qoder-ultimate")
    config.update(lambda current: model_state.set_visible_in_config(current, ["ultimate"], True))
    config.update(lambda current: model_state.set_global_enabled_in_config(current, ["ultimate"], False))
    assert not registry._model_discovery_visible(channel, "qoder-ultimate")


@pytest.mark.parametrize("record,label", [
    ({}, ""), ({"qoderRate": None, "qoderFree": False}, ""),
    ({"qoderRate": 2.0}, "×2"), ({"qoderRate": 0.5}, "×0.5"),
    ({"qoderRate": 0.0, "qoderFree": True, "qoderRateWas": 0.1}, "免费（原×0.1）"),
    ({"qoderRate": 0.2, "qoderRateWas": 1.0}, "×0.2（原×1）"),
    ({"qoderRate": None, "qoderFree": True}, "免费"),
])
def test_credit_rate_labels_use_known_fees_and_free_flags(record, label):
    assert catalog.credit_label(record) == label
    missing = catalog.model_record({"key": "unpriced", "display_name": "Unpriced"}, "app")
    assert missing["qoderRate"] is None and not missing["qoderFree"]
    assert catalog.credit_label(missing) == ""




