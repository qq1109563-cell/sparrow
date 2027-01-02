"""OpenDesign image generation/edit & video task media plane adapter."""
from __future__ import annotations

import asyncio
import base64
import io
import ipaddress
import re
import socket
import time
import uuid
from typing import Any
from urllib.parse import quote, urljoin, urlparse

import httpx

from ... import image_artifacts, image_catalog, network
from ...providers import remote_image
from . import catalog, common

_COMPLETED = {"succeeded", "success", "completed", "done"}
_FAILED = {"failed", "error", "cancelled", "canceled", "expired"}
_RUNNING = {"running", "processing", "in_progress", "generating"}
_REDIRECT_STATUSES = {301, 302, 303, 307, 308}
_MAX_REDIRECTS = 5
_MAX_ASSET_BYTES = 50 * 1024 * 1024
_MAX_VIDEO_BYTES = 128 * 1024 * 1024


def is_source(source: Any) -> bool:
    return bool(source and getattr(source, "provider", None) == "opendesign" and str(getattr(source, "key", "")).startswith("oauth:opendesign:"))


def is_video_model(model: str | None) -> bool:
    return str(model or "").strip() in catalog.VIDEO_SEED_MODELS


def _sniff_mime(raw: bytes) -> str:
    if raw[:4] == b"\x89PNG":
        return "image/png"
    if raw[:3] == b"\xff\xd8\xff":
        return "image/jpeg"
    if len(raw) >= 12 and raw[:4] == b"RIFF" and raw[8:12] == b"WEBP":
        return "image/webp"
    return "image/png"


async def _validate_public_https_url(url: str) -> str:
    """Return a vetted connection address. Reject mixed public/private DNS answers."""
    try:
        parsed = urlparse(url)
        if (parsed.scheme != "https" or not parsed.hostname or parsed.username is not None
                or parsed.port == 0 or "%" in parsed.netloc or "\\" in url or url != url.strip()):
            raise ValueError
        host = httpx.URL(url).raw_host.decode("ascii")
        try:
            addresses = [str(ipaddress.ip_address(host))]
        except ValueError:
            rows = await asyncio.to_thread(socket.getaddrinfo, host, parsed.port or 443, 0, socket.SOCK_STREAM)
            addresses = [row[4][0] for row in rows]
        if not addresses or not all(remote_image._safe_ip(ip) for ip in addresses):
            raise ValueError
        return min(addresses, key=lambda ip: ipaddress.ip_address(ip).version)
    except (ValueError, OSError, httpx.InvalidURL) as exc:
        raise common.OpenDesignError("media", kind="invalid_url", status_code=400,
                                     detail="expected a public HTTPS media URL") from exc


def _json_body(response: httpx.Response) -> dict[str, Any]:
    try:
        body = response.json()
        if isinstance(body, dict):
            return body
    except (ValueError, RecursionError):
        pass
    raise common.OpenDesignError("media", kind="invalid_data", status_code=502, detail="invalid upstream JSON")


