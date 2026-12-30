"""Add-session routing: real menu/control/writer and offline transport boundaries."""
from __future__ import annotations

import asyncio
import copy
import json
import threading
import time
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import Mock

import httpx
import pytest

from src import config, network, oauth_manager as om, state_db
from src.oauth import add_context, antigravity, xai
from src.oauth.workbuddy import auth as wb_auth
from src.oauth.zhipu import auth as zh_auth, runtime as zh_runtime
from src.management_control.oauth import OAuthControl, OAuthProvider, CompleteOAuthLoginCommand
from src.management_control.oauth.account_mutations import OAuthReplaceRequired


from src.proxy.connector import ProxyConnectError
from src.tests.test_oauth_overwrite_confirmation import _entry
from src.tests.test_workbuddy_lifecycle import context
from src.tests.test_zhipu_provider import credential




def route(purpose="oauth_openai", channel=""):
    chain = network._configured_proxy_chain_or_none(proxy_purpose=purpose, proxy_channel=channel, proxy_model="")
    return [name for name, _ in chain] if chain is not None else None












def test_fail_closed_and_explicit_direct_fallback_policy():
    with add_context.bind(add_context.AddAttempt("gone")):
        with pytest.raises(ProxyConnectError):
            route()
        config.update(lambda c: c["network"]["routing"].update(directFallback=True))
        assert route() == ["direct"]
    with add_context.bind(add_context.AddAttempt("group")):
        assert route() == ["one", "two", "direct"]
    config.update(lambda c: c.update(network={}))
    with add_context.bind(add_context.AddAttempt("direct")):
        assert route() == ["direct"]
    with add_context.bind(add_context.AddAttempt(None)):
        assert route() is None
    expired = add_context.AddAttempt("one", expires_at=time.time() - 1)
    with add_context.bind(expired), pytest.raises(ValueError):
        route()


@pytest.mark.parametrize("provider", ["claude", "openai", "xai", "cursor", "antigravity", "workbuddy", "zhipu"])
def test_route_published_atomically_before_init_and_default_relogin_unchanged(isolated, provider, monkeypatch):
    entry = (wb_auth.normalize_credential(dict(realm="cn", uid="fixture-user", access_token="at", refresh_token="rt"))
             if provider == "workbuddy" else credential() if provider == "zhipu" else _entry(provider))
    if provider == "antigravity": entry["project_id"] = "project"
    key = om.get_account_key(entry)
    observations = []
    def observe(cfg):
        if any(om.get_account_key(a) == key for a in cfg["oauthAccounts"]):
            # Even BEFORE the manager's reload callback: network.init reads the
            # newly published config generation and cannot see an old route.
            observations.append(route("oauth_" + provider, "oauth:" + key))
    monkeypatch.setattr(config, "_reload_callbacks", [observe])
    monkeypatch.setattr(isolated, "_post_save_account_effects", lambda *a, **k: observe(config.get()) or {})
    attempt = add_context.AddAttempt("group", provider)
    with add_context.bind(attempt):
        result = isolated.add_account_entry(context(), entry)
    assert result["status"] == "added" and observations and all(v == ["one", "two"] for v in observations)
    assert config.get()["network"]["routing"]["accounts"] == {"oauth:" + key: "group"}
    assert config.get()["network"]["routing"]["providers"] == {"openai": "two"}
    attempt.cancel()
    with add_context.bind(attempt):
        assert route("oauth_" + provider, "oauth:" + key) == ["one", "two"]
    incoming = dict(om.get_account(key), access_token="new-at")
    with add_context.bind(None):
        assert om.replace_exact_identity(key, incoming)["status"] == "replaced"
    assert route("oauth_" + provider, "oauth:" + key) == ["one", "two"]




