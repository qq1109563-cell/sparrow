"""Exact search/retired-AG route delta and reviewed System Settings goldens."""
from __future__ import annotations

import asyncio
import csv
import inspect
from pathlib import Path

import pytest
from fastapi.routing import APIRoute

import server
from src.management_api.routers import search
from src.management_auth import Capability
from src.management_control import ManagementError
from src.tests.test_search_management import api, memory, ctx

FIXTURES = Path(__file__).parent / "fixtures/management_api"
with (FIXTURES / "search-operation-manifest.tsv").open(encoding="utf-8", newline="") as handle:
    SEARCH_ROWS = list(csv.DictReader(handle, delimiter="\t"))
SEARCH_OPERATIONS = {row["operationId"]: (row["method"], row["path"]) for row in SEARCH_ROWS}
REMOVED_TG_OPERATIONS = {
    "createTelegramApproval",
    "getTelegramApproval",
    "getTelegramOAuthPreferences",
    "getTelegramStatsPreferences",
    "updateTelegramOAuthPreferences",
    "updateTelegramStatsPreferences",
}
RETIRED_AG_OPERATIONS = {
    "getAntigravityMediaSettings": ("GET", "/api/management/v1/antigravity/media-settings"),
    "updateAntigravityMediaSettings": ("PATCH", "/api/management/v1/antigravity/media-settings"),
    "addAntigravityMediaModel": ("POST", "/api/management/v1/antigravity/media-models/image"),
    "renameAntigravityMediaModel": ("PATCH", "/api/management/v1/antigravity/media-models/image/{modelId}"),
    "removeAntigravityMediaModel": ("DELETE", "/api/management/v1/antigravity/media-models/image/{modelId}"),
}
def test_exact_search_route_methods_paths_and_retired_ag_absence():
    document = server.app.openapi()
    methods = {"get", "patch", "put", "post", "delete"}
    actual = {operation["operationId"]: (method.upper(), path)
              for path, item in document["paths"].items() if path.startswith("/api/management/v1")
              for method, operation in item.items() if method in methods}
    search_ops = {key: value for key, value in actual.items() if value[1].startswith("/api/management/v1/search")}
    assert len(SEARCH_ROWS) == len(SEARCH_OPERATIONS) == 11
    assert search_ops == SEARCH_OPERATIONS
    for path, item in document["paths"].items():
        if not path.startswith("/api/management/v1/search/backends/{"):
            continue
        assert "{backendId}" in path and "{backend_id}" not in path
        for method, operation in item.items():
            if method in methods:
                assert [p["name"] for p in operation.get("parameters", []) if p["in"] == "path"] == ["backendId"]
    assert set(RETIRED_AG_OPERATIONS).isdisjoint(actual)
    assert {path for _, path in RETIRED_AG_OPERATIONS.values()}.isdisjoint(document["paths"])
    assert len({path for _, path in SEARCH_OPERATIONS.values()}) == 9
    assert len({path for _, path in RETIRED_AG_OPERATIONS.values()}) == 3
    manifest = (FIXTURES / "production-operation-ids.txt").read_text().splitlines()
    active_manifest = [operation_id for operation_id in manifest if operation_id not in REMOVED_TG_OPERATIONS]
    assert len(manifest) == len(set(manifest)) == 305
    assert len(active_manifest) == len(set(active_manifest)) == 299
    assert set(active_manifest) == set(actual)


def test_search_capability_mapping_is_exact_and_executable(ctx):
    from dataclasses import replace
    routes = {route.operation_id: route for route in search.router.routes if isinstance(route, APIRoute)}
    assert set(routes) == set(SEARCH_OPERATIONS)
    assert {row["operationId"]: row["secretWriteFields"] for row in SEARCH_ROWS if row["secretWriteFields"]} == {
        "createSearchBackend": "apiKeys,addApiKeys,removeKeyIndices",
        "updateSearchBackend": "apiKeys,addApiKeys,removeKeyIndices",
    }
    for row in SEARCH_ROWS:
        dependencies = [dep.call for dep in routes[row["operationId"]].dependant.dependencies
                        if dep.name == "context"]
        assert len(dependencies) == 1
        guard = dependencies[0]
        declared = inspect.getclosurevars(guard).nonlocals["capability"]
        assert declared.value == row["capability"]
        for grant in Capability:
            context = replace(ctx, actor=replace(ctx.actor, capabilities=frozenset({grant})))
            if grant == declared:
                assert asyncio.run(guard(context)) is context
            else:
                with pytest.raises(ManagementError, match="Required management capability"):
                    asyncio.run(guard(context))


@pytest.mark.parametrize("operation_id", ["createSearchBackend", "updateSearchBackend"])
@pytest.mark.parametrize("field", ["apiKeys", "addApiKeys", "removeKeyIndices"])
def test_search_conditional_secret_permission_matches_manifest(api, ctx, operation_id, field):
    from dataclasses import replace
    from src.management_api.dependencies import get_management_context
    client, headers, _, app = api
    writer = replace(ctx, actor=replace(ctx.actor, capabilities=frozenset({Capability.READ, Capability.WRITE})))
    app.dependency_overrides[get_management_context] = lambda: writer
    method, path = SEARCH_OPERATIONS[operation_id]
    body = {field: []}
    if method == "POST":
        body["type"] = "tavily"
    else:
        path = path.replace("{backendId}", "tavily")
    response = client.request(method, path, json=body, headers=headers)
    assert response.status_code == 403
    assert response.json()["error"]["code"] == "CAPABILITY_DENIED"