async def _safe_request(
    client: httpx.AsyncClient,
    method: str,
    target: str,
    *,
    key: str,
    workspace_id: str = "",
    json_body: Any = None,
    content: bytes | None = None,
    content_type: str = "",
    accept: str = "application/json",
    idempotency_key: str = "",
    auth: bool = True,
    max_bytes: int | None = None,
    limit_status: int = 502,
) -> httpx.Response:
    """Follow redirects manually and keep credentials on the original link service."""
    url = common.MEDIA_BASE + target if target.startswith("/") and not target.startswith("//") else target
    for _ in range(_MAX_REDIRECTS + 1):
        address = await _validate_public_https_url(url)
        parsed = urlparse(url)
        headers: dict[str, str] = {"Accept": accept, "User-Agent": common.USER_AGENT}
        trusted = f"{parsed.scheme}://{parsed.netloc}" == common.LINK_ORIGIN
        if auth and trusted:
            headers["Authorization"] = f"Bearer {key}"
            headers.update(common.workspace_headers(workspace_id))
            if idempotency_key:
                headers["Idempotency-Key"] = idempotency_key
        if content_type:
            headers["Content-Type"] = content_type
        kwargs: dict[str, Any] = {"headers": headers, "follow_redirects": False}
        destination = url
        if not trusted or not auth:
            # Pin untrusted hosts to avoid a second DNS lookup at connect time.
            destination = remote_image._pinned_url(url, address, parsed.port or 443)
            headers.update({"Host": httpx.URL(url).netloc.decode("ascii"), "Connection": "close"})
            kwargs["extensions"] = {"sni_hostname": httpx.URL(url).raw_host.decode("ascii")}
        if json_body is not None:
            kwargs["json"] = json_body
        elif content is not None:
            kwargs["content"] = content
        if max_bytes is None:
            resp = await client.request(method, destination, **kwargs)
            loc = resp.headers.get("location") if resp.status_code in _REDIRECT_STATUSES else None
            if not loc:
                return resp
            await resp.aclose()
        else:
            headers["Accept-Encoding"] = "identity"
            async with client.stream("GET", destination, **kwargs) as resp:
                loc = resp.headers.get("location") if resp.status_code in _REDIRECT_STATUSES else None
                if not loc:
                    if not resp.is_success or resp.headers.get("content-encoding", "identity").lower() != "identity":
                        raise common.OpenDesignError("media_download", status_code=502, detail=f"invalid media HTTP {resp.status_code}")
                    buf = io.BytesIO()
                    async for chunk in resp.aiter_bytes():
                        if buf.tell() + len(chunk) > max_bytes:
                            raise common.OpenDesignError("media_download", status_code=limit_status, detail="media too large")
                        buf.write(chunk)
                    if not buf.tell():
                        raise common.OpenDesignError("media_download", status_code=502, detail="empty media")
                    return httpx.Response(resp.status_code, content=buf.getvalue(), headers={
                        "content-type": resp.headers.get("content-type", "")})
        try:
            url = urljoin(url, loc)
        except ValueError as exc:
            raise common.OpenDesignError("media", kind="invalid_url", status_code=502, detail="invalid redirect") from exc
    raise common.OpenDesignError("media", kind="redirect_loop", detail="too many media redirects")


async def _upload_media_bytes(
    client: httpx.AsyncClient,
    raw: bytes,
    mime: str,
    *,
    key: str,
    workspace_id: str = "",
) -> str:
    """Three-step OpenDesign media upload: POST /uploads -> PUT presigned -> POST /commit."""
    def check_size() -> None:
        if not 0 < len(raw) <= _MAX_ASSET_BYTES:
            raise common.OpenDesignError("media_upload", status_code=413, detail="empty or oversized media")

    check_size()
    created = await _safe_request(
        client, "POST", "/uploads",
        key=key, workspace_id=workspace_id,
        json_body={"mime_type": mime, "size_bytes": len(raw)},
    )
    if created.status_code >= 400:
        raise common.OpenDesignError("media_upload", status_code=created.status_code, detail=created.text[:300])
    body = _json_body(created)
    data = body.get("data") if isinstance(body.get("data"), dict) else body
    asset_id = str(data.get("asset_id") or data.get("assetId") or data.get("id") or "").strip()
    upload_url = str(data.get("upload_url") or data.get("uploadUrl") or "").strip()
    if not asset_id or not upload_url.startswith("https://"):
        raise common.OpenDesignError("media_upload", kind="invalid_data", detail="missing asset_id or HTTPS upload_url")

    check_size()
    put = await _safe_request(
        client, "PUT", upload_url,
        key=key, workspace_id=workspace_id,
        content=raw, content_type=mime, accept="*/*", auth=False,
    )
    if put.status_code >= 400:
        raise common.OpenDesignError("media_upload_bytes", status_code=put.status_code, detail=f"HTTP {put.status_code}")

    committed = await _safe_request(
        client, "POST", f"/uploads/{quote(asset_id, safe='')}/commit",
        key=key, workspace_id=workspace_id, json_body={},
    )
    if committed.status_code >= 400:
        raise common.OpenDesignError("media_commit", status_code=committed.status_code, detail=committed.text[:300])
    return asset_id


