"""OpenDesign (open-design.ai) Cloud shared HTTP helpers, error types, and secret scrubbing."""
from __future__ import annotations

import json
import math
import os
import re
from typing import Any
from urllib.parse import urlparse

from ... import network

CONTROL_BASE = "https://amr-api.open-design.ai"
LINK_ORIGIN = "https://amr-link.open-design.ai"
LINK_BASE = f"{LINK_ORIGIN}/v1"
MEDIA_BASE = f"{LINK_ORIGIN}/api/v1/media"

CLI_VERSION = "0.1.4"
USER_AGENT = "opencode-opendesign-auth/1.0.0"
MAX_RESPONSE_BYTES = 2 * 1024 * 1024

_SECRET_RE = re.compile(r"(vela_ctrl_|sk-amr-)\S+")

SAID_CODES: dict[str, str] = {
    "subscription_inactive": "订阅未生效（subscription_inactive）",
    "reset_busy": "另一笔重置正在进行（reset_busy）",
    "reset_card_use_limit_reached": "这张重置卡已达到使用上限（reset_card_use_limit_reached）",
}


class OpenDesignError(RuntimeError):
    """Structured OpenDesign upstream/protocol error with secret-scrubbed message."""

    def __init__(
        self,
        stage: str,
        *,
        kind: str = "upstream",
        status_code: int = 0,
        code: str | None = None,
        detail: str = "",
        retryable: bool | None = None,
    ):
        self.stage = stage
        self.kind = kind
        self.status_code = int(status_code or 0)
        self.code = code
        self.auth_error = self.status_code in (401, 403) or kind in ("auth_failed", "unauthorized")
        if retryable is None:
            self.retryable = kind in ("network", "timeout") or self.status_code in (429, 500, 502, 503, 504)
        else:
            self.retryable = bool(retryable)
        fallback = f"HTTP {self.status_code}" if self.status_code else kind
        clean = scrub_secrets(detail or code or fallback)
        super().__init__(f"OpenDesign {stage}: {clean}")


def scrub_secrets(value: Any) -> str:
    text_val = str(value or "")
    return _SECRET_RE.sub(r"\1…", text_val)


def text(value: Any, field: str = "", *, required: bool = False, maximum: int = 4096) -> str:
    if value is None:
        if required:
            raise ValueError(f"Missing required OpenDesign field: {field}")
        return ""
    if not isinstance(value, str):
        if required:
            raise ValueError(f"Invalid OpenDesign field: {field}")
        return ""
    out = value.strip()
    if required and not out:
        raise ValueError(f"Empty required OpenDesign field: {field}")
    if len(out) > maximum:
        raise ValueError(f"OpenDesign field too long: {field}")
    return out


def number(value: Any) -> float | None:
    if isinstance(value, bool) or value is None or not isinstance(value, (int, float, str)):
        return None
    try:
        parsed = float(value)
    except (TypeError, ValueError, OverflowError):
        return None
    if not math.isfinite(parsed):
        return None
    return parsed


def runtime_key_of(account: dict | None) -> str:
    if not isinstance(account, dict):
        return ""
    raw = str(account.get("access_token") or account.get("runtime_key") or account.get("runtimeKey") or "").strip()
    if raw.startswith("vela_ctrl_"):
        return ""
    return raw


def control_key_of(account: dict | None) -> str:
    if not isinstance(account, dict):
        return ""
    for key in ("control_key", "controlKey", "control"):
        raw = str(account.get(key) or "").strip()
        if raw:
            return raw
    access = str(account.get("access_token") or "").strip()
    return access if access.startswith("vela_ctrl_") else ""


def workspace_id_of(account: dict | None) -> str:
    if not isinstance(account, dict):
        return ""
    return str(account.get("workspace_id") or account.get("workspaceId") or "").strip()


def _has_control_char(value: str) -> bool:
    return any(ord(ch) < 0x20 or ord(ch) == 0x7F for ch in value)