@pytest.mark.parametrize("provider", [OAuthProvider.WORKBUDDY, OAuthProvider.ZHIPU])
def test_device_flow_keeps_proxy_across_threads_and_requires_duplicate_confirmation(isolated, monkeypatch, provider):
    ctl = isolated; seen = []
    entry = wb_auth.normalize_credential(dict(realm="cn", uid="dup", access_token="at", refresh_token="rt")) if provider is OAuthProvider.WORKBUDDY else credential("oauth", subject="device-user")
    om.add_account(entry)
    def start(**kwargs):
        seen.append(route("oauth_" + provider.value))
        payload = {"auth_url": "https://example.test/login", "status": "pending", "site": "bigmodel", "interval": 1}
        if provider is OAuthProvider.WORKBUDDY:
            # Real WorkBuddy start_login_sync includes its selected route.
            payload.update(realm="cn", workbuddy_client_profile="cli")
        return payload
    def poll(payload):
        seen.append(route("oauth_" + provider.value))
        payload.update(status="ready", entry=dict(entry, access_token="new-at"))
    monkeypatch.setattr(ctl.backend, provider.value + "_start_login", start)
    monkeypatch.setattr(ctl.backend, provider.value + "_poll_login", poll)
    with add_context.bind(add_context.AddAttempt("one", provider.value)):
        flow = ctl.start_login_flow(context(), provider, **({"site": "bigmodel"} if provider is OAuthProvider.ZHIPU else {}))
    with ThreadPoolExecutor(max_workers=1) as pool:
        with pytest.raises(OAuthReplaceRequired) as exc:
            pool.submit(ctl.poll_login_flow, context(), flow.flow_id, flow.flow_secret).result()
    key = om.get_account_key(entry)
    assert config.get()["network"]["routing"]["accounts"] == {}
    assert om.get_account(key)["access_token"] == ("at" if provider is OAuthProvider.WORKBUDDY else "fixture-biz")
    ctl.complete_login_flow(context(), flow.flow_id, flow.flow_secret,
        CompleteOAuthLoginCommand(completed=True, replace_plan_token=exc.value.plan_token))
    assert config.get()["network"]["routing"]["accounts"] == {"oauth:" + key: "one"}
    assert seen == [["one"], ["one"]]


def test_zhipu_shell_route_follows_initial_project_rename(monkeypatch):
    shell = credential("oauth", subject="new-shell", model_key="", organization_id="", project_id="")
    attempt = add_context.AddAttempt("one", "zhipu")
    with add_context.bind(attempt): om.add_account_if_identity_absent(shell)
    key = om.get_account_key(shell)
    saved = copy.deepcopy(om.get_account(key))
    scoped = dict(saved, organization_id="org", project_id="project")
    with add_context.bind(attempt): new_key, _ = zh_runtime.bind_project(key, saved, scoped)
    routes = config.get()["network"]["routing"]["accounts"]
    assert routes == {"oauth:" + new_key: "one"}
    assert route("oauth_zhipu", "oauth:" + new_key) == ["one"]


