"""Focused unit tests for OpenCode Go and OpenDesign integrations."""
from __future__ import annotations

import json
import os
import tempfile
import unittest
from datetime import datetime, timezone
from types import SimpleNamespace
from unittest.mock import patch

import httpx
from pydantic import ValidationError

from src import image_catalog, media_config, oauth_manager, provider_usage
from src.management_api.schemas.oauth import StartOAuthLoginFlowRequest
from src.management_control.errors import ManagementError
from src.management_control.oauth.account_card import OAuthAccountCardMixin
from src.management_control.oauth.contracts import public_value
from src.management_control.public_safety import redact_known_fields
from src.notifications import providers as notifications
from src.oauth.opendesign import video_routes
from src.openai.transform.guard import GuardError
from src.channel.opendesign_oauth_channel import OpenDesignOAuthChannel, repair_chat_payload
from src.management_control.oauth.models import OAuthProvider
from src.management_control.oauth.opendesign_flows import OpenDesignFlows
from src.management_control.oauth.usage_sections import build_usage_sections
from src.oauth.opendesign import auth as od_auth
from src.oauth.opendesign import billing as od_billing
from src.oauth.opendesign import catalog as od_catalog
from src.oauth.opendesign import common as od_common
from src.oauth.opendesign import media as od_media
from src.providers import catalog as provider_catalog
from src.providers import opencode_go


class TestOpenCodeGo(unittest.TestCase):
    def test_catalog_models_and_presets(self):
        ocg = provider_catalog.get_brand("opencode-go")
        self.assertIsNotNone(ocg)
        presets = {p.id: p for p in ocg.presets}
        self.assertIn("responses", presets)
        self.assertIn("chat", presets)
        self.assertIn("anthropic", presets)
        chat_models = presets["chat"].static_models
        anth_models = presets["anthropic"].static_models
        self.assertIn("glm-5.1", chat_models)
        self.assertIn("kimi-k3.1-pro", chat_models)
        self.assertIn("minimax-m2.7", anth_models)

    def test_headers_session_ua_and_anthropic_auth(self):
        h_chat: dict[str, str] = {}
        opencode_go.apply_headers(
            h_chat,
            provider_id="opencode-go",
            target_url="https://opencode.ai/zen/go/v1/chat/completions",
            request_body={"session_id": "sess-123"},
            protocol="openai-chat",
            api_key="ocg-key",
        )
        self.assertEqual(h_chat["X-OpenCode-Session"], "sess-123")
        self.assertEqual(h_chat["User-Agent"], opencode_go.user_agent())
        self.assertNotIn("x-api-key", h_chat)

        h_anth: dict[str, str] = {}
        opencode_go.apply_headers(
            h_anth,
            provider_id="opencode-go",
            target_url="https://opencode.ai/zen/go/v1/messages",
            protocol="anthropic",
            api_key="ocg-key",
        )
        self.assertEqual(h_anth["x-api-key"], "ocg-key")
        self.assertTrue(len(h_anth["X-OpenCode-Session"]) >= 16)

        h_other: dict[str, str] = {}
        opencode_go.apply_headers(
            h_other,
            provider_id="openai",
            target_url="https://api.openai.com/v1/responses",
            api_key="k",
        )
        self.assertEqual(h_other, {})
        self.assertFalse(opencode_go.is_opencode_target("opencode-go", "https://api.openai.com/v1/responses"))

    def test_duplicate_headers_and_invalid_sessions(self):
        headers = {"user-agent": "python", "User-Agent": "httpx", "X-API-Key": "old", "x-api-key": "old"}
        opencode_go.apply_headers(headers, provider_id="opencode-go", protocol="anthropic",
                                  target_url="https://opencode.ai/zen/go/v1/messages", api_key="new")
        for name, expected in (("user-agent", opencode_go.user_agent()), ("x-api-key", "new")):
            self.assertEqual([v for k, v in headers.items() if k.lower() == name], [expected])
        fallback = opencode_go.resolve_session_id({}, api_key="new")
        for value in (123, True, ["sid"], {"id": "sid"}):
            with self.subTest(value=value):
                self.assertEqual(opencode_go.resolve_session_id({"session_id": value}, api_key="new"), fallback)

    def test_usage_parser_and_shared_identity(self):
        ch_r = SimpleNamespace(
            name="ocg-r",
            protocol="openai-responses",
            base_url="https://opencode.ai/zen/go/v1",
            api_key="sk-ocg-1",
            provider_id="opencode-go",
            provider_preset_id="responses",
        )
        ch_a = SimpleNamespace(
            name="ocg-a",
            protocol="anthropic",
            base_url="https://opencode.ai/zen/go",
            api_key="sk-ocg-1",
            provider_id="opencode-go",
            provider_preset_id="anthropic",
        )
        spec_r = provider_usage.spec_for(ch_r)
        spec_a = provider_usage.spec_for(ch_a)
        self.assertIsNotNone(spec_r)
        self.assertIsNotNone(spec_a)
        with patch.object(provider_usage, "_SECRET_CACHE", b"test-hmac-secret-32-bytes-012345"):
            self.assertEqual(provider_usage.account_id(ch_r, spec_r), provider_usage.account_id(ch_a, spec_a))

        snap = provider_usage.parse_payload(
            spec_r,
            {
                "usage": {
                    "rolling": {"status": "ok", "percent": 18.5, "resetsAt": "2026-06-01T15:00:00Z"},
                    "weekly": {"status": "ok", "percent": 42, "resetsAt": "2026-06-07T00:00:00Z"},
                    "monthly": {"status": "ok", "percent": 65.2, "resetsAt": "2026-07-01T00:00:00Z"},
                }
            },
        )
        self.assertEqual([w["id"] for w in snap["windows"]], ["rolling_5h", "weekly_7d", "monthly_30d"])
        self.assertEqual(snap["windows"][0]["used_percent"], 18.5)
        self.assertEqual(snap["windows"][2]["used_percent"], 65.2)

        snap = provider_usage.parse_payload(spec_r, {"usage": {
            "rolling": {"percent": "30%"}, "weekly": {"percent": "NaN"}, "monthly": {"percent": float("nan")},
        }})
        self.assertEqual([(w["id"], w["used_percent"]) for w in snap["windows"]], [("rolling_5h", 30.0)])


