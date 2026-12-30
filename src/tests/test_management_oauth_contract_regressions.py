from __future__ import annotations

import asyncio
import copy
import json
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from threading import Barrier
from urllib.parse import parse_qs, urlparse

import pytest
from fastapi.testclient import TestClient

from src.management_api.routers.oauth import router as oauth_router
from src.management_api.routers.oauth_support import get_oauth_control_dependency
from src.management_control import BoundedAuditSink, ManagementError, ManagementErrorCode
from src.management_control.oauth import (
    CompleteOAuthLoginCommand,
    CreateOAuthAccountCommand,
    ManualCredential,
    OAuthControl,
    OAuthProvider,
)
from src.management_control.oauth.contracts import is_sensitive_key, sanitize_text
from src.tests.management_oauth_fakes import ImmediateExecutor, InMemoryOAuthBackend, build_control
from src.tests.test_management_api_foundation import bearer, build_app, create_session
from src.tests.test_management_oauth_api import (
    ACCOUNT_ID,
    INVALID_ID,
    ROUTE_REQUESTS,
    auth_client,
    request,
)


def snapshot_backend(backend):
    return copy.deepcopy({
        "accounts": backend.accounts,
        "quota": backend.quota,
        "cooldowns": backend.cooldowns,
        "settings": backend.settings,
        "preferences": backend.preferences,
        "affinity": backend.affinity_cleared,
        "reset": backend.last_reset_idempotency_key,
        "exchange": backend.provider_exchange_count,
    })


def replace_token(response):
    assert "replacePlanToken" not in repr(response.json()["error"])
    return response.json()["conflict"]["replacePlanToken"]


def manual(email, access="access-value", refresh="refresh-value"):
    return {
        "kind": "manual",
        "provider": "claude",
        "email": email,
        "accessToken": access,
        "refreshToken": refresh,
    }


def add_cursor(backend, *, model="cursor-max", maximum=200000):
    account_id = "cursor:cursor-api-subject"
    backend.accounts.append({
        "_id": account_id,
        "provider": "cursor",
        "type": "cursor",
        "subject": "cursor-api-subject",
        "email": "cursor@example.test",
        "access_token": "cursor-access",
        "refresh_token": "cursor-refresh",
        "enabled": True,
        "models": [model],
        "model_records": [
            {
                "id": model,
                "name": "Cursor Max",
                "contextWindow": 128000,
                "contextWindowMaxMode": maximum,
            },
            {
                "id": "hidden-model",
                "name": "Hidden",
                "contextWindow": 128000,
                "contextWindowMaxMode": 200000,
            },
        ],
    })
    return account_id