def _task_state(body: dict[str, Any]) -> str:
    raw = str(body.get("status") or body.get("task_status") or body.get("state") or "").strip().lower()
    if raw in _COMPLETED:
        return "completed"
    if raw in _FAILED:
        return "failed"
    if raw in _RUNNING:
        return "in_progress"
    return "queued" if raw in {"pending", "queued", "waiting", "submitted", "created"} else "pending"


def _assets(body: dict[str, Any]) -> list[dict[str, str]]:
    for field in ("assets", "images", "data", "result", "output"):
        value = body.get(field)
        if isinstance(value, dict):
            value = [value]
        if isinstance(value, list):
            items = [asset for item in value if isinstance(item, dict) for asset in _assets(item)]
            if items:
                return items
    item = {}
    url = body.get("url") or body.get("download_url") or body.get("downloadUrl")
    if isinstance(url, str) and url.strip().startswith("https://"):
        item["url"] = url.strip()
    encoded = body.get("b64_json")
    if isinstance(encoded, str) and encoded.strip():
        item["b64_json"] = encoded.strip()
    return [item] if item else []


def _task_data(body: dict[str, Any]) -> dict[str, Any]:
    data = body.get("data")
    if not isinstance(data, dict):
        return body
    outer = {key: value for key, value in body.items() if key != "data"}
    if any(field in data for field in ("status", "task_status", "state")):
        for field in ("status", "task_status", "state"):
            outer.pop(field, None)
    return {**outer, **data}


def _edit_size(size: str | None) -> dict[str, str]:
    if not size or size.lower() == "auto":
        return {}
    if size.upper() in ("1K", "1.5K", "2K"):
        return {"size": size.upper()}
    w, h = image_artifacts.dimensions(size.lower())
    ratios = ((1, 1), (4, 3), (3, 4), (3, 2), (2, 3), (16, 9), (9, 16), (21, 9))
    x, y = min(ratios, key=lambda r: abs(w / h - r[0] / r[1]))
    edge = max(w, h)
    return {"size": "1K" if edge <= 1024 else "1.5K" if edge <= 1536 else "2K", "ratio": f"{x}:{y}"}


async def _reference_bytes(client: httpx.AsyncClient, ref: str) -> bytes:
    if not ref.startswith("data:"):
        ref = await image_artifacts.inline_local_reference(ref)
    if ref.startswith("data:"):
        return await image_artifacts.reference_bytes(ref)
    if not ref.startswith("https://"):
        raise common.OpenDesignError("media", kind="invalid_url", status_code=400, detail="expected HTTPS image")
    response = await _safe_request(client, "GET", ref, key="", auth=False, accept="image/*",
                                   max_bytes=_MAX_ASSET_BYTES, limit_status=413)
    return response.content


async def image_request(source: Any, parsed: Any, *, prompt: str, n: int, action: str, cfg: dict) -> httpx.Response:
    timeout_sec = float(cfg.get("requestTimeoutSeconds") or 240)
    deadline = asyncio.get_running_loop().time() + timeout_sec
    try:
        async with asyncio.timeout_at(deadline):
            return await _image_request(source, parsed, prompt, n, action, timeout_sec)
    except (TimeoutError, httpx.TimeoutException):
        return httpx.Response(504, json={"error": {"message": "OpenDesign image request timed out", "type": "timeout_error"}})
    except common.OpenDesignError as exc:
        status = exc.status_code or 502
        kind = "invalid_request_error" if status in (400, 413) else "upstream_error"
        return httpx.Response(status, json={"error": {"message": str(exc), "type": kind}})