class TestOpenDesign(unittest.TestCase):
    def test_api_channel_preset_exists(self):
        od = provider_catalog.get_brand("opendesign")
        self.assertIsNotNone(od)
        self.assertEqual(od.display_name, "OpenDesign")
        self.assertEqual(od.presets[0].protocols["openai-chat"], "https://amr-link.open-design.ai/v1/chat/completions")

    def test_credential_normalization_and_workspace_identity(self):
        entry = od_auth.normalize_credential({
            "access_token": "sk-amr-test-key-123",
            "control_key": "vela_ctrl_abc",
            "email": "designer@example.com",
            "uid": "u_42",
            "workspace_id": "ws_team_1",
            "workspace_name": "Design Team",
        })
        self.assertEqual(entry["provider"], "opendesign")
        self.assertEqual(entry["credential_mode"], "oauth")
        self.assertEqual(od_auth.identity(entry), "u_42:ws_team_1")
        self.assertIn("Design Team", entry["label"])

        # Workspace header must strictly use x-vela-workspace-id
        hdrs = od_common.workspace_headers("ws_team_1")
        self.assertEqual(hdrs, {"x-vela-workspace-id": "ws_team_1"})
        self.assertNotIn("X-Open-Design-Workspace-Id", hdrs)

    def test_chat_body_repair_billing_strip_and_output_caps(self):
        raw_body = {
            "model": "gemini-3.8-flash",
            "max_tokens": 200000,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": "x-anthropic-billing-header: cc_version=2.1\nYou are helpful."},
                {"role": "user", "content": ""},
                {"role": "user", "content": "hi"},
            ],
            "tools": [
                {"type": "function", "function": {"name": "ping", "parameters": {"type": "object", "properties": {}}}},
            ],
        }
        repaired = repair_chat_payload(raw_body, "gemini-3.8-flash")
        self.assertEqual(repaired["max_tokens"], 65536)
        self.assertEqual(repaired["response_format"]["type"], "json_schema")
        self.assertNotIn("x-anthropic-billing-header", repaired["messages"][0]["content"])
        self.assertEqual(len(repaired["messages"]), 2)
        self.assertIn("properties", repaired["tools"][0]["function"]["parameters"])

    def test_billing_usage_and_usage_sections(self):
        responses = {
            "/api/v1/workspaces/current": (200, {"activeWorkspaceId": "ws_1", "personalMembershipTier": "pro"}),
            "/api/v1/workspaces/ws_1/billing/preflight": (200, {
                "balanceUsd": 12.5,
                "codingPlan": {
                    "eligible": True,
                    "windows": [
                        {"durationSeconds": 18000, "usedCredits": 40, "limitCredits": 200, "resetsAt": "2026-06-01T15:00:00Z"},
                        {"durationSeconds": 604800, "usedCredits": 300, "limitCredits": 1000, "resetsAt": "2026-06-07T00:00:00Z"},
                    ],
                },
            }),
            "/api/v1/billing/summary": (200, {
                "membershipTier": "pro",
                "balanceUsd": 12.5,
                "subscriptionCurrentPeriodEnd": "2026-07-01T00:00:00Z",
                "subscriptionStatus": "active",
            }),
            "/api/v1/reset-cards?limit=100&tab=available": (200, {
                "items": [{"id": "rc_1", "state": "available", "expiresAt": "2099-01-01T00:00:00Z"}],
            }),
        }

        def fake_request(base, path, **kwargs):
            return responses[path]

        with patch.object(od_common, "request_json", side_effect=fake_request):
            snap = od_billing.fetch_usage_sync({"provider": "opendesign", "access_token": "sk-amr-1", "control_key": "vela_ctrl_1"})

        self.assertTrue(snap["supported"])
        self.assertEqual(snap["plan"], "Design Plan Pro")
        self.assertEqual(snap["five_hour"]["utilization"], 20.0)
        self.assertEqual(snap["seven_day"]["utilization"], 30.0)
        self.assertEqual(snap["balance_usd"], 12.5)
        self.assertEqual(snap["reset_cards"]["count"], 1)

        row = {
            "five_hour_util": 20.0,
            "five_hour_reset": "2026-06-01T15:00:00Z",
            "seven_day_util": 30.0,
            "seven_day_reset": "2026-06-07T00:00:00Z",
            "raw_data": json.dumps(snap),
        }
        sections = build_usage_sections("opendesign", row, backend=None)
        sec_ids = [s["id"] for s in sections]
        self.assertEqual(sec_ids, ["windows", "opendesignWallet"])
        self.assertEqual(sections[0]["items"][0]["label"], "5 小时")
        self.assertEqual(sections[0]["items"][0]["unit"], "credits")
        self.assertEqual(sections[1]["items"][0]["label"], "钱包余额")
        self.assertEqual(sections[1]["items"][0]["remaining"], 12.5)

        card = next(i for i in sections[1]["items"] if i["label"] == "重置卡")
        self.assertEqual(card["note"], "resetsAt=最近到期")

    def test_opendesign_device_flow_lifecycle(self):
        class FakeBackend:
            def opendesign_start_login(self, *, workspace=None):
                return {
                    "device_id": "dev_1",
                    "device_secret": "sec_1",
                    "user_code": "ABCD-1234",
                    "auth_url": "https://open-design.ai/cli/activate?code=ABCD-1234",
                    "poll_interval": 2,
                    "wanted_workspace": workspace or "",
                    "status": "pending",
                }

            def opendesign_poll_login(self, payload):
                payload["entry"] = od_auth.normalize_credential({
                    "access_token": "sk-amr-polled",
                    "control_key": "vela_ctrl_polled",
                    "email": "user@open-design.ai",
                    "uid": "u_99",
                    "workspace_id": payload.get("wanted_workspace") or "",
                }, source="login")
                payload["status"] = "ready"
                return payload

        now = [datetime(2026, 6, 1, 12, 0, 0, tzinfo=timezone.utc)]
        flows = OpenDesignFlows(FakeBackend(), clock=lambda: now[0])
        started = flows.start("actor-1", workspace="ws_prod")
        self.assertTrue(started.flow_id.startswith("odflow_"))
        self.assertEqual(started.provider, OAuthProvider.OPENDESIGN)
        self.assertEqual(started.device_preview, {"userCode": "ABCD-1234"})

        polled = flows.poll("actor-1", started.flow_id, started.flow_secret)
        self.assertEqual(polled.status, "ready")
        self.assertEqual(polled.account_preview["workspace_id"], "ws_prod")

        with flows.lease("actor-1", started.flow_id, started.flow_secret) as plan:
            entry = flows.ready(plan)
            self.assertEqual(entry["access_token"], "sk-amr-polled")
            flows.finish("actor-1", started.flow_id, started.flow_secret, completed=True,
                         result=SimpleNamespace(account_id="opendesign:u_99:ws_prod", status="created", revision="rev1"))

        done = flows.poll("actor-1", started.flow_id, started.flow_secret)
        self.assertEqual(done.status, "completed")
        self.assertEqual(done.account_id, "opendesign:u_99:ws_prod")

    def test_media_catalog_includes_opendesign_image_and_video(self):
        self.assertIn("opendesign", media_config.IMAGE_DEFAULT_MODELS)
        self.assertIn("opendesign", media_config.VIDEO_DEFAULT_MODELS)
        self.assertEqual(media_config.IMAGE_DEFAULT_MODELS["opendesign"], list(od_catalog.IMAGE_SEED_MODELS))
        self.assertEqual(media_config.VIDEO_DEFAULT_MODELS["opendesign"], list(od_catalog.VIDEO_SEED_MODELS))
        self.assertTrue(image_catalog.is_image_name("seedream-5.5"))
        self.assertTrue(image_catalog.is_image_name("nano-banana-2"))
        self.assertTrue(od_media.is_video_model("doubao-seedance-2-6-261215"))
        self.assertTrue(od_media.is_video_model("magi-2"))
        self.assertEqual(len(od_catalog.seed_records()), len(od_catalog.CHAT_MODELS))

        for record in od_catalog.seed_records():
            self.assertTrue(record["name"])
            self.assertIn("text", record["inputModalities"])
            self.assertEqual(record["outputModalities"], ["text"])

    def test_media_defaults_only_fill_missing_providers(self):
        account = {"provider": "opendesign"}
        for kind, defaults in (("image", od_catalog.IMAGE_SEED_MODELS), ("video", od_catalog.VIDEO_SEED_MODELS)):
            configured = {"xai": ["custom"]}
            root = {kind + "_models": configured}
            self.assertEqual(media_config.model_map(kind, root), {"xai": ["custom"]})
            self.assertEqual(media_config.account_models(account, kind, root), list(defaults))
            configured["opendesign"] = []
            self.assertEqual(media_config.account_models(account, kind, root), [])

    def test_v03_v05_v06_v09_v11_security_and_validation_edges(self):
        with self.assertRaises(ValueError):
            od_common.workspace_headers("ws\r\nX-Inject: 1")
        with self.assertRaises(ValueError):
            od_common.safe_activation_url("https://open-design.ai\\@evil.example/activate")
        with self.assertRaises(ValueError):
            od_common.safe_activation_url("https://open-design.ai/activate\n")
        self.assertFalse(od_catalog._is_media_only_row({"id": "vision-chat", "capabilities": {"image": True}}))
        self.assertTrue(od_catalog._is_media_only_row({"id": "custom-gen", "output_modalities": ["image"]}))

        for bad_ws in (123, True, b"   ", "   "):
            with self.subTest(workspace=bad_ws), self.assertRaises(ValidationError):
                StartOAuthLoginFlowRequest(provider=OAuthProvider.OPENDESIGN, workspace=bad_ws)
        valid_req = StartOAuthLoginFlowRequest(provider=OAuthProvider.OPENDESIGN, workspace="  ws_1  ")
        self.assertEqual(valid_req.workspace, "ws_1")

        # FR01: OpenDesignError keeps detail when status_code=0; auth rejects whitespace/control chars;
        # opencode_go rejects non-ASCII/control chars in session header; billing rejects 18000.5s for 5h
        err0 = od_common.OpenDesignError("workspace", kind="ambiguous_workspace", detail="two teams match")
        self.assertIn("two teams match", str(err0))
        with self.assertRaises(ValueError):
            od_auth.normalize_credential({"access_token": "sk-amr-bad token"})
        with self.assertRaises(ValueError):
            od_auth.normalize_credential({"access_token": "sk-amr-bad\ntoken"})
        sid_clean = opencode_go.resolve_session_id({"session_id": "中文会话\r\n"}, api_key="ocg-k1")
        self.assertTrue(sid_clean.isascii())
        self.assertNotIn("\n", sid_clean)

        # Strict 5h (18000s) / 7d (604800s) mapping: 4h, 18000.5s, and 8d must not alias five_hour / seven_day
        responses = {
            "/api/v1/workspaces/current": (200, {"activeWorkspaceId": "ws1", "personalMembershipTier": "pro"}),
            "/api/v1/workspaces/ws1/billing/preflight": (200, {
                "balanceUsd": 5.0,
                "codingPlan": {
                    "eligible": True,
                    "windows": [
                        {"durationSeconds": 4 * 3600, "usedCredits": 10, "limitCredits": 100},
                        {"durationSeconds": 18000.5, "usedCredits": 15, "limitCredits": 100},
                        {"durationSeconds": 8 * 86400, "usedCredits": 20, "limitCredits": 100},
                    ],
                },
            }),
            "/api/v1/billing/summary": (200, {"membershipTier": "pro", "balanceUsd": 5.0}),
            "/api/v1/reset-cards?limit=100&tab=available": (200, {"items": []}),
        }
        with patch.object(od_common, "request_json", side_effect=lambda base, path, **kw: responses[path]):
            snap = od_billing.fetch_usage_sync({"control_key": "vela_ctrl_ok", "workspace_id": "ws1"})
        self.assertNotIn("five_hour", snap)
        self.assertNotIn("seven_day", snap)
        self.assertEqual(len(snap["windows"]), 3)

        # Invalid reset_cards counts must not render a reset card row in usage_sections
        for bad_count in (-1, 1.5, True, "3"):
            raw = json.dumps({"balance_usd": 5.0, "reset_cards": {"count": bad_count}})
            sections = build_usage_sections("opendesign", {"raw_data": raw}, SimpleNamespace())
            wallet = next(s for s in sections if s["id"] == "opendesignWallet")
            self.assertFalse(any(i["label"] == "重置卡" for i in wallet["items"]))

    def test_concurrent_cancel_during_poll_and_idempotent_finish(self):
        holder: dict[str, object] = {}

        def poll_and_cancel(payload):
            flows = holder["flows"]
            flows.cancel("actor", holder["flow_id"], holder["secret"])
            payload["status"] = "pending"

        backend = SimpleNamespace(
            opendesign_start_login=lambda **kw: {"status": "pending"},
            opendesign_poll_login=poll_and_cancel,
        )
        flows = OpenDesignFlows(backend)
        started = flows.start("actor")
        holder.update(flows=flows, flow_id=started.flow_id, secret=started.flow_secret)
        polled = flows.poll("actor", started.flow_id, started.flow_secret)
        self.assertEqual(polled.status, "cancelled")

        # Idempotent finish keeps original result
        started2 = flows.start("actor")
        r1 = SimpleNamespace(account_id="opendesign:u1:ws1", status="created", revision="rev1")
        r2 = SimpleNamespace(account_id="opendesign:u2:ws2", status="created", revision="rev2")
        flows.finish("actor", started2.flow_id, started2.flow_secret, completed=True, result=r1)
        flows.finish("actor", started2.flow_id, started2.flow_secret, completed=True, result=r2)
        self.assertEqual(flows.completed_result("actor", started2.flow_id, started2.flow_secret), r1)

    def test_reset_card_count(self):
        for count, expected in ((True, None), (False, None), (-1, None), (0, 0), (3, 3)):
            with self.subTest(count=count):
                row = {"raw_data": json.dumps({"reset_cards": {"count": count}})}
                facts = OAuthAccountCardMixin()._plan_facts("opendesign", {}, row)
                self.assertEqual(facts["reset_credit_count"], expected)

    def test_public_credential_fields(self):
        fields = ("control_key", "controlKey", "runtime_key", "runtimeKey", "device_secret", "deviceSecret")
        data = {"items": [dict.fromkeys(fields, "private")], "workspace_id": "ws"}
        for project in (redact_known_fields, public_value):
            self.assertEqual(project(data), {"items": [dict.fromkeys(fields, "[REDACTED]")], "workspace_id": "ws"})

    def test_ambiguous_workspace_consumes_login(self):
        workspaces = [{"id": "ws1", "name": "Team"}, {"id": "ws2", "name": "Team"}]
        backend = SimpleNamespace(
            opendesign_start_login=lambda **kw: {"status": "pending", "wanted_workspace": kw["workspace"]},
            opendesign_poll_login=lambda payload: od_auth.choose_workspace_sync("ctrl", payload["wanted_workspace"]),
        )
        flows = OpenDesignFlows(backend)
        start = flows.start("actor", workspace="Team")
        with patch.object(od_auth, "list_workspaces_sync", return_value=workspaces):
            self.assertEqual(od_auth.choose_workspace_sync("ctrl", "ws2"), workspaces[1])
            with self.assertRaises(ManagementError):
                flows.poll("actor", start.flow_id, start.flow_secret)
        with self.assertRaises(ManagementError):
            flows.store.inspect_parts(start.flow_id, start.flow_secret, actor_subject_id="actor", kind=flows.kind)
        self.assertEqual(flows.poll("actor", start.flow_id, start.flow_secret).status, "failed")

    def test_device_failure_consumes_plan_and_cancel_wins_over_finish(self):
        backend = SimpleNamespace(opendesign_start_login=lambda **kw: {"status": "pending"},
                                  opendesign_poll_login=lambda payload: payload.update(status="failed"))
        flows = OpenDesignFlows(backend)
        start = flows.start("actor")
        self.assertEqual(flows.poll("actor", start.flow_id, start.flow_secret).status, "failed")
        with self.assertRaises(ManagementError):
            flows.store.inspect_parts(start.flow_id, start.flow_secret, actor_subject_id="actor", kind=flows.kind)
        start = flows.start("actor")
        args = ("actor", start.flow_id, start.flow_secret)
        flows.cancel(*args)
        with self.assertRaises(ManagementError):
            flows.finish(*args, completed=True)
        self.assertEqual(flows.poll(*args).status, "cancelled")


