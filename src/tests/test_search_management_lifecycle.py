"""Direct regressions for search management lifecycle and source deletion."""
from __future__ import annotations

import copy

from src import search_service
from src.management_api.dependencies import get_management_context
from src.management_auth import Capability
from src.tests.test_search_management import api, memory, control, ctx, row


def test_delete_api_requires_write_and_cas_preserves_other_sources_and_legacy(api, memory, control, ctx):
    from dataclasses import replace
    client, headers, _, app = api
    memory.value["anysearch"] = {"apiKey": "shared-legacy-key"}
    memory.value["oauthAccounts"] = [{"provider": "openai", "email": "keep@example.test", "enabled": False, "access_token": "keep-token"}]
    control.add_backend(ctx, {"type": "anysearch", "id": "duplicate", "apiKeys": ["shared-legacy-key"]})
    before = copy.deepcopy(memory.value)
    revision = control.get(ctx)["revision"]
    path = "/api/management/v1/search/backends/anysearch"
    assert client.delete(path, headers=headers).status_code == 422
    assert client.delete(path, headers={**headers, "If-Match": "rev_stale"}).status_code == 409
    reader = replace(ctx, actor=replace(ctx.actor, capabilities=frozenset({Capability.READ})))
    app.dependency_overrides[get_management_context] = lambda: reader
    assert client.delete(path, headers={**headers, "If-Match": revision}).status_code == 403
    writer = replace(ctx, actor=replace(ctx.actor, capabilities=frozenset({Capability.WRITE})))
    app.dependency_overrides[get_management_context] = lambda: writer
    result = client.delete(path, headers={**headers, "If-Match": revision})
    assert result.status_code == 204 and not result.content
    assert result.headers["cache-control"] == "no-store"
    saved = search_service.settings()
    assert "anysearch" not in [v["id"] for v in saved["backends"]]
    assert row(saved, "duplicate")["apiKeys"] == ["shared-legacy-key"]
    assert memory.value["anysearch"] == before["anysearch"]
    assert memory.value["oauthAccounts"] == before["oauthAccounts"]
    for backend_id in [v["id"] for v in saved["backends"]]:
        revision = control.get(ctx)["revision"]
        assert client.delete("/api/management/v1/search/backends/" + backend_id, headers={**headers, "If-Match": revision}).status_code == 204
    assert search_service.settings()["backends"] == []
    assert memory.value["search"]["backends"] == []
    assert memory.value["anysearch"] == before["anysearch"]