async def _image_request(source: Any, parsed: Any, prompt: str, n: int, action: str, timeout_sec: float) -> httpx.Response:
    """Execute an OpenDesign image generation or async edit and return OpenAI-compatible httpx.Response."""
    _ak, account = image_catalog.current_oauth_account(source)
    key = common.runtime_key_of(account)
    if not key:
        raise ValueError("OpenDesign 账户缺少 runtime key，请重新登录")
    ws_id = common.workspace_id_of(account)

    def recheck() -> None:
        image_catalog.current_oauth_account(source, kind="image")
        if not source.available_for(getattr(parsed, "requested_model", None)):
            raise ValueError("image model/source is disabled; enable it in model center")

    recheck()
    timeout = httpx.Timeout(timeout_sec, connect=15)

    async with network.async_client(
        timeout=timeout,
        proxy_purpose="oauth_opendesign",
        proxy_channel=source.key,
        proxy_model=source.upstream,
        follow_redirects=False,
    ) as client:
        if action == "generate":
            payload: dict[str, Any] = {
                "model": source.upstream,
                "prompt": prompt,
                "n": n,
            }
            if parsed.size:
                payload["size"] = parsed.size
            if parsed.native_options.get("quality"):
                payload["quality"] = parsed.native_options["quality"]
            if parsed.response_format in ("b64_json", "url"):
                payload["response_format"] = parsed.response_format
            recheck()
            generated = await _safe_request(
                client, "POST", f"{common.LINK_BASE}/images/generations",
                key=key, workspace_id=ws_id, json_body=payload,
            )

            if generated.is_success:
                _json_body(generated)
            return generated

        # Edit path: upload references -> POST /api/v1/media/images/edits -> poll /images/tasks/{id}
        if not parsed.input_images:
            return httpx.Response(400, json={"error": {"message": "an image edit needs at least one reference image", "type": "invalid_request_error"}})
        size_options = _edit_size(parsed.size)
        asset_ids: list[str] = []
        for ref in parsed.input_images:
            raw = await _reference_bytes(client, ref)
            recheck()
            asset_ids.append(await _upload_media_bytes(client, raw, _sniff_mime(raw), key=key, workspace_id=ws_id))

        edit_payload: dict[str, Any] = {
            "model": source.upstream,
            "prompt": prompt,
            "images": asset_ids,
        }
        if n > 0:
            edit_payload["n"] = n
        edit_payload.update(size_options)
        if parsed.native_options.get("quality"):
            edit_payload["quality"] = parsed.native_options["quality"]

        recheck()
        submitted = await _safe_request(
            client, "POST", "/images/edits",
            key=key, workspace_id=ws_id,
            json_body=edit_payload,
            idempotency_key=str(uuid.uuid4()),
        )
        if submitted.status_code >= 400:
            return submitted
        sub_body = _json_body(submitted)
        sub_data = sub_body.get("data") if isinstance(sub_body.get("data"), dict) else sub_body
        task_id = str(sub_data.get("task_id") or sub_data.get("taskId") or sub_data.get("id") or "").strip()
        if not task_id:
            return httpx.Response(502, json={"error": {"message": "OpenDesign image edit returned no task_id", "type": "upstream_error"}})

        delays = (1.0, 2.0, 4.0)
        attempt = 0
        while True:
            recheck()
            polled = await _safe_request(
                client, "GET", f"/images/tasks/{quote(task_id, safe='')}",
                key=key, workspace_id=ws_id,
            )
            if polled.status_code >= 400:
                return polled
            p_body = _task_data(_json_body(polled))
            state = _task_state(p_body)
            if state == "failed":
                msg = common.said(p_body, "OpenDesign image edit failed")
                return httpx.Response(502, json={"error": {"message": msg, "type": "upstream_error"}})
            if state == "completed":
                items = []
                for asset in _assets(p_body):
                    if parsed.response_format == "url" and "url" in asset:
                        items.append({"url": asset["url"]})
                    elif "b64_json" in asset:
                        items.append({"b64_json": asset["b64_json"]})
                    else:
                        dl = await _safe_request(client, "GET", asset["url"], key="", accept="image/*",
                                                 auth=False, max_bytes=_MAX_ASSET_BYTES)
                        items.append({"b64_json": base64.b64encode(dl.content).decode("ascii")})
                if not items:
                    raise common.OpenDesignError("image_edit", status_code=502, detail="no image asset")
                return httpx.Response(200, json={"created": int(time.time()), "data": items})
            await asyncio.sleep(delays[min(attempt, len(delays) - 1)])
            attempt += 1


