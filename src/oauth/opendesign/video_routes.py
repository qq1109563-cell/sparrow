"""OpenDesign asynchronous video route handlers wired into /v1/videos/*."""
from __future__ import annotations

import asyncio
import json
import os
import time
import uuid
from typing import Any

from fastapi.responses import JSONResponse, Response

from ... import (
    apikey_guard,
    auth,
    concurrency,
    config,
    errors,
    image_catalog,
    media_cache,
    media_config,
    media_db,
    model_state,
    state_db,
)
from ...async_owned import await_owned
from . import common, media


def configured_video_models() -> list[str]:
    configured = media_config.model_map("video")
    if "opendesign" in configured:
        values = list(configured["opendesign"])
    else:
        values = list(media_config.VIDEO_DEFAULT_MODELS.get("opendesign", []))
    for account in config.get().get("oauthAccounts") or []:
        if account.get("provider") == "opendesign":
            values.extend(media_config.account_models(account, "video"))
    return list(dict.fromkeys(values))


def is_opendesign_video_model(model: str | None) -> bool:
    return bool(model and model in configured_video_models())


def _select_video_sources(model: str, *, requested_model: str, key_name: str) -> list[image_catalog.ImageSource]:
    return [
        src for src in image_catalog.sources(kind="video")
        if src.provider == "opendesign"
        and src.model == model
        and src.available_for(requested_model)
        and auth.channel_allowed(key_name, src.key)
    ]


def _video_ttl() -> int:
    try:
        val = int(media_config.settings("video").get("jobTtlSeconds") or 10800)
        return val if val > 0 else 10800
    except (TypeError, ValueError):
        return 10800


def _video_timeout() -> float:
    try:
        val = float(media_config.settings("video").get("requestTimeoutSeconds") or 180.0)
        return val if val > 0 else 180.0
    except (TypeError, ValueError):
        return 180.0