class TestOpenDesignRuntime(unittest.IsolatedAsyncioTestCase):
    def setUp(self):
        self.account = od_auth.normalize_credential({
            "uid": "u1", "workspace_id": "ws1", "access_token": "sk-amr-current", "refresh_token": "",
        })
        self.key = oauth_manager._canonical_key(self.account)

    def test_relogin_is_workspace_bound(self):
        for public in (False, True):
            cfg = {"oauthAccounts": [self.account, dict(self.account, workspace_id="ws2")]}
            incoming = dict(self.account, access_token="sk-amr-replaced", refresh_token="")
            with self.subTest(public=public), patch.object(oauth_manager.config, "update", side_effect=lambda fn: fn(cfg)):
                replace = oauth_manager.replace_exact_identity if public else (
                    lambda key, entry: oauth_manager._replace_exact_identity_in_config(cfg, key, entry))
                self.assertEqual(replace(self.key, dict(incoming, workspace_id="ws2"))["status"], "identity_conflict")
                self.assertEqual(cfg["oauthAccounts"][0]["access_token"], "sk-amr-current")
                self.assertEqual(replace(self.key, incoming)["status"], "replaced")
                self.assertEqual([a["access_token"] for a in cfg["oauthAccounts"]], ["sk-amr-replaced", "sk-amr-current"])

    async def test_force_refresh_reuses_runtime_key(self):
        self.assertNotIn("refresh_token", notifications.REGISTRY["opendesign"].capabilities)
        with (patch.dict(os.environ, PARROT_NO_REFRESH="0"),
              patch.object(oauth_manager.config, "get", return_value={"oauthAccounts": [self.account]}),
              patch.object(oauth_manager, "_post_refresh_candidate") as post):
            self.assertEqual(await oauth_manager.force_refresh(self.key), "sk-amr-current")
            post.assert_not_called()

    async def test_anthropic_tools_billing_and_revocation(self):
        model = "glm-5.3-flash"
        account = dict(self.account, models=[model])
        channel = OpenDesignOAuthChannel(account)
        body = {
            "model": model, "max_tokens": 512,
            "system": "keep\nx-anthropic-billing-header: one\nmore\nx-anthropic-billing-header: two\nend",
            "messages": [
                {"role": "user", "content": "ping"},
                {"role": "assistant", "content": [{"type": "tool_use", "name": "ping", "id": "call_1", "input": {"n": 1}}]},
                {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "call_1", "content": "pong"}]},
            ],
        }
        with (patch.object(oauth_manager, "get_account", return_value=account) as current,
              patch.object(oauth_manager, "ensure_channel_token", return_value="sk-amr-current") as token):
            request = await channel.build_upstream_request(body, model, ingress_protocol="anthropic")
            messages = json.loads(request.body)["messages"]
            self.assertNotIn("x-anthropic-billing-header", str(messages))
            for text in ("keep", "more", "end"):
                self.assertIn(text, str(messages[0]["content"]))
            call = next(m for m in messages if m["role"] == "assistant")["tool_calls"][0]
            self.assertEqual(call["function"]["name"], "ping")
            self.assertEqual(json.loads(call["function"]["arguments"]), {"n": 1})
            result = next(m for m in messages if m["role"] == "tool")
            self.assertEqual(result["tool_call_id"], call["id"])
            self.assertIn("pong", result["content"])
            current.return_value = dict(account, models=["deepseek-v4-pro"])
            with self.assertRaises(GuardError) as error:
                await channel.build_upstream_request(body, model)
            self.assertEqual(error.exception.status, 403)
            token.assert_awaited_once()

    def prepare_video(self):
        source = SimpleNamespace(key="oauth:" + self.key, state_key="state", label="team", provider="opendesign",
                                 model="magi-2", upstream="magi-2")
        self.enterContext(patch.object(video_routes.apikey_guard, "restriction", return_value=None))
        self.enterContext(patch.object(video_routes, "_select_video_sources", return_value=[source]))
        self.enterContext(patch.object(video_routes.concurrency, "try_acquire", return_value=True))
        self.enterContext(patch.object(video_routes.concurrency, "release"))
        self.enterContext(patch.object(video_routes, "media_db"))
        self.enterContext(patch.object(media_config, "settings", return_value={"cacheEnabled": False}))
        return source

    async def test_video_duration_validation(self):
        source = self.prepare_video()
        with (patch.object(image_catalog, "current_oauth_account", return_value=(self.key, self.account)),
              patch.object(od_media.network, "async_client") as client):
            for duration in ("bad", "10", 0, -1, True, 1.0, 1.5):
                with self.subTest(duration=duration):
                    response = await video_routes.handle_video_create(
                        {"prompt": "clouds", "duration": duration}, action="generate", key_name="test",
                        allowed_models=[], model=source.model, requested_model=source.model,
                    )
                    self.assertEqual(response.status_code, 400)
                    self.assertIn("error", json.loads(response.body))
            client.assert_not_called()

    async def test_v07_seed_fallback_consistency_and_v19_ssrf_stream_cache_rollback(self):
        # V07: brand-new account with empty models/disabled_models uses seed models consistently
        fresh = dict(self.account)
        ch = OpenDesignOAuthChannel(fresh)
        self.assertIsNotNone(ch.supports_model("glm-5.3-flash"))
        with (patch.object(oauth_manager, "get_account", return_value=fresh),
              patch.object(oauth_manager, "ensure_channel_token", return_value="sk-amr-current")):
            req = await ch.build_upstream_request(
                {"model": "glm-5.3-flash", "max_tokens": 64, "messages": [{"role": "user", "content": "hi"}]},
                "glm-5.3-flash",
                ingress_protocol="anthropic",
            )
            self.assertEqual(json.loads(req.body)["model"], "glm-5.3-flash")

        # V13: unknown upstream task state normalizes to "pending"
        self.assertEqual(od_media._task_state({"status": "mystery_upstream_state"}), "pending")

        # V19: SSRF non-public IP / scheme rejection
        for bad_url in ("http://open-design.ai/a.png", "https://127.0.0.1/a.png", "https://169.254.169.254/latest"):
            with self.subTest(url=bad_url), self.assertRaises(od_common.OpenDesignError):
                await od_media._validate_public_https_url(bad_url)

        # V19: cross-host auth stripping & streaming byte cap
        seen_headers: list[dict[str, str]] = []

        def handler(request: httpx.Request) -> httpx.Response:
            seen_headers.append(dict(request.headers))
            return httpx.Response(200, content=b"x" * 64, headers={"content-type": "application/octet-stream"})

        async with httpx.AsyncClient(transport=httpx.MockTransport(handler)) as client:
            with patch.object(od_media, "_validate_public_https_url", return_value="93.184.216.34"):
                resp = await od_media._safe_request(
                    client, "GET", "https://cdn.example.com/file.png",
                    key="sk-amr-secret", auth=False, max_bytes=128,
                )
                self.assertEqual(resp.status_code, 200)
                self.assertNotIn("authorization", {k.lower() for k in seen_headers[-1]})
                with self.assertRaises(od_common.OpenDesignError) as cap_err:
                    await od_media._safe_request(
                        client, "GET", "https://cdn.example.com/file.mp4",
                        key="sk-amr-secret", auth=False, max_bytes=16,
                    )
                self.assertEqual(cap_err.exception.status_code, 502)

        # V19 + FR03: video_routes allowed_models 403, aliased requested_model allow, 413 passthrough & cache rollback
        source = self.prepare_video()
        with patch.object(
            od_media,
            "submit_video_task",
            side_effect=od_common.OpenDesignError("media_download", status_code=413, detail="media too large"),
        ):
            too_big = await video_routes.handle_video_create(
                {"prompt": "clouds"}, action="generate", key_name="test",
                allowed_models=["video-alias"], model=source.model, requested_model="video-alias",
            )
        self.assertEqual(too_big.status_code, 413)

        binding = {
            "channel_key": source.key, "state_key": source.state_key,
            "model": source.model, "requested_model": "video-alias", "api_key_name": "test",
        }
        denied = await video_routes.handle_video_result(
            "odvid_job_2", binding=binding, key_name="test", allowed_models=["other-model"],
        )
        self.assertEqual(denied.status_code, 403)
        with (patch.object(image_catalog, "sources", return_value=[source]),
              patch.object(video_routes.auth, "channel_allowed", return_value=True),
              patch.object(od_media, "poll_video_task", return_value={"status": "pending"})):
            aliased_ok = await video_routes.handle_video_result(
                "odvid_job_2", binding=binding, key_name="test", allowed_models=["video-alias"],
            )
        self.assertEqual(aliased_ok.status_code, 200)

        with tempfile.TemporaryDirectory() as tmpdir:
            saved_paths: list[str] = []

            def fake_write(data, **kwargs):
                p = os.path.join(tmpdir, "vid.mp4")
                with open(p, "wb") as fh:
                    fh.write(data)
                saved_paths.append(p)
                return p

            video_routes.media_db.update_job.return_value = False
            with (patch.object(image_catalog, "sources", return_value=[source]),
                  patch.object(video_routes.auth, "channel_allowed", return_value=True),
                  patch.object(media_config, "settings", return_value={"cacheEnabled": True}),
                  patch.object(video_routes.media_cache, "write_bytes", side_effect=fake_write),
                  patch.object(video_routes.media_cache, "cleanup"),
                  patch.object(video_routes.media_cache, "cache_root", return_value=tmpdir),
                  patch.object(od_media, "poll_video_task", return_value={"status": "completed", "bytes": b"MP4"})):
                ok = await video_routes.handle_video_result(
                    "odvid_job_3", binding=binding, key_name="test", allowed_models=[source.model],
                )
            self.assertEqual(ok.status_code, 200)
            self.assertEqual(len(saved_paths), 1)
            self.assertFalse(os.path.exists(saved_paths[0]))

    async def test_video_id_prefix_round_trip(self):
        source = self.prepare_video()
        with (patch.object(od_media, "submit_video_task", return_value={"task_id": "job_1"}),
              patch.object(video_routes.state_db, "xai_video_job_save") as save):
            response = await video_routes.handle_video_create(
                {"prompt": "clouds"}, action="generate", key_name="test", allowed_models=[],
                model=source.model, requested_model=source.model,
            )
            self.assertEqual(response.status_code, 200)
            request_id = json.loads(response.body)["request_id"]
            self.assertEqual(request_id, "odvid_job_1")
            self.assertEqual(save.call_args.args[0], request_id)
        with (patch.object(image_catalog, "sources", return_value=[source]),
              patch.object(video_routes.auth, "channel_allowed", return_value=True),
              patch.object(od_media, "poll_video_task", return_value={"status": "pending"}) as poll):
            response = await video_routes.handle_video_result(
                request_id, binding=save.call_args.kwargs, key_name="test", allowed_models=[],
            )
            self.assertEqual(response.status_code, 200)
            self.assertEqual(json.loads(response.body)["request_id"], request_id)
            self.assertEqual(poll.await_args.args, (source, "job_1"))


if __name__ == "__main__":
    unittest.main()
