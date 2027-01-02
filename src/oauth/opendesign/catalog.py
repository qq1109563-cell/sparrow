"""OpenDesign model catalog (seed + live /v1/models discovery, output caps & rate table)."""
from __future__ import annotations

from typing import Any

from . import common

# Seed chat models from @magpie-community/opencode-opendesign-auth (models.mjs).
CHAT_MODELS: dict[str, dict[str, Any]] = {
    "claude-haiku-5.5": {"name": "Claude Haiku 5.5", "context": 1_000_000, "output": 132_000, "input": ("image", "file"), "cost": "low", "capability": "standard", "efforts": ("low", "high", "max")},
    "deepseek-v4-flash": {"name": "DeepSeek V4 Flash", "context": 1_048_000, "output": 232_000, "input": (), "cost": "medium", "capability": "standard", "efforts": ("low", "high", "max")},
    "deepseek-v4-flash-vision-exp": {"name": "DeepSeek V4 Flash Vision (exp)", "context": 1_048_000, "output": 232_000, "input": ("image",), "cost": "medium", "capability": "standard", "efforts": ("low", "high", "max")},
    "deepseek-v4-pro": {"name": "DeepSeek V4 Pro", "context": 1_048_000, "output": 232_000, "input": (), "cost": "high", "capability": "advanced", "efforts": ("low", "high", "max")},
    "deepseek-v4.1-flash": {"name": "DeepSeek V4.1 Flash", "context": 1_048_000, "output": 232_000, "input": ("image",), "cost": "low", "capability": "advanced", "efforts": ("none", "low", "high", "max")},
    "deepseek-v4.1-flash-1214": {"name": "DeepSeek V4.1 Flash 1214", "context": 1_048_000, "output": 232_000, "input": ("image",), "cost": "low", "capability": "advanced", "efforts": ("none", "low", "high", "max")},
    "deepseek-v4.1-flash-eco": {"name": "DeepSeek V4.1 Flash Eco", "context": 1_048_000, "output": 232_000, "input": ("image",), "cost": "low", "capability": "advanced", "efforts": ("none", "low", "high", "max")},
    "deepseek-v4.1-flash-eco-1214": {"name": "DeepSeek V4.1 Flash Eco 1214", "context": 1_048_000, "output": 328_000, "input": ("image",), "cost": "low", "capability": "advanced", "efforts": ("none", "low", "high", "max")},
    "glm-5.3-flash": {"name": "GLM 5.3 Flash", "context": 1_048_000, "output": 131_072, "input": ("image", "video"), "cost": "low", "capability": "advanced", "efforts": ("low", "high", "max")},
    "glm-5.3-flashx": {"name": "GLM 5.3 FlashX", "context": 1_000_000, "output": 232_000, "input": ("image", "file", "video"), "cost": "medium", "capability": "advanced", "efforts": ("low", "high", "max")},
    "gpt-6-luna": {"name": "GPT-6 Luna", "context": 1_050_000, "output": 304_000, "input": ("image", "file"), "cost": "low", "capability": "standard", "efforts": ()},
    "kimi-k2.7-code": {"name": "Kimi K2.7 Code", "context": 262_000, "output": 262_000, "input": ("image",), "cost": "medium", "capability": "advanced", "efforts": ("low", "high", "max")},
    "mimo-v2.6-flash": {"name": "MiMo V2.6 Flash", "context": 1_048_000, "output": 232_000, "input": ("image", "audio", "video"), "cost": "low", "capability": "standard", "efforts": ("low", "high", "max")},
    "mimo-v2.6-pro": {"name": "MiMo V2.6 Pro", "context": 1_048_000, "output": 232_000, "input": ("image", "audio", "video"), "cost": "medium", "capability": "advanced", "efforts": ("low", "high", "max")},
}

# Verified output token caps where amr-link rejects the catalog's higher context_budget.
OUTPUT_CAPS: dict[str, int] = {
    "glm-5.3-flash": 131_072,
    "gemini-3.8-flash": 65_536,
}

# Design Plan allowance deduction multipliers (rates.mjs).
RATES: dict[str, float] = {
    "claude-haiku-5.5": 4,
    "deepseek-v4-flash": 1,
    "deepseek-v4-flash-vision-exp": 1,
    "deepseek-v4-pro": 1,
    "deepseek-v4.1-flash": 0.42,
    "deepseek-v4.1-flash-1214": 0.42,
    "deepseek-v4.1-flash-eco": 0.27,
    "deepseek-v4.1-flash-eco-1214": 0.27,
    "glm-5.3-flash": 1,
    "gpt-6-luna": 4,
    "hy4-flash": 1,
    "hy4-preview": 1,
    "hy4.1-flash": 1,
    "kimi-k2.7-code": 1,
    "kimi-k3.2-flash": 0.6,
    "mimo-v2.6-flash": 4,
    "mimo-v2.6-pro": 4,
    "minimax-m3.1-flash": 1,
    "minimax-m4": 1,
}