async def handle_video_create(
    body: dict[str, Any],
    *,
    action: str,
    key_name: str,
    allowed_models: list[str],
    model: str,
    requested_model: str,
) -> Response:
    if allowed_models and model not in allowed_models and requested_model not in allowed_models:
        apikey_guard.mark_error("forbidden_model", requested_model)
        return errors.json_error_openai(403, errors.ErrTypeOpenAI.PERMISSION, "model is not allowed for this API key")

    if block := apikey_guard.restriction(key_name):
        return apikey_guard.http_response(block)

    candidates = _select_video_sources(model, requested_model=requested_model, key_name=key_name)
    if not candidates:
        if not model_state.is_global_enabled(model):
            return errors.json_error_openai(403, errors.ErrTypeOpenAI.PERMISSION, "video model is disabled")
        return errors.json_error_openai(
            503,
            errors.ErrTypeOpenAI.SERVER,
            f"no available OpenDesign OAuth account for video model {model!r}",
        )

    prompt = str(body.get("prompt") or "").strip()
    if not prompt:
        return errors.json_error_openai(400, errors.ErrTypeOpenAI.INVALID_REQUEST, "prompt is required", param="prompt")

    started = time.monotonic()
    idempotency_key = str(uuid.uuid4())
    status_code, error_type = 503, "unavailable"
    msg = "all OpenDesign video accounts are busy or unavailable"
    log_id = None
    pending_fields = None

    def start_call() -> None:
        nonlocal log_id
        log_id = media_db.start_call(
            request_id=str(uuid.uuid4()),
            api_key_name=key_name,
            provider="opendesign",
            media_type="video",
            action=action,
            model=model,
            prompt=prompt,
            size=str(body.get("size") or "") or None,
            aspect_ratio=str(body.get("ratio") or body.get("aspect_ratio") or "") or None,
            resolution=str(body.get("resolution") or "") or None,
            media_duration_seconds=common.number(body.get("duration") or body.get("seconds")),
        )

    try:
        await await_owned(asyncio.to_thread(start_call))
        for source in candidates:
            effect_key = source.state_key or source.key
            if not await concurrency.try_acquire(effect_key):
                continue
            try:
                try:
                    res = await media.submit_video_task(
                        source, body, action=action, idempotency_key=idempotency_key, timeout_sec=_video_timeout(),
                    )
                except common.OpenDesignError as exc:
                    if exc.status_code not in (401, 403):
                        raise
                    status_code, error_type, msg = 403, exc.kind, str(exc)
                    continue
                elapsed_ms = int((time.monotonic() - started) * 1000)
                public_id = f"odvid_{res['task_id']}"
                ttl = _video_ttl()
                state_db.xai_video_job_save(
                    public_id,
                    channel_key=source.key,
                    api_key_name=key_name,
                    model=model,
                    ttl_seconds=ttl,
                    state_key=source.state_key,
                    requested_model=requested_model,
                )
                account_key = source.key.removeprefix("oauth:")
                pending_fields = dict(
                    status="pending",
                    account_key=account_key,
                    account_email=source.label,
                    model=res.get("model") or model,
                    upstream_request_id=public_id,
                    upstream_status="queued",
                    progress=0.0,
                    request_duration_ms=elapsed_ms,
                    media_duration_seconds=common.number(res.get("duration")),
                    http_status=200,
                    expires_at=time.time() + ttl,
                )
                return JSONResponse(
                    status_code=200,
                    content={
                        "request_id": public_id,
                        "status": "pending",
                        "model": res.get("model") or model,
                        "provider": "opendesign",
                    },
                )
            finally:
                concurrency.release(effect_key)
    except ValueError:
        status_code, error_type, msg = 400, "invalid_request", "invalid OpenDesign video request"
    except common.OpenDesignError as exc:
        status_code = (
            400 if exc.status_code in (400, 422)
            else 413 if exc.status_code == 413
            else 403 if exc.status_code in (401, 403)
            else 503
        )
        error_type, msg = exc.kind, str(exc)
    except Exception:
        status_code, error_type, msg = 503, "unavailable", "OpenDesign video submission unavailable"
    finally:
        if log_id is not None:
            elapsed_ms = int((time.monotonic() - started) * 1000)
            fields = pending_fields or dict(
                status="failed", duration_ms=elapsed_ms, request_duration_ms=elapsed_ms,
                error_type=error_type, error_message=msg, http_status=status_code,
            )
            await await_owned(asyncio.to_thread(media_db.finish_call, log_id, **fields))
    err_type = {
        400: errors.ErrTypeOpenAI.INVALID_REQUEST,
        413: errors.ErrTypeOpenAI.INVALID_REQUEST,
        403: errors.ErrTypeOpenAI.PERMISSION,
    }
    return errors.json_error_openai(status_code, err_type.get(status_code, errors.ErrTypeOpenAI.SERVER), msg)