@pytest.fixture
def wire(monkeypatch):
    """No provider facade mocks: capture selected clients at the HTTP boundary."""
    import base64
    from src.proxy.connector import SOCKS5Connector, DirectConnector
    real_sync, real_async = httpx.Client, httpx.AsyncClient
    calls = []
    state = {"provider": "", "site": "bigmodel", "realm": "cn", "failure": False}
    claims = {"email": "wire@example.test", "sub": "wire-user", "exp": 4102444800,
              "https://api.openai.com/auth": {"chatgpt_account_id": "wire-workspace", "chatgpt_plan_type": "plus"}}
    token = "e30." + base64.urlsafe_b64encode(json.dumps(claims).encode()).decode().rstrip("=") + ".signature"
    tokens = {"access_token": token, "refresh_token": "wire-refresh", "id_token": token, "expires_in": 3600}
    def handler(proxy, request):
        calls.append((proxy, request.method, str(request.url)))
        if state["failure"]:
            raise httpx.ConnectError("offline proxy failure", request=request)
        path = request.url.path
        if ".well-known" in path:
            value = {"authorization_endpoint": "https://auth.x.ai/authorize", "token_endpoint": "https://auth.x.ai/token"}
        elif state["provider"] == "workbuddy":
            if path.endswith("/auth/state"):
                host = "www.codebuddy.cn" if state["realm"] == "cn" else "www.codebuddy.ai"
                value = {"state": "remote-state", "authUrl": "https://" + host + "/login"}
            elif path.endswith("/auth/token"):
                value = {"accessToken": token, "refreshToken": "wire-refresh"}
            elif path.endswith("/login/account"):
                value = {"uid": "wire-user", "nickname": "Wire"}
            else: value = {}
            value = {"code": 0, "data": value}
        elif state["provider"] == "zhipu":
            if path.endswith("/cli/init"):
                host = "bigmodel.cn" if state["site"] == "bigmodel" else "chat.z.ai"
                value = {"flow_id": "remote-flow", "authorize_url": "https://" + host + "/login",
                         "expires_at": time.time() + 300, "poll_interval_sec": 1}
            elif "/cli/poll/" in path:
                value = {"status": "ready", state["site"]: {"access_token": token}, "token": "platform-token"}
            elif path.endswith("/api/auth/z/login"): value = {"access_token": "business-token"}
            elif path.endswith("/userinfo"): value = {"sub": "wire-user", "name": "Wire"}
            elif path.endswith("/api_keys"):
                value = [{"apiKey": "wire-key", "name": "zcode-api-key"}]
            elif path.endswith("/access_tokens"):
                from src.tests.zhipu_pat_fixtures import envelope
                return httpx.Response(200, json=envelope("wire-key"))
            else: value = {"customerNumber": "wire-user", "customerName": "Wire", "organizations": [
                {"organizationId": "wire-org", "projects": [{"projectId": "wire-project", "projectType": 1}]}]}
            value = {"code": 0, "data": value}
        elif path.endswith("/auth/poll"):
            value = {"accessToken": token, "refreshToken": "wire-refresh"}
        elif path.endswith("/api/auth/me"):
            value = {"email": "wire@example.test", "name": "Wire", "id": "wire-user"}
        elif "userinfo" in path: value = {"email": "wire@example.test"}
        elif "loadCodeAssist" in path: value = {"cloudaicompanionProject": "wire-project"}
        elif path.endswith("/profile"): value = {"account": {"email": "wire@example.test"}}
        elif "accounts/check" in path: value = {"accounts": {}}
        elif "token" in path: value = tokens
        else: value = {}
        return httpx.Response(200, json=value)
    def sync_factory(**kwargs):
        proxy = kwargs.pop("proxy", None)
        return real_sync(transport=httpx.MockTransport(lambda req: handler(proxy, req)), **kwargs)
    def async_factory(connector, **kwargs):
        kwargs.pop("byte_counter", None)
        proxy = getattr(connector, "url", None)
        return real_async(transport=httpx.MockTransport(lambda req: handler(proxy, req)), **kwargs)
    monkeypatch.setattr(network.httpx, "Client", sync_factory)
    monkeypatch.setattr(SOCKS5Connector, "create_httpx_client", async_factory)
    monkeypatch.setattr(DirectConnector, "create_httpx_client", async_factory)
    monkeypatch.delenv("DISABLE_OAUTH_NETWORK_CALLS", raising=False)
    monkeypatch.delenv("PARROT_NO_REFRESH", raising=False)
    config.update(lambda c: (c["oauth"].update(mockMode=False), c.setdefault("antigravityOAuth", {}).update(tlsFingerprint={"enabled": False})))
    return state, calls










def test_async_tasks_and_real_to_thread_do_not_cross(monkeypatch):
    from src.tests.conftest import _ORIG_TO_THREAD
    async def run():
        async def one(target):
            with add_context.bind(add_context.AddAttempt(target)):
                await asyncio.sleep(0)
                return await _ORIG_TO_THREAD(route)
        return await asyncio.gather(one("one"), one("two"))
    assert asyncio.run(run()) == [["one"], ["two"]]
    assert add_context.current() is None


