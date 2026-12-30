"""Unified naming administration through the management API."""
from __future__ import annotations

import time

import pytest
from fastapi import FastAPI
from fastapi.testclient import TestClient

from src import config, state_db
from src.channel import registry
from src.management_api import ManagementRuntime, create_management_router, install_management_error_handlers
from src.management_api.routers.load_balancing import router as load_balancing_router
from src.management_api.routers.mapping import router as mapping_router
from src.management_api.routers.model_metadata import router as model_metadata_router
from src.management_api.routers.models import router as models_router
from src.management_api.routers.proxy import router as proxy_router
from src.management_auth import AuthMethod, Capability, ManagementStateStore, SessionPolicy, SessionService
from src.management_control import OperationRegistry, OperationStore, StoreAuditSink
from src.model_registry import runtime as model_registry
from src.model_registry.offers import Offer

BASE = "/api/management/v1/models/registry"
FAKE_KEY = "pmk_" + "P" * 64


@pytest.fixture
def domain_client(tmp_path):
    config.update(lambda current: (current.clear(), current.update(config.DEFAULT_CONFIG.copy())))
    store = ManagementStateStore(str(tmp_path / "management-model-registry.db"), clock=time.time)
    sessions = SessionService(store, management_key=FAKE_KEY, policy=SessionPolicy(idle_timeout_seconds=3600, absolute_timeout_seconds=7200, touch_interval_seconds=60), clock=time.time)
    audit = StoreAuditSink(store)
    operations = OperationStore(audit_sink=audit)
    runtime = ManagementRuntime(sessions=sessions, operations=operations, operation_registry=OperationRegistry(operations), audit_sink=audit, state_store=store, allowed_origins=frozenset(), application_version="0.test", documentation_url="https://docs.example.test/management-v1")
    app = FastAPI()
    app.state.management_runtime = runtime
    app.include_router(create_management_router((mapping_router, model_metadata_router, models_router, load_balancing_router, proxy_router)))
    install_management_error_handlers(app)
    client = TestClient(app)
    response = client.post("/api/management/v1/auth/sessions", json={"grantType": "managementKey", "managementKey": FAKE_KEY})
    assert response.status_code == 201, response.text
    credential = response.json()["data"]["credential"]
    limited = sessions.issue_for_principal(subject_id="read-only", auth_method=AuthMethod.MANAGEMENT_KEY, roles=(), capabilities=(Capability.READ,))
    denied = sessions.issue_for_principal(subject_id="no-capabilities", auth_method=AuthMethod.MANAGEMENT_KEY, roles=(), capabilities=())
    try:
        yield client, runtime, {"Authorization": f"Bearer {credential}"}, {"Authorization": f"Bearer {limited.credential}"}, {"Authorization": f"Bearer {denied.credential}"}
    finally:
        runtime.close()



def operation_map(client):
    document = client.get("/openapi.json").json()
    return {operation["operationId"]: operation for path, item in document["paths"].items()
            if path.startswith("/api/management/v1")
            for method, operation in item.items() if method in {"get", "put", "post", "patch", "delete"}}


def _api(name, models):
    return {"name": name, "type": "api", "enabled": True, "protocol": "openai-chat",
            "baseUrl": "https://upstream.invalid", "apiKey": "isolated-test",
            "models": [{"real": model, "alias": model} for model in models]}


@pytest.fixture
def enabled(domain_client, request):  # noqa: F811
    from src.openai.channel.registration import register_factories
    state_db.init()
    request.addfinalizer(state_db.close)
    register_factories()

    def seed(cfg):
        cfg["channels"] = [_api("Official", ["MiniMax-M2.7"]), _api("Reseller", ["minimax-m2.7", "glm-5.3"])]
        cfg["modelRegistry"] = {"enabled": True}
        cfg.setdefault("modelCenter", {})["disabledModels"] = ["minimax-m2.7"]
    config.update(seed)
    registry.rebuild_from_config()
    yield domain_client
    config.update(lambda cfg: cfg.update(modelRegistry={"enabled": False}))
    registry.rebuild_from_config()


