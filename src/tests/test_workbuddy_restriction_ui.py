"""Account restriction appears consistently and clears through existing controls."""
import time
from types import SimpleNamespace

import pytest

from src import cooldown, oauth_manager
from src.management_control.oauth import OAuthAccountFilter
from src.providers.workbuddy_errors import ACCOUNT_RESTRICTED_MESSAGE
from src.management_control.models import ModelCenterControl, ModelFilters, ModelKind, ModelSourceRef, ModelSourceType
from src.tests.test_workbuddy_actions import action_env
from src.tests.test_workbuddy_lifecycle import account







