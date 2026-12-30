from __future__ import annotations

import ast
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse
from unittest.mock import Mock

import pytest
from fastapi.testclient import TestClient

from src.management_api.routers.oauth import router as oauth_router
from src.management_api.routers.oauth_support import get_oauth_control_dependency
from src.management_auth import AuthMethod
from src.management_control import BoundedAuditSink, ManagementError, ManagementErrorCode
from src.management_control.oauth import (
    CompleteOAuthLoginCommand,
    CreateOAuthAccountCommand,
    JsonCredential,
    ManualCredential,
    OAuthProvider,
    PageSpec,
    RefreshTokenCredential,
)
from src.tests.management_oauth_fakes import build_control
from src.tests.test_management_api_foundation import bearer, build_app, create_session


ACCOUNT_ID = "openai:admin@example.test:workspace-1"
INVALID_ID = "claude:invalid@example.test"


def oauth_app(tmp_path):
    app, runtime, _ = build_app(tmp_path)
    control, backend = build_control()
    app.include_router(oauth_router, prefix="/api/management/v1")
    app.dependency_overrides[get_oauth_control_dependency] = lambda: control
    app.openapi_schema = None
    return app, runtime, control, backend


def auth_client(tmp_path):
    app, runtime, control, backend = oauth_app(tmp_path)
    client = TestClient(app)
    client.__enter__()
    token = create_session(client)
    return client, bearer(token), runtime, control, backend


ROUTE_REQUESTS = [
    ("GET", "/oauth/accounts", None, {}),
    ("POST", "/oauth/accounts", {"credential": {"kind": "manual", "provider": "claude", "email": "new@example.test", "accessToken": "access", "refreshToken": "refresh"}}, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}", None, {}),
    ("PATCH", f"/oauth/accounts/{ACCOUNT_ID}", {"enabled": True}, {}),
    ("DELETE", f"/oauth/accounts/{ACCOUNT_ID}", None, {"If-Match": "revision"}),
    ("PUT", "/oauth/account-order", {"accountIds": [ACCOUNT_ID, INVALID_ID]}, {"If-Match": "revision"}),
    ("POST", "/oauth/login-flows", {"provider": "openai"}, {}),
    ("POST", "/oauth/login-flows/wbflow_invalid/poll", {"flowSecret": "invalid-secret-value"}, {}),
    ("POST", "/oauth/login-flows/wbflow_invalid/cancel", {"flowSecret": "invalid-secret-value"}, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/workbuddy", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/workbuddy/actions/refresh-status", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/workbuddy/action-plans", {"action": "checkin"}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/workbuddy/actions/execute", {"planToken": "wbaction_invalid.invalid"}, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/workbuddy/action-records", None, {}),
    ("PATCH", f"/oauth/accounts/{ACCOUNT_ID}/workbuddy/settings", {"autoCheckin": False}, {}),
    ("GET", "/oauth/workbuddy/settings", None, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/zhipu", None, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/zhipu/reset-status", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/zhipu/project-flows", None, {}),
    ("POST", "/oauth/login-flows/zhflow_invalid/zhipu/project", {"flowSecret": "invalid-secret-value", "organizationId": "", "projectId": ""}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/zhipu/action-plans", {"action": "opportunity", "resetType": "TOKENS_LIMIT"}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/zhipu/actions/execute", {"planToken": "zhaction_invalid.invalid"}, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/qoder", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/qoder/actions/refresh-status", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/qoder/actions/checkin", None, {}),
    ("PATCH", f"/oauth/accounts/{ACCOUNT_ID}/qoder/settings", {"autoCheckin": False}, {}),
    ("POST", "/oauth/login-flows/qdflow_invalid/qoder-device/confirm", {"flowSecret": "invalid-secret-value", "revision": "0" * 64}, {}),
    ("POST", "/oauth/login-flows/qdflow_invalid/qoder-device/regenerate", {"flowSecret": "invalid-secret-value", "revision": "0" * 64}, {}),
    ("POST", "/oauth/login-flows/oflow_invalid/complete", {"flowSecret": "invalid-secret-value", "code": "code", "state": "state"}, {}),
    ("POST", "/oauth/imports/preview", {"format": "openai", "payload": "[]"}, {}),
    ("POST", "/oauth/imports/oimport_invalid/commit", {"importSecret": "invalid-secret-value", "decisions": []}, {}),
    ("GET", "/oauth/invalid-accounts", None, {}),
    ("POST", "/oauth/invalid-accounts/delete-plan", {"all": True}, {}),
    ("POST", "/oauth/invalid-accounts/delete", {"planToken": "odelete_invalid.invalid"}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/actions/refresh-token", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/actions/refresh-usage", None, {}),
    ("POST", "/oauth/actions/refresh-usage", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/actions/reset-quota-plan", {}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/actions/reset-quota", {"planToken": "oquota_invalid.invalid"}, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/openai/reset-credits", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/claude-reset/plans", {"program": "cedar_ember"}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/claude-reset/execute", {"planToken": "claude_invalid.invalid"}, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/antigravity", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/antigravity/actions/refresh-status", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/antigravity/reset/plans", {"resetId": "fixture-reset"}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/antigravity/reset/execute", {"planToken": "agreset_invalid.invalid"}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/actions/clear-errors", None, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/actions/clear-affinity", None, {}),
    ("POST", "/oauth/actions/clear-errors", None, {}),
    ("GET", f"/oauth/accounts/{ACCOUNT_ID}/models", None, {}),
    ("PATCH", f"/oauth/accounts/{ACCOUNT_ID}/models", {"modelIds": ["gpt-alpha"], "disabled": True}, {}),
    ("PATCH", f"/oauth/accounts/{ACCOUNT_ID}/models/settings", {"modelId": "gpt-alpha", "maxContextDefault": True}, {}),
    ("POST", f"/oauth/accounts/{ACCOUNT_ID}/models/actions/sync", None, {}),
    ("GET", "/oauth/settings", None, {}),
    ("PATCH", "/oauth/settings", {"cchMode": "dynamic"}, {}),
]


def request(client, method, path, body, headers):
    return client.request(
        method,
        "/api/management/v1" + path,
        json=body,
        headers=headers,
    )


