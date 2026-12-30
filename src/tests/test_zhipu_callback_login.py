"""Zhipu callback login and provider exchange tests."""
from __future__ import annotations

import copy
import time
from urllib.parse import parse_qs, urlsplit, urlencode

import pytest
from src.tests.zhipu_pat_fixtures import envelope, pat
from src import oauth_manager as om, state_db
from src.management_control.errors import ManagementError
from src.management_control.oauth import OAuthProvider
from src.tests.test_workbuddy_lifecycle import context
from src.oauth.zhipu import auth, common
from src.tests.test_zhipu_provider import account_env


@pytest.fixture
def callback_env(onboarding, monkeypatch):
    control, calls, downloads, failures = onboarding
    wire = common.request
    observed = []
    profile = {"user_id": "callback-user", "name": "官方用户名", "email": "user@example.test"}
    def request(url, **kw):
        observed.append((url, kw))
        if url.endswith("/cli/init"):
            site = kw["body"]["provider"]
            host = "https://bigmodel.cn/login" if site == "bigmodel" else "https://chat.z.ai/api/oauth/authorize"
            query = {"state": "official-flow-state", "redirect" if site == "bigmodel" else "redirect_uri":
                     common.PLATFORM_ORIGIN + "/api/v1/oauth/cli/callback/" + site}
            return {"authorize_url": host + "?" + urlencode(query), "flow_id": site,
                    "expires_at": time.time() + 300, "poll_interval_sec": 1}
        if "/cli/poll/" in url:
            site = url.rsplit("/", 1)[-1]
            return {"status": "ready", "token": "platform-token", "user": copy.deepcopy(profile),
                    site: {"access_token": "oauth-token"}}
        if url.endswith("/oauth/token"):
            site = kw["body"]["provider"]
            assert kw["body"]["redirect_uri"] == auth.CALLBACK_URI
            return {"token": "platform-token", "user": copy.deepcopy(profile), site: {"access_token": "oauth-token"}}
        if url.endswith("/api/auth/z/login"):
            assert kw["body"] == {"token": "oauth-token"}
            return {"access_token": "business-token"}
        if url.endswith("/api/oauth/userinfo"):
            return {"sub": "callback-user", "preferred_username": "国际站用户名"}
        if url.endswith("getCustomerInfo"):
            return {"customerNumber": "callback-user", "nickName": "中国站昵称", "organizations": [
                {"organizationId": "org", "organizationName": "默认机构", "projects": [
                    {"projectId": "project", "projectName": "默认项目", "projectType": "1"}]}]}
        if url.endswith("/api_keys"):
            assert kw.get("method", "GET") == "GET", "login must never create a Key"
            return [{"apiKey": "existing-id", "name": "zcode-api-key"}]
        if url.endswith("/access_tokens"):
            assert kw["method"] == "POST"
            return envelope(url.split("/")[-2])
        return wire(url, **kw)
    monkeypatch.setattr(common, "request", request)
    yield control, observed, profile


def callback(flow, *, site="bigmodel"):
    state = parse_qs(urlsplit(flow.auth_url).query)["state"][0]
    return auth.CALLBACK_URI + "?" + urlencode({"authCode" if site == "bigmodel" else "code": "one-use-code", "state": state})