IMAGE_SEED_MODELS: tuple[str, ...] = (
    "seedream-5.5",
    "seedream-5.0",
    "seedream-5.0-pro",
    "seedream-5.0-flash",
    "nano-banana-2",
    "nano-banana-2-lite",
    "gpt-image-2",
    "gpt-image-2.6-flare",
    "gpt-image-2.6-sunburst",
)

VIDEO_SEED_MODELS: tuple[str, ...] = (
    "doubao-seedance-2-6-261215",
    "doubao-seedance-2-5-260628",
    "doubao-seedance-2-5-flash-261115",
    "doubao-seedance-2-0-260128",
    "wan-2.7",
    "magi-2",
)

_IMAGE_KINDS = {"image", "images", "image_generation", "image_generations", "image_edit", "image_edits"}
_VIDEO_KINDS = {"video", "videos", "video_generation", "video_generations"}


def _is_media_only_row(row: dict[str, Any]) -> bool:
    arch = row.get("architecture") if isinstance(row.get("architecture"), dict) else {}
    modalities = row.get("modalities") if isinstance(row.get("modalities"), dict) else {}
    outputs = {row[k].strip().lower() for k in ("output_modality", "kind", "type") if isinstance(row.get(k), str)}
    for values in (
        row.get("output_modalities"), row.get("outputModalities"), arch.get("output_modalities"),
        modalities.get("output"), row.get("supportedGenerationMethods"),
    ):
        if isinstance(values, list):
            outputs.update(v.strip().lower() for v in values if isinstance(v, str))
    if outputs & {"text", "chat", "completion", "responses", "generatecontent", "streamgeneratecontent"}:
        return False
    model_id = str(row.get("id") or "").strip()
    return (
        model_id in IMAGE_SEED_MODELS or model_id in VIDEO_SEED_MODELS
        or bool(outputs & (_IMAGE_KINDS | _VIDEO_KINDS | {"generateimages", "generatevideos"}))
    )


def _record_from(model_id: str, raw: dict[str, Any] | None = None) -> dict[str, Any]:
    seed = CHAT_MODELS.get(model_id) or {}
    meta = (raw or {}).get("metadata") if isinstance((raw or {}).get("metadata"), dict) else {}
    ctx = common.number(meta.get("context_limit")) or seed.get("context") or 200_000
    out_raw = common.number(meta.get("context_budget")) or seed.get("output") or 32_000
    cap = OUTPUT_CAPS.get(model_id)
    out_tokens = int(min(out_raw, cap)) if cap else int(out_raw)
    efforts = list(seed.get("efforts") or ())
    can_disable = "none" in efforts
    capability = str(meta.get("capability") or seed.get("capability") or "").strip().lower()
    thinking = bool(efforts) or capability == "advanced"
    arch = (raw or {}).get("architecture") if isinstance((raw or {}).get("architecture"), dict) else {}
    raw_inputs = arch.get("input_modalities")
    live_inputs = [x for x in (raw_inputs if isinstance(raw_inputs, list) else []) if isinstance(x, str) and x != "text"]
    inputs = list(dict.fromkeys(["text", *seed.get("input", ()), *live_inputs]))
    name = str(seed.get("name") or (raw or {}).get("name") or model_id)
    rec: dict[str, Any] = {
        "id": model_id,
        "displayName": name,
        "name": name,
        "inputModalities": inputs,
        "outputModalities": ["text"],
        "contextWindow": int(ctx),
        "maxOutputTokens": out_tokens,
        "supportsToolCall": True,
        "supportsThinking": thinking,
        "canDisableThinking": can_disable,
        "reasoningEfforts": [e for e in efforts if e != "none"],
        "modalities": {"input": inputs, "output": ["text"]},
    }
    if model_id in RATES:
        rec["quotaMultiplier"] = RATES[model_id]
    return rec


def seed_records() -> list[dict[str, Any]]:
    return [_record_from(mid) for mid in CHAT_MODELS]


def fetch_models_sync(account: dict, *, account_key: str = "", timeout: float = 20.0) -> list[dict[str, Any]]:
    """Fetch live chat models entitled to this account from amr-link /v1/models."""
    key = common.runtime_key_of(account)
    if not key:
        return seed_records()
    ws = common.workspace_id_of(account)
    status, body = common.request_json(
        common.LINK_BASE,
        "/models",
        key=key,
        workspace_id=ws,
        account_key=account_key,
        stage="models",
        timeout=timeout,
    )
    if status in (401, 403):
        raise common.OpenDesignError("models", status_code=status, detail=common.said(body, "unauthorized"))
    if not (200 <= status < 300) or not isinstance(body, dict):
        raise common.OpenDesignError("models", status_code=status, detail=common.said(body, f"HTTP {status}"))
    rows = body.get("data") if isinstance(body.get("data"), list) else []
    records: list[dict[str, Any]] = []
    seen: set[str] = set()
    for row in rows:
        if not isinstance(row, dict):
            continue
        try:
            mid = common.text(row.get("id"), "model id", required=True)
            if mid in seen or _is_media_only_row(row):
                continue
            record = _record_from(mid, row)
        except (ValueError, TypeError, OverflowError):
            continue
        seen.add(mid)
        records.append(record)
    return records or seed_records()
