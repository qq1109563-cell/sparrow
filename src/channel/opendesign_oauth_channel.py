"""OpenDesign Cloud OAuth channel over amr-link /v1/chat/completions."""
from __future__ import annotations

import copy
import json
import re
from typing import Any

from .. import json_bytes, model_names, oauth_manager
from ..oauth.opendesign import catalog as od_catalog, common as od_common
from ..oauth_ids import account_key
from ..openai.channel.api_channel import OpenAIApiChannel
from ..openai.transform import guard
from .base import ChannelDisplay, UpstreamRequest, build_dispatch_metadata

_BILLING_LINE_RE = re.compile(r"^x-anthropic-billing-header:[^\n]*(?:\n|$)", re.MULTILINE)
_ONE_SCHEMA_KEYS = (
    "items", "additionalItems", "additionalProperties", "unevaluatedItems",
    "unevaluatedProperties", "contains", "propertyNames", "not", "if", "then", "else",
)
_SCHEMA_LIST_KEYS = ("anyOf", "oneOf", "allOf", "prefixItems")
_SCHEMA_MAP_KEYS = ("properties", "patternProperties", "$defs", "definitions", "dependentSchemas")
_JSON_OBJECT_FORMAT = {
    "type": "json_schema",
    "json_schema": {"name": "response", "schema": {"type": "object"}},
}


def _bare_content(content: Any) -> Any:
    if isinstance(content, str):
        return _BILLING_LINE_RE.sub("", content)
    if not isinstance(content, list):
        return content
    out = []
    changed = False
    for part in content:
        text = part.get("text") if isinstance(part, dict) else part
        if isinstance(text, str) and _BILLING_LINE_RE.search(text):
            changed = True
            rest = _BILLING_LINE_RE.sub("", text)
            if rest:
                out.append({**part, "text": rest} if isinstance(part, dict) else rest)
        else:
            out.append(part)
    return out if changed else content


def strip_billing_line(payload: dict[str, Any]) -> dict[str, Any]:
    """Remove Claude Code's per-turn billing header so amr-link prefix caching hits."""
    messages = payload.get("messages")
    if not isinstance(messages, list):
        return payload
    new_messages = []
    changed = False
    for msg in messages:
        if not isinstance(msg, dict) or msg.get("role") not in ("system", "developer"):
            new_messages.append(msg)
            continue
        cleaned = _bare_content(msg.get("content"))
        if cleaned is not msg.get("content"):
            changed = True
            if cleaned == "" or cleaned == []:
                continue
            new_messages.append({**msg, "content": cleaned})
        else:
            new_messages.append(msg)
    if changed:
        payload = {**payload, "messages": new_messages}
    return payload


def _lower_schema_types(schema: Any) -> Any:
    if isinstance(schema, list):
        return [_lower_schema_types(x) for x in schema]
    if not isinstance(schema, dict):
        return schema
    out = dict(schema)
    t = out.get("type")
    if isinstance(t, str):
        out["type"] = t.lower()
    elif isinstance(t, list) and all(isinstance(x, str) for x in t):
        out["type"] = [x.lower() for x in t]
    for key in (*_ONE_SCHEMA_KEYS, *_SCHEMA_LIST_KEYS):
        if key in out:
            out[key] = _lower_schema_types(out[key])
    for key in _SCHEMA_MAP_KEYS:
        if isinstance(out.get(key), dict):
            out[key] = {k: _lower_schema_types(v) for k, v in out[key].items()}
    return out


def _is_object_schema(branch: Any) -> bool:
    if not isinstance(branch, dict):
        return False
    t = branch.get("type")
    props = branch.get("properties")
    return (t == "object" or (t is None and isinstance(props, dict))) and (props is None or isinstance(props, dict))


def _union_of_objects(root: dict[str, Any]) -> dict[str, Any] | None:
    if "anyOf" in root and "oneOf" in root:
        return None
    key = "anyOf" if "anyOf" in root else "oneOf"
    branches = root.get(key)
    if not isinstance(branches, list) or not branches or not all(_is_object_schema(b) for b in branches):
        return None
    given: dict[str, list[Any]] = {}
    for b in branches:
        for name, sub in (b.get("properties") or {}).items():
            bucket = given.setdefault(name, [])
            sig = json.dumps(sub, sort_keys=True, ensure_ascii=False)
            if not any(json.dumps(x, sort_keys=True, ensure_ascii=False) == sig for x in bucket):
                bucket.append(sub)
    properties = {name: (vals[0] if len(vals) == 1 else {"anyOf": vals}) for name, vals in given.items()}
    req_lists = [set(b.get("required") or []) for b in branches]
    shared_req = sorted(set.intersection(*req_lists)) if req_lists else []
    merged = {k: v for k, v in root.items() if k != key}
    merged["type"] = "object"
    merged["properties"] = properties
    if shared_req:
        merged["required"] = shared_req
    return merged


def _repair_tool_schema(schema: Any) -> dict[str, Any]:
    if not isinstance(schema, dict) or not schema:
        return {"type": "object", "properties": {}}
    r = _lower_schema_types(schema)
    if r.get("type") is None and r.get("properties") is None and ("anyOf" in r or "oneOf" in r):
        merged = _union_of_objects(r)
        if merged is not None:
            return merged
    if r.get("type") is None:
        r = {"type": "object", **r}
    elif isinstance(r.get("type"), list) and "object" in r["type"] and all(x in ("object", "null") for x in r["type"]):
        r = {**r, "type": "object"}
    if r.get("type") == "object" and r.get("properties") is None:
        r = {**r, "properties": {}}
    return r