async def handle_video_result(
    request_id: str,
    *,
    binding: dict[str, Any],
    key_name: str,
    allowed_models: list[str],
) -> Response:
    channel_key = str(binding.get("channel_key") or "")
    model = str(binding.get("model") or "")
    req_model = str(binding.get("requested_model") or model)
    if allowed_models and model not in allowed_models and req_model not in allowed_models:
        apikey_guard.mark_error("forbidden_model", req_model or model)
        return errors.json_error_openai(403, errors.ErrTypeOpenAI.PERMISSION, "model is not allowed for this API key")
    upstream_task_id = request_id.removeprefix("odvid_")
    source = next(
        (
            src for src in image_catalog.sources(kind="video")
            if src.provider == "opendesign"
            and src.key == channel_key
            and src.model == model
            and (not binding.get("state_key") or src.state_key == binding.get("state_key"))
        ),
        None,
    )
    if source is None or not auth.channel_allowed(key_name, channel_key):
        return errors.json_error_openai(
            503,
            errors.ErrTypeOpenAI.SERVER,
            "the OpenDesign OAuth account for this video task is unavailable",
        )
    if block := apikey_guard.restriction(key_name):
        return apikey_guard.http_response(block)

    effect_key = source.state_key or source.key
    if not await concurrency.try_acquire(effect_key):
        return errors.json_error_openai(
            503,
            errors.ErrTypeOpenAI.SERVER,
            "the OpenDesign OAuth account for this video task is at capacity",
        )
    try:
        cfg = media_config.settings("video")
        existing_log = await asyncio.to_thread(media_db.get_by_upstream_request_id, request_id)
        has_cache = False
        if existing_log:
            try:
                paths = json.loads(existing_log.get("cache_paths") or "[]")
                has_cache = any(isinstance(p, str) and os.path.exists(p) for p in paths)
            except Exception:
                has_cache = False
        want_download = bool(cfg.get("cacheEnabled", True)) and not has_cache
        polled = await media.poll_video_task(
            source,
            upstream_task_id,
            download_content=want_download,
            timeout_sec=_video_timeout(),
        )
    except ValueError:
        return errors.json_error_openai(503, errors.ErrTypeOpenAI.SERVER, "OpenDesign video task unavailable")
    except common.OpenDesignError as exc:
        code = exc.status_code or 502
        await await_owned(asyncio.to_thread(
            media_db.update_job,
            request_id,
            status=None,
            last_polled_at=time.time(),
            error_type=exc.kind,
            error_message=str(exc),
            http_status=code,
        ))
        return errors.json_error_openai(code, errors.ErrTypeOpenAI.SERVER, str(exc))
    finally:
        concurrency.release(effect_key)

    state = polled.get("status", "pending")

    def publish_result() -> None:
        saved_path = None
        published = False
        try:
            cache_fields: dict[str, Any] = {}
            if state == "completed" and polled.get("bytes"):
                try:
                    ext = media_cache.extension_for(
                        media_type="video",
                        mime=str(polled.get("content_type") or "video/mp4"),
                        source_url=str(polled.get("url") or ""),
                        preferred="mp4",
                    )
                    saved_path = media_cache.write_bytes(
                        polled["bytes"],
                        cfg=cfg,
                        provider="opendesign",
                        media_type="video",
                        action="generate",
                        extension=ext,
                        index=0,
                    )
                    cache_fields = {
                        "cached_media_count": 1,
                        "image_count": 1,
                        "media_bytes": len(polled["bytes"]),
                        "cache_paths": [saved_path],
                    }
                    media_cache.cleanup(media_cache.cache_root(cfg), cfg)
                except Exception:
                    pass

            log_status = "success" if state == "completed" else "failed" if state == "failed" else "pending"
            published = media_db.update_job(
                request_id,
                status=log_status,
                model=polled.get("model") or model,
                upstream_status=polled.get("upstream_status") or state,
                progress=float(polled.get("progress") or 0),
                media_duration_seconds=common.number(polled.get("duration")),
                error_type=("upstream_failed" if state == "failed" else None),
                error_message=polled.get("error"),
                http_status=200,
                last_polled_at=time.time(),
                **cache_fields,
            )

        finally:
            if saved_path and not published:
                try:
                    os.unlink(saved_path)
                except OSError:
                    pass

    try:
        await await_owned(asyncio.to_thread(publish_result))
    except Exception:
        return errors.json_error_openai(503, errors.ErrTypeOpenAI.SERVER, "OpenDesign video result unavailable")

    payload: dict[str, Any] = {
        "request_id": request_id,
        "status": "done" if state == "completed" else state,
        "progress": polled.get("progress", 0),
        "model": polled.get("model") or model,
        "provider": "opendesign",
    }
    if state == "completed":
        video_obj: dict[str, Any] = {"duration": polled.get("duration")}
        if polled.get("url"):
            video_obj["url"] = polled["url"]
        payload["video"] = video_obj
    if polled.get("error"):
        payload["error"] = {"message": polled["error"]}
    return JSONResponse(status_code=200, content=payload)
