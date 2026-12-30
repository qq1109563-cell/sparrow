from __future__ import annotations

import asyncio
import copy
import inspect
import json
from pathlib import Path
from urllib.parse import parse_qs, urlparse

import pytest

from src.management_control import ManagementError, ManagementErrorCode
from src.management_control.oauth import (
    CompleteOAuthLoginCommand,
    CreateOAuthAccountCommand,
    ManualCredential,
    OAuthImportDecision,
    OAuthProvider,
)
from src.tests.management_oauth_fakes import build_control
from src.tests.test_management_oauth_api import ACCOUNT_ID, INVALID_ID


