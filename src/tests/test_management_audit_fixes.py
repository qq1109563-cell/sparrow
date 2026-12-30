"""Regression cases for the seven bounded 2026-09-06 delivery-audit fixes."""
from __future__ import annotations

import copy
import time
from urllib.parse import quote

import httpx
import pytest

from src import config, log_db, state_db, status_monitor, update_checker, updater
from src.management_auth.principal import AuthMethod, ManagementPrincipal
from src.management_control import ManagementContext
from src.tests.test_management_delivery_regressions import PREFIX, actual_management


def _channel(name: str = "audit-channel") -> dict:
    return {
        "mode": "manual", "name": name, "baseUrl": "https://example.test",
        "apiKey": "audit-channel-key", "protocol": "anthropic",
        "models": [{"real": "provider/model", "alias": "provider/model"}],
    }