@pytest.mark.parametrize("site", ["bigmodel", "zai"])
def test_callback_flow_preserves_user_name_and_custom_rename(callback_env, site):
    control, observed, _ = callback_env
    ctx = context()
    flow = control.start_zhipu_callback_login(ctx, site=site)
    query = parse_qs(urlsplit(flow.auth_url).query)
    assert query["redirect" if site == "bigmodel" else "redirect_uri"] == [auth.CALLBACK_URI]
    poll = control.submit_zhipu_callback(ctx, flow.flow_id, flow.flow_secret, callback(flow, site=site))
    assert poll.status == "completed" and poll.account_preview["label"] == "官方用户名"
    assert om.get_account(poll.account_id)["project_key_id"] == "existing-id"
    assert om.get_account(poll.account_id)["project_id"] == "project"
    project_flow = control.start_zhipu_project_selection(ctx, poll.account_id)
    result = control.select_zhipu_project(ctx, project_flow.flow_id, project_flow.flow_secret, organization_id="org", project_id="project")
    result.post_save["model_sync_future"].result(10)
    saved = om.get_account(result.account_id)
    assert saved["label"] == "官方用户名" and saved["project_key_id"] == "existing-id"
    assert state_db.quota_load(result.account_id) and saved["models"]
    assert len([url for url, kw in observed if url.endswith("/oauth/token")]) == 1
    assert not any("/cli/poll/" in url for url, _ in observed)
    with pytest.raises(ManagementError):
        control.submit_zhipu_callback(ctx, flow.flow_id, flow.flow_secret, callback(flow, site=site))
    om.mutate_account_if_unchanged(result.account_id, copy.deepcopy(saved), lambda a: a.update(label="我的老号"))
    again = control.start_zhipu_callback_login(ctx, site=site)
    again_poll = control.submit_zhipu_callback(ctx, again.flow_id, again.flow_secret, callback(again, site=site))
    assert again_poll.status == "completed" and again_poll.account_id == result.account_id
    project_flow = control.start_zhipu_project_selection(ctx, again_poll.account_id)
    replaced = control.select_zhipu_project(ctx, project_flow.flow_id, project_flow.flow_secret, organization_id="org", project_id="project")
    replaced.post_save["model_sync_future"].result(10)
    assert replaced.account_id == result.account_id and om.get_account(result.account_id)["label"] == "我的老号"


@pytest.mark.parametrize("site,expected", [("bigmodel", "中国站昵称"), ("zai", "国际站用户名")])
def test_missing_backend_name_uses_official_profile(callback_env, site, expected):
    control, _, profile = callback_env
    profile.clear()
    flow = control.start_zhipu_callback_login(context(), site=site)
    result = control.submit_zhipu_callback(context(), flow.flow_id, flow.flow_secret, callback(flow, site=site))
    assert result.account_preview["label"] == expected


@pytest.mark.parametrize("change", ["state", "host", "duplicate", "no_code", "fragment"])
def test_invalid_callback_rejected_before_any_exchange(callback_env, change):
    control, observed, _ = callback_env
    flow = control.start_zhipu_callback_login(context(), site="zai")
    url = callback(flow, site="zai")
    if change == "state": url = url.replace("state=", "state=wrong")
    elif change == "host": url = url.replace("127.0.0.1", "example.test")
    elif change == "duplicate": url += "&code=other"
    elif change == "no_code": url = url.replace("code=one-use-code", "unrelated=none")
    else: url += "#extra"
    with pytest.raises(ValueError, match="invalid_callback"):
        control.submit_zhipu_callback(context(), flow.flow_id, flow.flow_secret, url)
    assert not observed


def test_callback_actor_cancel_and_lost_exchange_cannot_replay(callback_env, monkeypatch):
    control, observed, _ = callback_env
    ctx = context()
    flow = control.start_zhipu_callback_login(ctx, site="zai")
    with pytest.raises(ManagementError):
        control.submit_zhipu_callback(context("other"), flow.flow_id, flow.flow_secret, callback(flow, site="zai"))
    assert not observed
    control.cancel_login_flow(ctx, flow.flow_id, flow.flow_secret)
    with pytest.raises(ManagementError):
        control.submit_zhipu_callback(ctx, flow.flow_id, flow.flow_secret, callback(flow, site="zai"))
    flow = control.start_zhipu_callback_login(ctx, site="zai")
    calls = []
    def lost(url, **kw):
        calls.append(url)
        raise common.ZhipuError("request", "network")
    monkeypatch.setattr(common, "request", lost)
    with pytest.raises(common.ZhipuError):
        control.submit_zhipu_callback(ctx, flow.flow_id, flow.flow_secret, callback(flow, site="zai"))
    with pytest.raises(ValueError, match="already_submitted"):
        control.submit_zhipu_callback(ctx, flow.flow_id, flow.flow_secret, callback(flow, site="zai"))
    assert len(calls) == 1