def _invalid(detail: str) -> common.OpenDesignError:
    return common.OpenDesignError("video_submit", kind="invalid_request", status_code=400, detail=detail)


def _video_options(body: dict[str, Any], model: str, action: str) -> dict[str, Any]:
    options: dict[str, Any] = {}
    for field in ("duration", "seconds"):
        value = body.get(field)
        if value is None:
            continue
        if type(value) is not int or value <= 0:
            raise _invalid(f"{field} must be a positive integer")
        options.setdefault("duration", value)

    sizes = {"1280x720": ("16:9", "720p"), "720x1280": ("9:16", "720p"),
             "1920x1080": ("16:9", "1080p"), "1080x1920": ("9:16", "1080p")}
    size = str(body.get("size", "")).strip().lower()
    if size and size != "auto" and size not in sizes:
        raise _invalid("unsupported video size")
    ratio, resolution = sizes.get(size, (None, None))
    ratio = body.get("ratio", body.get("aspect_ratio", ratio))
    resolution = body.get("resolution", resolution)
    if ratio is not None:
        ratio = str(ratio).strip().lower()
        if ratio not in ("auto", "adaptive") and not re.fullmatch(r"[1-9]\d{0,2}:[1-9]\d{0,2}", ratio):
            raise _invalid("invalid video ratio")
        options["ratio"] = "adaptive" if ratio == "auto" else ratio
    if resolution is not None:
        resolution = str(resolution).strip().lower()
        if not re.fullmatch(r"[1-9]\d{2,3}p", resolution):
            raise _invalid("invalid video resolution")
        options["resolution"] = resolution
    audio = body.get("generate_audio")
    if audio is not None:
        if not isinstance(audio, bool) or (model == "magi-2" and not audio):
            raise _invalid("unsupported generate_audio setting")
        if model != "magi-2":
            options["generate_audio"] = audio
    if action in ("edit", "extend"):
        for field in ("video", "video_url", "asset_id"):
            value = body.get(field)
            if isinstance(value, dict):
                value = value.get("asset_id") or value.get("url")
            if isinstance(value, str) and value.strip():
                options.update({"action": action, field: body[field]})
                break
        else:
            raise _invalid(f"{action} requires a source video")
    elif action != "generate":
        raise _invalid("unsupported video action")
    return options


async def _video_reference(client: httpx.AsyncClient, ref: Any, key: str, ws_id: str) -> str:
    if isinstance(ref, dict):
        ref = ref.get("asset_id") or ref.get("url") or ref.get("image_url")
    if not isinstance(ref, str) or not ref.strip():
        raise _invalid("invalid image reference")
    ref = ref.strip()
    if re.fullmatch(r"[A-Za-z0-9_-][A-Za-z0-9_.-]*", ref):
        return ref
    if not ref.startswith(("data:", "https://")):
        raise _invalid("expected image data, asset_id or HTTPS URL")
    try:
        raw = await _reference_bytes(client, ref)
    except ValueError as exc:
        raise _invalid("invalid image reference") from exc
    return await _upload_media_bytes(client, raw, _sniff_mime(raw), key=key, workspace_id=ws_id)


