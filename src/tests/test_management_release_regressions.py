"""Release regressions for declared dependencies and frozen OAuth save preflight."""
from __future__ import annotations

import copy
from pathlib import Path

import pytest
from packaging.requirements import Requirement

from src import config, oauth_manager
from src.management_control import ManagementError, ManagementErrorCode


