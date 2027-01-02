"""OpenCode Go upstream request header helpers (session ID & WAF-safe User-Agent)."""
from __future__ import annotations

import json
import os
import re
import uuid
from typing import Any
from urllib.parse import urlparse

DEFAULT_USER_AGENT_VERSION = "1.19.6"
_SEMVER_RE = re.compile(r"^\d+\.\d+\.\d+$")


def user_agent() -> str:
    raw = str(os.environ.get("OPENCODE_USER_AGENT_VERSION") or "").strip()
    version = raw if _SEMVER_RE.match(raw) else DEFAULT_USER_AGENT_VERSION
    return f"opencode/{version}"


def is_opencode_target(provider_id: str | None, url: str | None) -> bool:
    if not url:
        return str(provider_id or "").strip().lower() in ("opencode-go", "opencode_go", "opencode")
    try:
        return urlparse(url).hostname == "opencode.ai"
    except ValueError:
        return False


def _text(value: Any) -> str:
    return value.strip() if isinstance(value, str) else ""


def _extract_user_id_session(raw_user_id: Any) -> str:
    text = _text(raw_user_id)
    if text.startswith("{"):
        try:
            parsed = json.loads(text)
        except ValueError:
            return ""
        return _text(parsed.get("session_id")) if isinstance(parsed, dict) else ""
    marker = "_session_"
    if marker in text:
        tail = text.split(marker, 1)[1].strip()
        if tail:
            return tail
    return ""


def _header_text(value: Any) -> str:
    s = _text(value)
    if not s or not s.isascii() or any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in s):
        return ""
    return s


def resolve_session_id(
    request_body: dict[str, Any] | None, headers: dict[str, str] | None = None, api_key: str = "",
) -> str:
    if isinstance(headers, dict):
        for name in ("x-opencode-session", "x-claude-code-session-id", "session_id", "x-session-id"):
            for k, v in headers.items():
                if isinstance(k, str) and k.lower() == name and (val := _header_text(v)):
                    return val
    if isinstance(request_body, dict):
        for key in (
            "_parrot_opencode_session",
            "_parrot_cc_session_id",
            "prompt_cache_key",
            "session_id",
        ):
            val = _header_text(request_body.get(key))
            if val:
                return val
        meta = request_body.get("metadata")
        if isinstance(meta, dict):
            sid = _header_text(_extract_user_id_session(meta.get("user_id")))
            if sid:
                return sid
    if key_text := _text(api_key):
        return str(uuid.uuid5(uuid.NAMESPACE_URL, "https://opencode.ai/zen/go/" + key_text))
    return str(uuid.uuid4())


def apply_headers(
    headers: dict[str, str],
    *,
    provider_id: str | None,
    target_url: str | None,
    request_body: dict[str, Any] | None = None,
    protocol: str = "openai-chat",
    api_key: str = "",
) -> dict[str, str]:
    """Attach required OpenCode Go session & UA headers when targeting opencode.ai."""
    if not is_opencode_target(provider_id, target_url):
        return headers
    api_key = _text(api_key)
    session_id = resolve_session_id(request_body, headers, api_key)
    ua = ""
    replace = {"x-opencode-session", "user-agent", "x-api-key"}
    if protocol == "anthropic" and api_key:
        replace.add("authorization")
    for k in list(headers):
        if not isinstance(k, str) or k.lower() not in replace:
            continue
        value = headers.pop(k)
        if k.lower() == "user-agent" and not ua:
            ua = _text(value)
    headers["X-OpenCode-Session"] = session_id
    if not ua or ua.lower().startswith(("python", "httpx", "urllib", "openai/", "parrot/")):
        ua = user_agent()
    headers["User-Agent"] = ua

    if protocol == "anthropic" and api_key:
        headers["x-api-key"] = api_key
        if not any(isinstance(k, str) and k.lower() == "anthropic-version" for k in headers):
            headers["anthropic-version"] = "2023-06-01"
    return headers
