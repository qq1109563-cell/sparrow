from __future__ import annotations

import io
import json
import os as _ap_os
import sys as _ap_sys
import zipfile

_ap_sys.path.insert(0, _ap_os.path.dirname(_ap_os.path.dirname(_ap_os.path.dirname(_ap_os.path.abspath(__file__)))))
from src.tests import _isolation
_isolation.isolate()


def _import_modules():
    root = _ap_os.path.dirname(_ap_os.path.dirname(_ap_os.path.dirname(_ap_os.path.abspath(__file__))))
    if root not in _ap_sys.path:
        _ap_sys.path.insert(0, root)
    from src import config, oauth_manager, state_db
    from src.oauth import openai as openai_provider
    from src.oauth.openai_import import parse_openai_import_payload
    return {
        "config": config,
        "oauth_manager": oauth_manager,
        "state_db": state_db,
        "openai_provider": openai_provider,
        "parse_openai_import_payload": parse_openai_import_payload,
    }


class ApiRecorder:
    def __init__(self):
        self.calls = []

    def __call__(self, method, data=None):
        self.calls.append((method, dict(data) if data else {}))
        return {"ok": True, "result": {"file_path": "imports/test.json"}}

    def by(self, method):
        return [d for m, d in self.calls if m == method]

    def last(self, method):
        items = self.by(method)
        return items[-1] if items else None


def _setup(m):
    m["state_db"].init()

    def _reset(c):
        c.setdefault("oauth", {})["mockMode"] = True
        c["oauthAccounts"] = []
    m["config"].update(_reset)
    m["state_db"].init()


def _zip_bytes(files: dict[str, object]) -> bytes:
    bio = io.BytesIO()
    with zipfile.ZipFile(bio, "w") as zf:
        for name, obj in files.items():
            zf.writestr(name, json.dumps(obj))
    return bio.getvalue()


def test_parse_cpa_zip_multiple_json(m):
    parse = m["parse_openai_import_payload"]
    payload = _zip_bytes({
        "a@example.com.json": {"email": "a@example.com", "refresh_token": "rt_a_" + "x" * 40},
        "nested/b@example.com.json": {"email": "b@example.com", "refresh_token": "rt_b_" + "y" * 40},
        "ignore.txt": {"email": "nope@example.com", "refresh_token": "rt_nope"},
    })

    items = parse("cpa", payload, filename="CPA.zip")

    assert [x.email for x in items] == ["a@example.com", "b@example.com"]
    assert all(x.refresh_token.startswith("rt_") for x in items)


def test_parse_sub2api_export_json(m):
    parse = m["parse_openai_import_payload"]
    payload = {
        "accounts": [
            {
                "platform": "openai",
                "type": "oauth",
                "credentials": {"email": "a@example.com", "refresh_token": "rt_a_" + "x" * 40},
            },
            {
                "platform": "anthropic",
                "type": "oauth",
                "credentials": {"email": "skip@example.com", "refresh_token": "rt_s_" + "x" * 40},
            },
            {
                "platform": "openai",
                "type": "apikey",
                "credentials": {"email": "skip2@example.com", "refresh_token": "rt_s2_" + "x" * 40},
            },
        ]
    }

    items = parse("sub2api", json.dumps(payload), filename="sub2api-import.json")

    assert len(items) == 1
    assert items[0].email == "a@example.com"
