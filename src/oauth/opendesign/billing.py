"""OpenDesign Design Plan 5h/7d allowance windows, wallet balance, and reset cards."""
from __future__ import annotations

import time
from datetime import datetime, timezone
from typing import Any
from urllib.parse import quote

from . import auth, common

HOUR = 3600
WEEK = 7 * 24 * HOUR
_CARD_OVER = {"used", "expired", "revoked", "canceled", "cancelled", "rejected", "failed"}


def _iso_time(value: Any) -> str | None:
    if value is None or isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        ts = float(value) / 1000.0 if abs(value) >= 1e11 else float(value)
        try:
            return datetime.fromtimestamp(ts, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
        except (OSError, OverflowError, ValueError):
            return None
    raw = str(value).strip()
    if not raw:
        return None
    try:
        dt = datetime.fromisoformat(raw.replace("Z", "+00:00"))
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")
    except ValueError:
        return None


def _credit_count(value: Any) -> float | None:
    if isinstance(value, bool) or value is None:
        return None
    if isinstance(value, (int, float)):
        n = common.number(value)
        return n if n is not None and n >= 0 else None
    s = str(value).strip()
    if not s:
        return None
    n = common.number(s)
    return n if n is not None and n >= 0 else None


def _window_label(seconds: int) -> str:
    if seconds <= 0:
        return "额度窗口"
    if seconds % WEEK == 0:
        return f"{(seconds // WEEK) * 7} 天额度"
    if seconds % (24 * HOUR) == 0:
        return f"{seconds // (24 * HOUR)} 天额度"
    if seconds % HOUR == 0:
        return f"{seconds // HOUR} 小时额度"
    return f"{max(1, round(seconds / 60))} 分钟额度"


def _parse_windows(plan: dict | None) -> list[dict[str, Any]]:
    if not isinstance(plan, dict):
        return []
    raw_windows = plan.get("windows")
    if not isinstance(raw_windows, list):
        return []
    out: list[dict[str, Any]] = []
    for item in raw_windows:
        if not isinstance(item, dict):
            continue
        used = _credit_count(item.get("usedCredits"))
        limit = _credit_count(item.get("limitCredits"))
        if used is None or limit is None:
            continue
        pct = 100.0 if limit == 0 else round(used / limit * 100.0, 1)
        raw_span = common.number(item.get("durationSeconds"))
        if raw_span is None or raw_span < 0:
            span: int | float = 0
        elif float(raw_span).is_integer():
            span = int(raw_span)
        else:
            span = float(raw_span)
        out.append({
            "span_seconds": span,
            "label": _window_label(int(span)),
            "used_credits": used,
            "limit_credits": limit,
            "utilization": pct,
            "resets_at": _iso_time(item.get("resetsAt")),
        })
    out.sort(key=lambda w: w["span_seconds"])
    return out


def _plan_name(summary: dict | None, fallback_tier: str = "") -> str:
    tier = common.text((summary or {}).get("membershipTier"), "membershipTier") or common.text(fallback_tier, "tier")
    if not tier:
        return "Open Design"
    return f"Design Plan {tier[0].upper()}{tier[1:]}"


def _fetch_available_reset_cards(control_key: str, *, account_key: str = "") -> dict[str, Any] | None:
    path = "/api/v1/reset-cards?limit=100&tab=available"
    suffix = ""
    visited: set[str] = set()
    items: list[Any] = []
    for _ in range(10):
        visited.add(suffix)
        try:
            status, body = common.request_json(
                common.CONTROL_BASE, path + suffix, key=control_key,
                account_key=account_key, stage="reset_cards", timeout=15.0,
            )
        except common.OpenDesignError as exc:
            if exc.auth_error:
                raise
            return None
        if status in (401, 403):
            raise common.OpenDesignError("reset_cards", kind="auth_failed", status_code=status)
        if not (200 <= status < 300) or not isinstance(body, dict) or not isinstance(body.get("items"), list):
            return None
        items.extend(body["items"])
        if body.get("hasMore") is False:
            break
        cursor = body.get("nextCursor") or body.get("cursor")
        page = body.get("nextPage")
        if cursor and type(cursor) in (str, int):
            suffix = "&cursor=" + quote(str(cursor), safe="")
        elif page and type(page) in (str, int):
            suffix = "&page=" + quote(str(page), safe="")
        else:
            break
        if suffix in visited:
            break
    now = time.time()
    cards: list[dict[str, Any]] = []
    seen: set[str] = set()
    for item in items:
        if not isinstance(item, dict):
            continue
        cid = common.text(item.get("id"), "card id")
        state = common.text(item.get("state"), "card state").lower()
        if not cid or cid in seen or state in _CARD_OVER:
            continue
        expires_at = _iso_time(item.get("expiresAt"))
        if expires_at:
            try:
                if datetime.fromisoformat(expires_at.replace("Z", "+00:00")).timestamp() <= now:
                    continue
            except ValueError:
                pass
        seen.add(cid)
        cards.append({"id": cid, "expires_at": expires_at, "label": common.text(item.get("sourceLabel"), "sourceLabel")})
    cards.sort(key=lambda c: c.get("expires_at") or "9999")
    return {
        "count": len(cards),
        "soonest_expires_at": cards[0]["expires_at"] if cards else None,
    }


def fetch_usage_sync(account: dict, *, account_key: str = "") -> dict[str, Any]:
    """Read OpenDesign 5h/7d Design Plan allowance windows, wallet balance, and reset card count."""
    control_key = common.control_key_of(account)
    if not control_key:
        return {
            "provider": "opendesign",
            "supported": False,
            "error": "API Key 模式无法读取 Design Plan 额度，请使用设备码账号登录。",
            "windows": [],
            "observed_at": int(time.time() * 1000),
        }
    pin = common.workspace_id_of(account)
    ws = auth.current_workspace_sync(control_key, pin=pin, account_key=account_key)
    ws_id = ws["id"]

    p_status, p_body = common.request_json(
        common.CONTROL_BASE,
        f"/api/v1/workspaces/{quote(ws_id, safe='')}/billing/preflight",
        key=control_key,
        account_key=account_key,
        stage="preflight",
    )
    if p_status in (401, 403):
        raise common.OpenDesignError("usage", kind="auth_failed", status_code=p_status, detail="OpenDesign 登录已失效，请重新登录")
    if not (200 <= p_status < 300) or not isinstance(p_body, dict):
        raise common.OpenDesignError("usage", status_code=p_status, detail=common.said(p_body, f"HTTP {p_status}"))

    summary_body: dict | None = None
    try:
        s_status, s_body = common.request_json(
            common.CONTROL_BASE,
            "/api/v1/billing/summary",
            key=control_key,
            workspace_id=ws_id,
            account_key=account_key,
            stage="billing_summary",
            timeout=15.0,
        )
        if s_status in (401, 403):
            raise common.OpenDesignError("billing_summary", kind="auth_failed", status_code=s_status)
        if 200 <= s_status < 300 and isinstance(s_body, dict):
            summary_body = s_body
    except common.OpenDesignError as exc:
        if exc.auth_error:
            raise

    plan_obj = p_body.get("codingPlan") if isinstance(p_body.get("codingPlan"), dict) else None
    windows = _parse_windows(plan_obj)
    balance_usd = common.number(p_body.get("balanceUsd"))
    if balance_usd is None and summary_body:
        balance_usd = common.number(summary_body.get("balanceUsd"))

    snapshot: dict[str, Any] = {
        "provider": "opendesign",
        "supported": True,
        "workspace_id": ws_id,
        "plan": _plan_name(summary_body, ws.get("tier", "")),
        "eligible": None if plan_obj is None else bool(plan_obj.get("eligible", True)),
        "balance_usd": round(balance_usd, 4) if balance_usd is not None else None,
        "windows": windows,
        "observed_at": int(time.time() * 1000),
    }

    # Map 5h/7d windows into standard Claude/OpenAI-compatible keys so existing
    # quota monitor, auto-pause, and UI meters work seamlessly out of the box.
    for w in windows:
        span = w["span_seconds"]
        entry = {
            "utilization": w["utilization"],
            "resets_at": w["resets_at"],
            "used_credits": w["used_credits"],
            "limit_credits": w["limit_credits"],
            "label": w["label"],
        }
        if span == 5 * HOUR and "five_hour" not in snapshot:
            snapshot["five_hour"] = entry
        elif span == 7 * 24 * HOUR and "seven_day" not in snapshot:
            snapshot["seven_day"] = entry

    if summary_body:
        until = _iso_time(summary_body.get("subscriptionCurrentPeriodEnd"))
        if until:
            snapshot["subscription_end"] = until
        if common.text(summary_body.get("subscriptionStatus"), "subscriptionStatus"):
            snapshot["renew"] = "off" if summary_body.get("subscriptionCancelAtPeriodEnd") else "auto"

    reset_cards = _fetch_available_reset_cards(control_key, account_key=account_key)
    if reset_cards is not None:
        snapshot["reset_cards"] = reset_cards

    if plan_obj is not None and plan_obj.get("eligible") is False:
        snapshot["notice"] = "该账号暂无 Design Plan 额度，请求将走钱包余额。"

    return snapshot