def workspace_headers(workspace_or_account: str | dict | None) -> dict[str, str]:
    """Return OpenDesign workspace routing header (`x-vela-workspace-id` only)."""
    if isinstance(workspace_or_account, dict):
        raw = str(workspace_or_account.get("workspace_id") or workspace_or_account.get("workspaceId") or "")
    else:
        raw = str(workspace_or_account or "")
    if raw and _has_control_char(raw):
        raise ValueError("Invalid OpenDesign workspace id")
    ws = raw.strip()
    return {"x-vela-workspace-id": ws} if ws else {}


def safe_activation_url(value: Any) -> str:
    if isinstance(value, str) and ("\\" in value or _has_control_char(value)):
        raise ValueError("Unrecognized OpenDesign activation URL")
    url = text(value, "activationUrl", required=True, maximum=4096)
    parsed = urlparse(url)
    host = (parsed.hostname or "").lower()
    allowed = host == "open-design.ai" or host.endswith(".open-design.ai")
    if parsed.scheme != "https" or parsed.username or parsed.password or parsed.port not in (None, 443) or not allowed:
        raise ValueError("Unrecognized OpenDesign activation URL")
    return url


def said(body: Any, fallback: str = "upstream error") -> str:
    raw = None
    if isinstance(body, dict):
        err = body.get("error")
        if isinstance(err, dict):
            raw = err.get("message") or err.get("code")
        elif isinstance(err, str):
            raw = err
        if not raw:
            raw = body.get("message") or body.get("__text")
    elif isinstance(body, str):
        raw = body
    clean = scrub_secrets(str(raw or "").strip())
    if not clean or clean.startswith("<"):
        return fallback
    if clean in SAID_CODES:
        return SAID_CODES[clean]
    return clean[:300] + "…" if len(clean) > 300 else clean


def network_disabled() -> bool:
    from ... import config
    return os.environ.get("DISABLE_OAUTH_NETWORK_CALLS") == "1" or bool((config.get().get("oauth") or {}).get("mockMode"))


def request_json(
    base: str,
    path: str,
    *,
    key: str = "",
    method: str = "GET",
    body: Any = None,
    workspace_id: str = "",
    timeout: float = 20.0,
    account_key: str = "",
    stage: str = "request",
) -> tuple[int, Any]:
    """Perform a single bounded JSON request through Sparrow's proxy layer."""
    if base not in (CONTROL_BASE, LINK_BASE, MEDIA_BASE, LINK_ORIGIN) or not path.startswith("/"):
        raise OpenDesignError(stage, kind="invalid_url", retryable=False)
    seconds = number(timeout)
    if seconds is None:
        raise OpenDesignError(stage, kind="invalid_timeout", retryable=False)
    if network_disabled():
        raise OpenDesignError(stage, kind="disabled", detail="OAuth network calls disabled")
    headers: dict[str, str] = {
        "Accept": "application/json",
        "User-Agent": USER_AGENT,
        **workspace_headers(workspace_id),
    }
    if key:
        headers["Authorization"] = f"Bearer {key}"
    kwargs: dict[str, Any] = {}
    if body is not None:
        headers["Content-Type"] = "application/json"
        kwargs["json"] = body
    channel_tag = f"oauth:{account_key}" if account_key else "oauth:opendesign:login"
    try:
        with network.sync_client(
            timeout=min(300.0, max(0.5, seconds)),
            follow_redirects=False,
            proxy_purpose="oauth_opendesign",
            proxy_channel=channel_tag,
        ) as client:
            with client.stream(method, base + path, headers=headers, **kwargs) as resp:
                status = resp.status_code
                raw = bytearray()
                for chunk in resp.iter_bytes():
                    raw.extend(chunk)
                    if len(raw) > MAX_RESPONSE_BYTES:
                        raise OpenDesignError(stage, kind="too_large", status_code=status, detail="response too large")
    except OpenDesignError:
        raise
    except Exception as exc:
        raise OpenDesignError(stage, kind="network", detail=str(exc), retryable=True) from None
    text_body = raw.decode("utf-8", errors="replace").strip()
    if not text_body:
        return status, None
    try:
        return status, json.loads(text_body)
    except ValueError:
        return status, {"__text": scrub_secrets(text_body)[:2048]}