def repair_chat_payload(payload: dict[str, Any], resolved_model: str) -> dict[str, Any]:
    """Repair amr-link Chat Completions shapes & output caps."""
    payload = strip_billing_line(payload)

    tools = payload.get("tools")
    if isinstance(tools, list):
        seen_names: set[str] = set()
        repaired_tools = []
        for item in tools:
            if isinstance(item, dict) and isinstance(item.get("function"), dict) and isinstance(item["function"].get("name"), str):
                fn = item["function"]
                name = fn["name"]
                if name in seen_names:
                    continue
                seen_names.add(name)
                repaired_tools.append({**item, "function": {**fn, "parameters": _repair_tool_schema(fn.get("parameters"))}})
            else:
                repaired_tools.append(item)
        payload["tools"] = repaired_tools

    rf = payload.get("response_format")
    if isinstance(rf, dict) and rf.get("type") == "json_object":
        payload["response_format"] = _JSON_OBJECT_FORMAT

    messages = payload.get("messages")
    if isinstance(messages, list):
        cleaned_msgs = []
        for msg in messages:
            if not isinstance(msg, dict):
                cleaned_msgs.append(msg)
                continue
            content = msg.get("content")
            if isinstance(content, list):
                content = [p for p in content if not (isinstance(p, dict) and p.get("type") == "text" and p.get("text") == "")]
            if content == "" or content == []:
                if msg.get("role") not in ("assistant", "tool"):
                    continue
                content = ""
            cleaned_msgs.append({**msg, "content": content})
        payload["messages"] = cleaned_msgs

    cap = od_catalog.OUTPUT_CAPS.get(resolved_model)
    if cap:
        for field in ("max_tokens", "max_completion_tokens"):
            val = payload.get(field)
            if isinstance(val, int) and not isinstance(val, bool) and val > cap:
                payload[field] = cap
    return payload


def _effective_models(account: dict) -> list[str]:
    selection = oauth_manager.account_model_selection(account)
    models = selection["effective_models"]
    if not models and not selection.get("models") and not selection.get("disabled_models"):
        return [r["id"] for r in od_catalog.seed_records()]
    return models


class OpenDesignOAuthChannel(OpenAIApiChannel):
    """OpenDesign Cloud OAuth account channel via amr-link /v1/chat/completions."""

    type = "oauth"
    provider = "opendesign"
    protocol = "openai-chat"
    cc_mimicry = False

    def __init__(self, account: dict):
        models = _effective_models(account)
        name = str(account.get("label") or account.get("email") or account.get("uid") or "OpenDesign")
        super().__init__({
            "name": name,
            "baseUrl": od_common.LINK_ORIGIN,
            "apiPath": "/v1/chat/completions",
            "protocol": "openai-chat",
            "models": [{"real": m, "alias": model_names.public_id("opendesign", m)} for m in models],
            "enabled": account.get("enabled", True),
            "disabled_reason": account.get("disabled_reason"),
            "responsesWsUpstreamTransport": "sse",
        })
        self.account = copy.deepcopy(account)
        self.account_key = account_key(account)
        self.key = "oauth:" + self.account_key
        self.email = str(account.get("email") or name)
        self.type = "oauth"
        self.provider = "opendesign"
        try:
            self.max_concurrent = max(0, int(account.get("maxConcurrent") or 0))
        except (ValueError, TypeError):
            self.max_concurrent = 0

    def supports_model(self, requested_model: str):
        real = model_names.upstream_id(self.provider, requested_model)
        return real if any(item.get("real") == real for item in self.models) else None

    def _is_deepseek(self, model=None) -> bool:
        return False

    def _apply_compatibility(self, payload, resolved_model, *, requested_model=None, anthropic_source=False):
        pass

    async def build_upstream_request(self, requested_body, resolved_model, *, ingress_protocol="anthropic"):
        current = oauth_manager.get_account(self.account_key) or self.account
        if resolved_model not in _effective_models(current):
            raise guard.GuardError(
                403, "permission_error", "Model unavailable for this OpenDesign account", scope="candidate",
            )
        token = await oauth_manager.ensure_channel_token(self)
        if not token:
            raise guard.GuardError(401, "authentication_error", "OpenDesign account runtime key missing", scope="candidate")
        request = await super().build_upstream_request(
            copy.deepcopy(requested_body), resolved_model, ingress_protocol=ingress_protocol,
        )
        payload = json.loads(request.body)
        payload = repair_chat_payload(payload, resolved_model)
        headers = {
            "Content-Type": "application/json",
            "Accept": "text/event-stream" if payload.get("stream") else "application/json",
            "Authorization": f"Bearer {token}",
            "User-Agent": od_common.USER_AGENT,
            **od_common.workspace_headers(current),
        }
        return UpstreamRequest(
            url=f"{od_common.LINK_BASE}/chat/completions",
            headers=headers,
            body=json_bytes.dumps_utf8(payload, separators=(",", ":")),
            dynamic_tool_map=request.dynamic_tool_map,
            translator_ctx=request.translator_ctx,
            dispatch_metadata=build_dispatch_metadata(payload, self.protocol, headers),
        )

    def display(self) -> ChannelDisplay:
        return ChannelDisplay(
            key=self.key,
            type="oauth",
            display_name=self.name,
            enabled=self.enabled,
            disabled_reason=self.disabled_reason,
            models=self.list_client_models(),
        )
