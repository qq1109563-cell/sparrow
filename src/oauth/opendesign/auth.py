"""OpenDesign CLI device authorization, workspace pinning, and credential normalization."""
from __future__ import annotations

import hashlib
import socket
import time
from datetime import datetime, timezone
from urllib.parse import quote

from . import common

ACCOUNT_FIELDS = (
    "uid",
    "control_key",
    "workspace_id",
    "default_workspace_id",
    "workspace_name",
    "label",
    "credential_mode",
    "membership_tier",
    "auth_method",
)


def utc_text(timestamp: float) -> str:
    return datetime.fromtimestamp(timestamp, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def identity(account: dict) -> str:
    """Stable account identity; supports multi-workspace pinning per account."""
    uid = common.text(account.get("uid"), "uid")
    email = common.text(account.get("email"), "email")
    if uid:
        base = quote(uid, safe="")
        # Reserve email:<address> and key-<digest> even for unusual user IDs.
        if uid == "email" or uid.startswith("key-"):
            base = f"%{ord(uid[0]):02X}" + base[1:]
    elif email:
        base = "email:" + quote(email, safe="")
    else:
        key = common.runtime_key_of(account) or common.control_key_of(account)
        if not key:
            raise ValueError("OpenDesign account requires uid, email, or runtime key")
        base = "key-" + hashlib.sha256(key.encode("utf-8")).hexdigest()[:12]
    ws = common.workspace_id_of(account)
    if ws:
        return f"{base}:{quote(ws, safe='')}"
    return base


def normalize_credential(value: dict, *, source: str = "import") -> dict:
    """Normalize device-login or JSON/API-key OpenDesign credentials into Sparrow account shape."""
    if not isinstance(value, dict):
        raise ValueError("OpenDesign credential must be an object")
    declared = str(value.get("provider") or value.get("type") or "opendesign").strip().lower()
    if declared not in ("opendesign", ""):
        raise ValueError("Credential belongs to another provider")
    auth = value.get("auth") if isinstance(value.get("auth"), dict) else value
    user = value.get("user") if isinstance(value.get("user"), dict) else value

    runtime_key = ""
    control_key = (
        common.text(auth.get("control_key"), "control_key", maximum=32768)
        or common.text(auth.get("controlKey"), "controlKey", maximum=32768)
        or common.text(auth.get("control"), "control", maximum=32768)
    )
    for field in ("access_token", "runtime_key", "runtimeKey", "api_key", "apiKey", "access", "key"):
        candidate = common.text(auth.get(field), field, maximum=32768)
        if candidate.startswith("vela_ctrl_"):
            control_key = control_key or candidate
        elif (
            candidate.startswith("sk-amr-")
            and candidate.removeprefix("sk-amr-").strip()
            and not any(ch.isspace() or ord(ch) < 0x20 or ord(ch) == 0x7F for ch in candidate)
        ):
            runtime_key = runtime_key or candidate
    if not runtime_key:
        raise ValueError("OpenDesign credential requires a runtime key (sk-amr-…)")

    email = common.text(user.get("email") or value.get("email"), "email")
    uid = (
        common.text(user.get("uid"), "uid")
        or common.text(user.get("id"), "id")
        or common.text(user.get("appUserId"), "appUserId")
        or common.text(value.get("uid"), "uid")
    )
    ws_obj = value.get("workspace") if isinstance(value.get("workspace"), dict) else {}
    workspace_id = common.text(value.get("workspace_id") or value.get("workspaceId") or ws_obj.get("id"), "workspace_id")
    workspace_name = common.text(value.get("workspace_name") or value.get("workspaceName") or ws_obj.get("name"), "workspace_name")
    membership_tier = common.text(value.get("membership_tier") or value.get("membershipTier"), "membership_tier")
    credential_mode = "oauth" if control_key else "api_key"

    who = email or uid or ("opendesign-" + hashlib.sha256(runtime_key.encode("utf-8")).hexdigest()[:8])
    default_label = f"{who} · {workspace_name or workspace_id}" if workspace_id else who
    label = common.text(value.get("label"), "label") or default_label

    entry: dict = {
        "provider": "opendesign",
        "type": "opendesign",
        "access_token": runtime_key,
        "refresh_token": "",
        "expired": "",
        "control_key": control_key,
        "email": email,
        "uid": uid,
        "workspace_id": workspace_id,
        "workspace_name": workspace_name,
        "label": label,
        "credential_mode": credential_mode,
        "membership_tier": membership_tier,
        "auth_method": "device_code" if source == "login" and control_key else source,
    }
    default_id = common.text(value.get("default_workspace_id"), "default_workspace_id")
    if default_id and not workspace_id:
        entry["default_workspace_id"] = default_id
    if source == "login":
        entry["last_refresh"] = utc_text(time.time())
    identity(entry)
    return entry


def list_workspaces_sync(control_key: str, *, account_key: str = "") -> list[dict[str, str]]:
    status, body = common.request_json(
        common.CONTROL_BASE,
        "/api/v1/workspaces",
        key=control_key,
        account_key=account_key,
        stage="workspaces",
    )
    if not (200 <= status < 300):
        raise common.OpenDesignError("workspaces", status_code=status, detail=common.said(body, f"HTTP {status}"))
    items = body.get("items") if isinstance(body, dict) else None
    if not isinstance(items, list):
        raise common.OpenDesignError("workspaces", kind="invalid_data", detail="unexpected workspaces response")
    out: list[dict[str, str]] = []
    for item in items:
        if not isinstance(item, dict):
            continue
        ws_id = common.text(item.get("workspaceId"), "workspaceId")
        if ws_id:
            out.append({"id": ws_id, "name": common.text(item.get("workspaceName"), "workspaceName")})
    return out


def choose_workspace_sync(control_key: str, wanted: str, *, account_key: str = "") -> dict[str, str]:
    target = common.text(wanted, "workspace", required=True)
    workspaces = list_workspaces_sync(control_key, account_key=account_key)
    if len({w["id"] for w in workspaces}) != len(workspaces):
        raise common.OpenDesignError("workspaces", kind="ambiguous_workspace", detail="Duplicate workspace ID")
    by_id = [w for w in workspaces if w["id"] == target]
    matches = by_id or [w for w in workspaces if w["name"].casefold() == target.casefold()]
    if len(matches) == 1:
        return matches[0]
    listing = ", ".join(f"{w['name']} ({w['id']})" if w["name"] else w["id"] for w in workspaces) or "none"
    if len(matches) > 1:
        raise common.OpenDesignError(
            "workspaces",
            kind="ambiguous_workspace",
            detail=f"有多个工作区叫「{target}」，请使用工作区 ID 重新登录：{listing}",
            retryable=False,
        )
    raise common.OpenDesignError(
        "workspaces",
        kind="workspace_not_found",
        detail=f"该账号没有工作区「{target}」，可用工作区：{listing}",
        retryable=False,
    )


def current_workspace_sync(control_key: str, *, pin: str = "", account_key: str = "") -> dict[str, str]:
    status, body = common.request_json(
        common.CONTROL_BASE,
        "/api/v1/workspaces/current",
        key=control_key,
        workspace_id=pin,
        account_key=account_key,
        stage="workspace_current",
    )
    if not (200 <= status < 300):
        raise common.OpenDesignError("workspace_current", status_code=status, detail=common.said(body, f"HTTP {status}"))
    data = body if isinstance(body, dict) else {}
    tier = common.text(data.get("personalMembershipTier"), "personalMembershipTier")
    if pin:
        return {"id": pin, "active_id": pin, "selected_id": pin, "tier": tier}
    active = common.text(data.get("activeWorkspaceId"), "activeWorkspaceId")
    chosen = common.text(data.get("workspaceId"), "workspaceId")
    ws_id = active or chosen
    if not ws_id:
        raise common.OpenDesignError("workspace_current", kind="invalid_data", detail="the account has no active workspace")
    return {"id": ws_id, "active_id": active or chosen, "selected_id": chosen or active, "tier": tier}


def start_login_sync(*, workspace: str | None = None) -> dict:
    host_name = (socket.gethostname() or "").strip() or "sparrow-host"
    status, body = common.request_json(
        common.CONTROL_BASE,
        "/api/v1/cli/device-authorizations",
        method="POST",
        body={"cliVersion": common.CLI_VERSION, "host": host_name, "profile": "prod"},
        stage="device_start",
    )
    if not (200 <= status < 300) or not isinstance(body, dict):
        raise common.OpenDesignError("device_start", status_code=status, detail=common.said(body, "no device authorization"))
    try:
        device_id = common.text(body.get("deviceId"), "deviceId", required=True)
        device_secret = common.text(body.get("deviceSecret"), "deviceSecret", required=True)
        auth_url = common.safe_activation_url(body.get("activationUrl"))
    except ValueError as exc:
        raise common.OpenDesignError("device_start", kind="invalid_data", status_code=status, detail=str(exc)) from None
    poll_interval = common.number(body.get("pollIntervalSeconds"))
    expires_raw = common.text(body.get("expiresAt"), "expiresAt")
    return {
        "device_id": device_id,
        "device_secret": device_secret,
        "user_code": common.text(body.get("userCode"), "userCode"),
        "auth_url": auth_url,
        "poll_interval": int(poll_interval) if poll_interval and poll_interval > 0 else 2,
        "expires_at": expires_raw,
        "wanted_workspace": common.text(workspace, "workspace"),
        "status": "pending",
    }


def poll_login_sync(payload: dict) -> dict:
    device_id = common.text(payload.get("device_id"), "device_id", required=True)
    device_secret = common.text(payload.get("device_secret"), "device_secret", required=True)
    status, body = common.request_json(
        common.CONTROL_BASE,
        f"/api/v1/cli/device-authorizations/{quote(device_id, safe='')}/token",
        method="POST",
        body={"deviceSecret": device_secret},
        stage="device_poll",
    )
    data = body if isinstance(body, dict) else {}
    state = str(data.get("status") or "").strip().lower()
    if status == 404 or state in ("expired", "canceled", "cancelled", "denied", "rejected"):
        payload["status"] = "expired" if state == "expired" or status == 404 else "failed"
        return payload
    if status == 401:
        payload["status"] = "expired"
        return payload
    if status >= 400 and status not in (428, 429):
        raise common.OpenDesignError("device_poll", status_code=status, detail=common.said(data, f"HTTP {status}"))
    pending = state in ("pending", "waiting", "authorization_pending", "slow_down")
    if state and not pending and state not in ("approved", "authorized", "completed", "ready", "success", "succeeded", "ok"):
        payload["status"] = "failed"
        return payload
    runtime_key = control_key = ""
    if 200 <= status < 300 and not pending:
        user = data.get("user") if isinstance(data.get("user"), dict) else {}
        runtime_key = common.text(data.get("runtimeKey") or user.get("runtimeKey"), "runtimeKey", maximum=32768)
        control_key = common.text(data.get("controlKey") or user.get("controlKey"), "controlKey", maximum=32768)
    if runtime_key and control_key:
        raw_entry: dict = {
            "provider": "opendesign",
            "access_token": runtime_key,
            "control_key": control_key,
            "email": common.text(user.get("email"), "email"),
            "uid": common.text(user.get("id") or user.get("appUserId"), "uid"),
        }
        wanted = common.text(payload.get("wanted_workspace"), "wanted_workspace")
        if wanted:
            ws = choose_workspace_sync(control_key, wanted)
            raw_entry["workspace_id"] = ws["id"]
            raw_entry["workspace_name"] = ws["name"]
        else:
            try:
                cur = current_workspace_sync(control_key)
                raw_entry["default_workspace_id"] = cur["id"]
                if cur.get("tier"):
                    raw_entry["membership_tier"] = cur["tier"]
            except common.OpenDesignError:
                pass
        payload["entry"] = normalize_credential(raw_entry, source="login")
        payload["status"] = "ready"
        return payload

    if not state and status in (202, 428, 429):
        pending = True
    payload["status"] = "pending" if pending else "failed"
    return payload


def refresh_sync(account: dict) -> dict:
    """OpenDesign runtime/control keys are non-expiring; return current runtime key."""
    token = common.runtime_key_of(account)
    if not token:
        raise common.OpenDesignError("refresh", kind="auth_failed", status_code=401, detail="missing runtime key")
    return {
        "access_token": token,
        "refresh_token": "",
        "expired": "",
    }
