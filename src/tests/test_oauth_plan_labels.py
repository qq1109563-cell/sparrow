"""Subscription display labels preserve provider boundaries and raw account data."""
from __future__ import annotations

from copy import deepcopy

import pytest

from src.oauth.plan_labels import openai_plan_label, xai_plan_label


OPENAI_PLANS = [
    ("free", "Free"),
    ("go", "Go"),
    ("plus", "Plus"),
    ("prolite", "Pro 100"),
    ("pro", "Pro 200"),
    ("promax", "Pro 500"),
    ("chatgpt_pro", "Pro 200"),
    ("team", "Business"),
    ("self_serve_business_usage_based", "Business"),
    ("self_serve_business_prolite", "Business Premium"),
    ("business", "Enterprise"),
    ("enterprise", "Enterprise"),
    ("ent26", "Enterprise"),
    ("enterprise_cbp_usage_based", "Enterprise"),
    ("enterprise_cbp_automation", "Enterprise (Automation)"),
    ("edu", "Edu"),
    ("edu_plus", "Edu Plus"),
    ("edu_pro", "Edu Pro"),
    ("unknown", "Unknown"),
]