def test_antigravity_go_tls_path_keeps_pre_account_scope(monkeypatch):
    from src.transports import go_tls
    calls = []
    def client(**kwargs):
        calls.append(kwargs["proxy"])
        def response(req):
            value = ({"access_token": "wire-at", "refresh_token": "wire-rt"} if "token" in req.url.path else
                     {"email": "wire@example.test"} if "userinfo" in req.url.path else
                     {"cloudaicompanionProject": "wire-project"})
            return httpx.Response(200, json=value)
        return httpx.AsyncClient(transport=httpx.MockTransport(response))
    monkeypatch.setattr(go_tls, "create_client", client)
    monkeypatch.setattr(antigravity, "_mock_mode_enabled", lambda: False)
    config.update(lambda c: c.setdefault("antigravityOAuth", {}).update(tlsFingerprint={"enabled": True}))
    with add_context.bind(add_context.AddAttempt("one", "antigravity")):
        assert antigravity.complete_login_sync("code", code_verifier="verifier")["project_id"] == "wire-project"
    assert calls == ["socks5://127.0.0.1:18001"] * 3


@pytest.mark.parametrize("site", ["bigmodel", "zai"])
def test_zhipu_post_save_project_and_pat_use_persisted_route_after_exit(wire, site):
    state, calls = wire; state.update(provider="zhipu", site=site)
    entry = credential("oauth", site=site, subject="post-save-" + site, model_key="",
                       organization_id="wire-org", project_id="wire-project")
    attempt = add_context.AddAttempt("one", "zhipu")
    with add_context.bind(attempt): om.add_account_if_identity_absent(entry)
    attempt.cancel()  # Exit does not revert the already saved account route.
    key = om.get_account_key(entry)
    entry = copy.deepcopy(om.get_account(key))
    with add_context.bind(None):
        assert zh_auth.project_choices(entry, account_key=key)[0]["project_id"] == "wire-project"
        assert zh_auth.resolve_model_key(entry, account_key=key, force=True)
    assert any("api_keys" in url for _, _, url in calls)
    assert any("access_tokens" in url for _, _, url in calls)
    assert all(p == "socks5://127.0.0.1:18001" for p, _, _ in calls)




def test_zhipu_rename_failure_restores_proxy_rule(monkeypatch):
    shell = credential("oauth", subject="rollback-shell", model_key="", organization_id="", project_id="")
    attempt = add_context.AddAttempt("one", "zhipu")
    with add_context.bind(attempt): om.add_account_if_identity_absent(shell)
    key = om.get_account_key(shell)
    saved = copy.deepcopy(om.get_account(key)); before = copy.deepcopy(config.get())
    monkeypatch.setattr(state_db, "rename_runtime_channel_state", Mock(side_effect=OSError("offline rename failure")))
    with add_context.bind(attempt), pytest.raises(OSError):
        zh_runtime.bind_project(key, saved, dict(saved, organization_id="org", project_id="project"))
    assert config.get()["oauthAccounts"] == before["oauthAccounts"]
    assert config.get()["network"] == before["network"]


@pytest.mark.parametrize("target", [None, "direct"])
def test_inherit_adds_no_exclusive_rule_and_direct_is_durable(target):
    entry = _entry("claude")
    with add_context.bind(add_context.AddAttempt(target)):
        result = om.add_account_if_identity_absent(entry)
    key = result["account_key"]
    assert config.get()["network"]["routing"]["accounts"] == ({} if target is None else {"oauth:" + key: "direct"})
    assert route("oauth_anthropic", "oauth:" + key) == (["two"] if target is None else ["direct"])


def test_atomic_batch_failure_rolls_back_routes_and_success_publishes_together():
    entries = [dict(_entry("claude"), email=f"batch-{n}@example.test") for n in range(2)]
    batch = [{"candidate_id": str(n), "entry": entry} for n, entry in enumerate(entries)]
    before = copy.deepcopy(config.get())
    broken = copy.deepcopy(batch); broken[1]["entry"]["refresh_token"] = ""
    with add_context.bind(add_context.AddAttempt("group")):
        with pytest.raises(ValueError):
            om.commit_import_batch_if_unchanged([], broken, {"0": "add", "1": "add"})
        assert config.get() == before
        result = om.commit_import_batch_if_unchanged([], batch, {"0": "add", "1": "add"})
    assert result["status"] == "committed"
    assert config.get()["network"]["routing"]["accounts"] == {"oauth:" + key: "group" for key in result["added"]}