def test_registry_api_reads_and_writes_rules_under_revision(enabled):
    client, _runtime, admin, read_only, denied = enabled
    assert client.get(BASE, headers=denied).status_code == 403
    read = client.get(BASE, headers=read_only)
    assert read.status_code == 200, read.text
    data = read.json()["data"]
    assert (data["enabled"], data["rules"], data["defaultEfforts"]) == (True, [], {})
    body = {"rules": [{"type": "merge", "model": "MiniMax-M2.7", "into": "minimax-m2.7-legacy"}]}
    assert client.put(BASE + "/rules", headers=read_only, json=body).status_code == 403
    missing = client.put(BASE + "/rules", headers=admin, json=body)
    assert missing.json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    stale = client.put(BASE + "/rules", headers={**admin, "If-Match": "rev_stale"}, json=body)
    assert stale.json()["error"]["code"] == "REVISION_CONFLICT"
    bad = client.put(BASE + "/rules", headers={**admin, "If-Match": data["revision"]},
                     json={"rules": [{"type": "merge", "model": "x"}]})
    assert bad.status_code == 422
    saved = client.put(BASE + "/rules", headers={**admin, "If-Match": data["revision"]}, json=body)
    assert saved.status_code == 200, saved.text
    assert saved.json()["data"]["revision"] != data["revision"]
    after = client.get(BASE, headers=admin).json()["data"]
    assert after["rules"] == [{"type": "merge", "model": "minimax-m2.7", "into": "minimax-m2.7-legacy",
                               "source": None, "upstreamModel": None, "pin": None}]
    assert after["revision"] == saved.json()["data"]["revision"]
    # A rename keeps the model's global switch.
    assert config.get()["modelCenter"]["disabledModels"] == ["minimax-m2.7-legacy"]


def test_default_effort_api_validates_model_and_level(enabled):
    client, _runtime, admin, _read_only, _denied = enabled
    revision = client.get(BASE, headers=admin).json()["data"]["revision"]
    url = BASE + "/models/{}/default-effort"
    assert client.put(url.format("glm-5.3"), headers={**admin, "If-Match": revision},
                      json={"effort": "huge"}).status_code == 422
    unknown = client.put(url.format("no-such-model"), headers={**admin, "If-Match": revision}, json={"effort": "low"})
    assert unknown.status_code == 404
    saved = client.put(url.format("glm-5.3"), headers={**admin, "If-Match": revision}, json={"effort": "low"})
    assert saved.status_code == 200, saved.text
    assert client.get(BASE, headers=admin).json()["data"]["defaultEfforts"] == {"glm-5.3": "low"}
    cleared = client.put(url.format("glm-5.3"), headers={**admin, "If-Match": saved.json()["data"]["revision"]},
                         json={"effort": None})
    assert cleared.status_code == 200
    assert client.get(BASE, headers=admin).json()["data"]["defaultEfforts"] == {}


def test_registry_writes_are_refused_while_the_registry_is_off(domain_client):  # noqa: F811
    client, _runtime, admin, read_only, _denied = domain_client
    before = client.get(BASE, headers=admin).json()["data"]
    assert before["enabled"] is True
    assert client.put(BASE + "/enabled", headers=read_only, json={"enabled": False}).status_code == 403
    assert client.put(BASE + "/enabled", headers=admin, json={"enabled": False}).json()["error"]["code"] == "CONFIRMATION_REQUIRED"
    assert client.put(BASE + "/enabled", headers={**admin, "If-Match": "rev_stale"}, json={"enabled": False}).json()["error"]["code"] == "REVISION_CONFLICT"
    toggled = client.put(BASE + "/enabled", headers={**admin, "If-Match": before["revision"]}, json={"enabled": False})
    assert toggled.status_code == 200, toggled.text
    data = client.get(BASE, headers=admin).json()["data"]
    assert data["enabled"] is False
    assert data["revision"] == toggled.json()["data"]["revision"]
    refused = client.put(BASE + "/rules", headers={**admin, "If-Match": data["revision"]}, json={"rules": []})
    assert refused.json()["error"]["code"] == "UNSUPPORTED_VALUE"
    re_enabled = client.put(BASE + "/enabled", headers={**admin, "If-Match": data["revision"]}, json={"enabled": True})
    assert re_enabled.status_code == 200
    assert client.get(BASE, headers=admin).json()["data"]["enabled"] is True




def test_reasoning_flags_are_not_effort_levels():
    from src import model_metadata
    assert model_metadata.normalize_metadata({"reasoning": True, "thinking": "true"}) == {}
    assert model_metadata.normalize_metadata({"reasoning": ["low", "High"]}) == {"reasoningEfforts": ["low", "high"]}
