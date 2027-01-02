"""Actor-bound reusable OpenDesign device-code login flows."""
from __future__ import annotations

import copy
import hashlib
import hmac
from collections import OrderedDict
from contextlib import contextmanager
from datetime import datetime, timezone
from threading import Lock, RLock

from src.management_control.errors import ManagementError, ManagementErrorCode
from src.oauth import add_context
from src.safe_diagnostics import diagnose

from .models import OAuthLoginFlow, OAuthLoginPoll, OAuthProvider
from .plans import OneShotPlanStore


class OpenDesignFlows:
    kind = "opendesign-login"
    prefix = "odflow"
    ttl_seconds = 600

    def __init__(self, backend, *, clock=None):
        self.backend = backend
        self.clock = clock or (lambda: datetime.now(timezone.utc))
        self.store = OneShotPlanStore(prefix=self.prefix, ttl_seconds=self.ttl_seconds, clock=self.clock)
        self._known = OrderedDict()
        self._known_lock = RLock()

    def _register(self, actor: str, payload: dict, relogin=None):
        payload = dict(
            payload,
            lock=Lock(),
            last_poll=None,
            relogin=copy.deepcopy(relogin),
            add_attempt=None if relogin else add_context.current(),
        )
        flow_id, secret, plan = self.store.create_split(
            actor_subject_id=actor,
            kind=self.kind,
            revision="",
            payload=payload,
        )
        with self._known_lock:
            for key, value in list(self._known.items()):
                if self.clock().timestamp() - value["expires_at"].timestamp() > 600:
                    self._known.pop(key, None)
            while len(self._known) >= 512:
                self._known.popitem(last=False)
            self._known[flow_id] = {
                "actor": actor,
                "verifier": hashlib.sha256(secret.encode()).digest(),
                "expires_at": plan.expires_at,
                "status": "pending",
            }
        return flow_id, secret, plan

    @diagnose("opendesign", "login_init", "login_init")
    def start(self, actor: str, *, workspace: str | None = None, relogin=None) -> OAuthLoginFlow:
        try:
            payload = self.backend.opendesign_start_login(workspace=workspace)
        except Exception:
            raise ManagementError(ManagementErrorCode.UPSTREAM_ERROR, retryable=True) from None
        flow_id, secret, plan = self._register(actor, payload, relogin)
        user_code = str(payload.get("user_code") or "").strip()
        code_hint = f"（授权码 {user_code}）" if user_code else ""
        ws_hint = f" · 绑定工作区：{workspace}" if workspace else ""
        instruction = (
            f"在浏览器打开链接并批准 OpenDesign CLI 登录{code_hint}{ws_hint}；"
            "授权完成后自动保存账户，无需再次确认。"
        )
        return OAuthLoginFlow(
            flow_id,
            secret,
            OAuthProvider.OPENDESIGN,
            payload.get("auth_url"),
            instruction,
            plan.expires_at,
            device_preview={"userCode": user_code} if user_code else None,
        )

    def _terminal(self, actor, flow_id, secret):
        with self._known_lock:
            record = self._known.get(flow_id)
            digest = hashlib.sha256(str(secret or "").encode()).digest()
            if not record or not hmac.compare_digest(record["verifier"], digest) or record["actor"] != actor:
                raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
            if record["status"] == "pending" and not record.get("saving") and record["expires_at"] <= self.clock():
                record["status"] = "expired"
                try:
                    self.store.inspect_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
                except ManagementError:
                    pass
            if record["status"] != "pending":
                result = record.get("result")
                return OAuthLoginPoll(
                    flow_id,
                    record["status"],
                    record["expires_at"],
                    copy.deepcopy(record.get("preview")),
                    result.account_id if result else None,
                    result.status if result else None,
                    result.revision if result else None,
                )
        return None

    @contextmanager
    def lease(self, actor: str, flow_id: str, secret: str):
        plan = self.store.inspect_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
        lock = plan.payload["lock"]
        if not lock.acquire(blocking=False):
            raise ManagementError(ManagementErrorCode.STATE_CONFLICT, retryable=True)
        try:
            plan = self.store.inspect_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
            with add_context.bind(plan.payload.get("add_attempt")):
                yield plan
        finally:
            lock.release()

    @contextmanager
    def saving(self, actor, flow_id, secret):
        with self._known_lock:
            if self._terminal(actor, flow_id, secret) is not None:
                raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
            self._known[flow_id]["saving"] = True
        try:
            yield
        finally:
            with self._known_lock:
                if flow_id in self._known:
                    self._known[flow_id].pop("saving", None)

    @staticmethod
    def preview(payload: dict) -> dict | None:
        entry = payload.get("entry")
        if not entry:
            return None
        return {
            key: entry.get(key)
            for key in ("email", "uid", "workspace_id", "workspace_name", "label", "membership_tier")
        }

    @diagnose("opendesign", "login_poll", "token_poll")
    def poll(self, actor: str, flow_id: str, secret: str) -> OAuthLoginPoll:
        terminal = self._terminal(actor, flow_id, secret)
        if terminal is not None:
            return terminal
        try:
            with self.lease(actor, flow_id, secret) as plan:
                payload = plan.payload
                now = self.clock().timestamp()
                interval = max(2, int(payload.get("poll_interval") or 2))
                if payload.get("status") != "ready" and (payload.get("last_poll") is None or now - payload["last_poll"] >= interval):
                    payload["last_poll"] = now
                    try:
                        self.backend.opendesign_poll_login(payload)
                    except Exception as exc:
                        terminal = self._terminal(actor, flow_id, secret)
                        if terminal is not None:
                            return terminal
                        from src.oauth.opendesign.common import OpenDesignError
                        if isinstance(exc, OpenDesignError) and exc.kind in ("workspace_not_found", "ambiguous_workspace"):
                            with self._known_lock:
                                record = self._known.get(flow_id)
                                if record is not None and record.get("status") not in ("completed", "cancelled", "expired", "failed"):
                                    record["status"] = "failed"
                            try:
                                self.store.consume_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
                            except ManagementError:
                                pass
                            raise ManagementError(ManagementErrorCode.VALIDATION_FAILED, str(exc)) from None
                        raise ManagementError(ManagementErrorCode.UPSTREAM_ERROR, retryable=True) from None
                    try:
                        self.store.inspect_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
                    except ManagementError:
                        terminal = self._terminal(actor, flow_id, secret)
                        if terminal is not None:
                            return terminal
                        raise
                status = payload.get("status", "pending")
                if status in ("expired", "failed"):
                    with self._known_lock:
                        record = self._known.get(flow_id)
                        if record is not None and record.get("status") not in ("completed", "cancelled", "expired", "failed"):
                            record["status"] = status
                    try:
                        self.store.consume_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
                    except ManagementError:
                        pass
                result = OAuthLoginPoll(flow_id, status, plan.expires_at, self.preview(payload))
        except ManagementError as exc:
            if exc.code == ManagementErrorCode.INVALID_OPERATION_STATE:
                terminal = self._terminal(actor, flow_id, secret)
                if terminal is not None:
                    return terminal
            raise
        terminal = self._terminal(actor, flow_id, secret)
        return terminal if terminal is not None else result

    def ready(self, plan) -> dict:
        if plan.payload.get("status") != "ready" or not plan.payload.get("entry"):
            raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
        if plan.expires_at <= self.clock():
            raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
        return copy.deepcopy(plan.payload["entry"])

    def completed_result(self, actor: str, flow_id: str, secret: str):
        terminal = self._terminal(actor, flow_id, secret)
        if terminal is not None and terminal.status == "completed":
            with self._known_lock:
                return self._known[flow_id]["result"]
        return None

    def finish(self, actor: str, flow_id: str, secret: str, *, completed: bool = False,
               result=None, preview=None) -> None:
        with self._known_lock:
            record = self._known.get(flow_id)
            if record is None:
                raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
            digest = hashlib.sha256(str(secret or "").encode()).digest()
            if not hmac.compare_digest(record["verifier"], digest) or record["actor"] != actor:
                raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
            current = record.get("status", "pending")
            if completed and current == "completed":
                return
            if completed and current in {"cancelled", "expired", "failed"}:
                raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
        try:
            self.store.consume_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
        except ManagementError:
            if not completed:
                raise
        with self._known_lock:
            record = self._known.get(flow_id)
            if record is not None:
                current = record.get("status", "pending")
                if completed and current == "completed":
                    return
                if completed and current in {"cancelled", "expired", "failed"}:
                    raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
                record.update(
                    status="completed" if completed else "cancelled",
                    result=result,
                    preview=copy.deepcopy(preview),
                )

    def cancel(self, actor: str, flow_id: str, secret: str) -> None:
        with self._known_lock:
            terminal = self._terminal(actor, flow_id, secret)
            if terminal is not None:
                if terminal.status in {"cancelled", "expired", "failed"}:
                    return
                raise ManagementError(ManagementErrorCode.INVALID_OPERATION_STATE)
            if self._known[flow_id].get("saving"):
                raise ManagementError(ManagementErrorCode.STATE_CONFLICT, retryable=True)
            plan = self.store.consume_parts(flow_id, secret, actor_subject_id=actor, kind=self.kind)
            self._known[flow_id]["status"] = "cancelled"
        lock = plan.payload["lock"]
        if lock.acquire(blocking=False):
            try:
                plan.payload.clear()
            finally:
                lock.release()