async def submit_video_task(
    source: Any,
    body: dict[str, Any],
    *,
    timeout_sec: float = 180.0,
    action: str = "generate",
    idempotency_key: str | None = None,
) -> dict[str, Any]:
    """Submit an OpenDesign video task on /api/v1/media/videos/tasks."""
    _ak, account = image_catalog.current_oauth_account(source, kind="video")
    key = common.runtime_key_of(account)
    if not key:
        raise common.OpenDesignError("video_submit", kind="auth_failed", status_code=401, detail="missing runtime key")
    ws_id = common.workspace_id_of(account)

    payload: dict[str, Any] = {
        "model": source.upstream,
        "prompt": str(body.get("prompt") or "").strip(),
    }
    if not payload["prompt"]:
        raise common.OpenDesignError("video_submit", kind="invalid_request", status_code=400, detail="prompt is required")
    payload.update(_video_options(body, source.upstream, action))

    timeout = httpx.Timeout(timeout_sec, connect=15)
    async with network.async_client(
        timeout=timeout,
        proxy_purpose="oauth_opendesign",
        proxy_channel=source.key,
        proxy_model=source.upstream,
        follow_redirects=False,
    ) as client:
        refs = []
        first = next((body[k] for k in ("input_reference", "image", "image_url") if body.get(k) is not None), None)
        if first is not None:
            refs.append(("first_frame", first))
        extra = body.get("reference_images")
        if extra is not None:
            refs.extend(("reference", ref) for ref in (extra if isinstance(extra, list) else [extra]))
        if refs:
            payload["images"] = [
                {"asset_id": await _video_reference(client, ref, key, ws_id), "role": role}
                for role, ref in refs
            ]

        res = await _safe_request(
            client, "POST", "/videos/tasks",
            key=key, workspace_id=ws_id,
            json_body=payload,
            idempotency_key=idempotency_key or str(uuid.uuid4()),
        )
        if res.status_code >= 400:
            raise common.OpenDesignError("video_submit", status_code=res.status_code, detail=common.said(res.text, f"HTTP {res.status_code}"))
        resp_body = _json_body(res)
        data = resp_body.get("data") if isinstance(resp_body.get("data"), dict) else resp_body
        task_id = str(data.get("task_id") or data.get("taskId") or data.get("id") or "").strip()
        if not task_id:
            raise common.OpenDesignError("video_submit", kind="invalid_data", detail="upstream returned no task_id")
        return {
            "task_id": task_id,
            "model": source.upstream,
            "status": "queued",
            "duration": payload.get("duration"),
        }


async def poll_video_task(
    source: Any,
    task_id: str,
    *,
    download_content: bool = False,
    timeout_sec: float = 120.0,
) -> dict[str, Any]:
    """Poll OpenDesign /api/v1/media/videos/tasks/{task_id} and optionally download MP4 bytes."""
    _ak, account = image_catalog.current_oauth_account(source, kind="video")
    key = common.runtime_key_of(account)
    if not key:
        raise common.OpenDesignError("video_poll", kind="auth_failed", status_code=401, detail="missing runtime key")
    ws_id = common.workspace_id_of(account)
    path = f"/videos/tasks/{quote(task_id, safe='')}"
    timeout = httpx.Timeout(timeout_sec, connect=15)
    async with network.async_client(
        timeout=timeout,
        proxy_purpose="oauth_opendesign",
        proxy_channel=source.key,
        proxy_model=source.upstream,
        follow_redirects=False,
    ) as client:
        res = await _safe_request(client, "GET", path, key=key, workspace_id=ws_id)
        if res.status_code >= 400:
            raise common.OpenDesignError("video_poll", status_code=res.status_code, detail=common.said(res.text, f"HTTP {res.status_code}"))
        data = _task_data(_json_body(res))
        raw_status = str(data.get("status") or data.get("task_status") or data.get("state") or "").strip().lower()
        state = _task_state(data)
        urls = [item["url"] for item in _assets(data) if "url" in item]
        out: dict[str, Any] = {
            "task_id": task_id,
            "status": state,
            "upstream_status": raw_status or state,
            "progress": max(0, min(100, int(common.number(data.get("progress")) or (100 if state == "completed" else 0)))),
            "model": str(data.get("model") or source.upstream),
            "duration": data.get("duration") or data.get("seconds"),
        }
        if urls:
            out["url"] = urls[0]
        if state == "failed":
            out["error"] = common.said(data, "OpenDesign video generation failed")
        elif state == "completed" and download_content:
            dl = await _safe_request(client, "GET", f"{path}/content", key=key, workspace_id=ws_id,
                                     accept="video/mp4, */*", max_bytes=_MAX_VIDEO_BYTES)
            out["bytes"] = dl.content
            out["content_type"] = dl.headers.get("content-type") or "video/mp4"
        return out
