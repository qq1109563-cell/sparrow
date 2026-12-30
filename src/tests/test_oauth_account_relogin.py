"""Bound TG reauthentication: real isolated storage, mocked provider I/O only."""
from __future__ import annotations

import copy
from types import SimpleNamespace
from unittest.mock import AsyncMock, Mock

import httpx
import pytest
from src.tests import _isolation
_isolation.isolate()
from src import config, log_db, oauth_manager as om, state_db
from src.management_control.errors import ManagementError
from src.management_control.oauth import OAuthControl, OAuthProvider
from src.tests.test_oauth_overwrite_confirmation import _entry
from src.tests.test_workbuddy_lifecycle import context
from src.tests.test_zhipu_provider import credential
from src.oauth.workbuddy.auth import normalize_credential



PROVIDERS = ['claude', 'openai', 'xai', 'cursor', 'antigravity', 'workbuddy', 'zhipu']
GENERIC = PROVIDERS[:5]




def account(provider, reason='auth_error', /, **kwargs):
    if provider == 'workbuddy':
        value = normalize_credential(dict(realm='cn', uid='original', access_token='old-at', refresh_token='old-rt'))
    elif provider == 'zhipu':
        value = credential('oauth', organization_id='org', project_id='project', project_key_id='key-location', model_key='')
    else:
        value = _entry(provider)
        if provider == 'antigravity':
            value['project_id'] = 'original-project'
    value.update(enabled=reason is None, disabled_reason=reason, disabled_until=None,
                 models=['chosen-model'], maxConcurrent=7, label='kept-name', extension={'keep': True})
    value.update(kwargs)
    om.add_account(value)
    key = om.get_account_key(value)
    config.update(lambda c: next(a for a in c['oauthAccounts'] if om.get_account_key(a) == key).update(
        maxConcurrent=7, extension={'keep': True}))
    return key, copy.deepcopy(om.get_account(key))






@pytest.mark.parametrize('provider', PROVIDERS)
@pytest.mark.parametrize('reason', [None, 'auth_error', 'quota', 'user'])
def test_detail_only_auth_failure_has_relogin(provider, reason):
    key, old = account(provider, reason)
    keyboard = rows(key)
    credential_label = '🔐 重新登录' if reason == 'auth_error' else ('🔄 更新凭据' if provider == 'zhipu' else '🔄 刷新 Token')
    assert [b['text'] for b in keyboard[0]] == [credential_label, '📊 刷新额度']
    expected_callback = 'oa:relogin:' if reason == 'auth_error' else ('oa:zh:refresh:' if provider == 'zhipu' else 'oa:refresh_token:')
    assert keyboard[0][0]['callback_data'].startswith(expected_callback)
    assert [b['text'] for b in keyboard[1]] == ['管理模型', '🚦 并发上限']
    assert [b['text'] for b in keyboard[2]] == ['🧹 清模型故障', '🔗 清亲和绑定']
    if reason == 'auth_error':
        assert all('刷新 Token' not in b['text'] for r in keyboard for b in r)
    else:
        assert all('重新登录' not in b['text'] for r in keyboard for b in r)
    assert om.get_account(key) == old


@pytest.mark.parametrize('status,needed', [('relogin_required', True), ('model_key_lookup_failed', False), ('project_required', False), ('ready', False)])
def test_zhipu_management_auth_is_explicit_not_network(status, needed):
    key, _ = account('zhipu', None, management_status=status)
    assert any('重新登录' in b['text'] for b in rows(key)[0]) is needed




def mock_start(monkeypatch, ctl, provider):
    if provider in ['workbuddy', 'zhipu']:
        monkeypatch.setattr(ctl.backend, provider + '_start_login', Mock(side_effect=lambda **kw: dict(
            realm='cn', site='bigmodel', status='pending', interval=1, auth_url='https://example.test/login')))
    elif provider == 'cursor':
        monkeypatch.setattr(ctl, 'cursor_generate_login', lambda: SimpleNamespace(uuid='u', verifier='v', login_url='https://example.test/login'))
    else:
        monkeypatch.setattr(ctl, provider + '_pkce_generate', lambda: ('verifier', 'challenge'))
        monkeypatch.setattr(ctl, provider + '_build_login_url', lambda *a, **k: 'https://example.test/login')
        if provider == 'xai':
            monkeypatch.setattr(ctl, 'xai_discover', lambda: {})












@pytest.mark.parametrize('provider', ['workbuddy', 'zhipu'])
@pytest.mark.parametrize('outcome', ['same', 'wrong_new', 'wrong_existing', 'wrong_scope', 'changed', 'cancelled', 'deleted'])
def test_device_save_bound_in_control_not_just_ui(isolated_accounts, monkeypatch, provider, outcome):
    ctl = isolated_accounts
    key, old = account(provider)
    mock_start(monkeypatch, ctl, provider)
    options = {'site': old['site']} if provider == 'zhipu' else {'realm': old['realm']}
    flow = ctl.start_login_flow(context(), OAuthProvider(provider), relogin_account_id=key, **options)
    incoming = dict(old, access_token='new-at', refresh_token='new-rt', models=[], maxConcurrent=1, label='login-default')
    if provider == 'zhipu':
        for field in ['organization_id', 'project_id', 'project_key_id', 'model_key']:
            incoming.pop(field, None)  # real browser login has no selected project/Key
    if outcome == 'wrong_scope':
        incoming['enterprise_id' if provider == 'workbuddy' else 'project_id'] = 'other-scope'
    elif outcome.startswith('wrong'):
        incoming['uid' if provider == 'workbuddy' else 'subject'] = 'other'
        if outcome == 'wrong_existing':
            om.add_account(incoming)
    elif outcome == 'changed':
        om.set_enabled(key, False, reason='user')
    elif outcome == 'deleted':
        om.delete_account(key)
    elif outcome == 'cancelled':
        ctl.cancel_login_flow(context(), flow.flow_id, flow.flow_secret)
    monkeypatch.setattr(ctl.backend, provider + '_poll_login', lambda p: p.update(status='ready', entry=incoming))
    before = copy.deepcopy(om.list_accounts())
    if outcome not in ['same', 'cancelled']:
        with pytest.raises(ManagementError):
            ctl.poll_login_flow(context(), flow.flow_id, flow.flow_secret)
        assert om.list_accounts() == before
        ctl._post_save_account_effects.assert_not_called()
    elif outcome == 'cancelled':
        assert ctl.poll_login_flow(context(), flow.flow_id, flow.flow_secret).status == 'cancelled'
        assert om.list_accounts() == before
    else:
        result = ctl.poll_login_flow(context(), flow.flow_id, flow.flow_secret)
        assert result.status == 'completed' and result.account_id == key
        assert ctl.poll_login_flow(context(), flow.flow_id, flow.flow_secret) == result
        saved = om.get_account(key)
        assert saved['access_token'] == 'new-at'
        assert saved['enabled'] and saved['disabled_reason'] is None
        for field in ['models', 'maxConcurrent', 'label', 'extension', 'generationId']:
            assert saved[field] == old[field]
        ctl._post_save_account_effects.assert_called_once()


@pytest.mark.parametrize('reason', [None, 'user'])
def test_zhipu_management_login_recovers_without_enabling_manual_pause(isolated_accounts, monkeypatch, reason):
    ctl = isolated_accounts
    key, old = account('zhipu', reason, management_status='relogin_required')
    mock_start(monkeypatch, ctl, 'zhipu')
    flow = ctl.start_login_flow(context(), OAuthProvider.ZHIPU, relogin_account_id=key)
    incoming = credential('oauth', model_key='', access_token='new-at')
    monkeypatch.setattr(ctl.backend, 'zhipu_poll_login', lambda p: p.update(status='ready', entry=incoming))
    assert ctl.poll_login_flow(context(), flow.flow_id, flow.flow_secret).account_id == key
    saved = om.get_account(key)
    assert not ctl.account_authentication_failed(saved)
    assert saved['enabled'] is (reason is None)
    assert saved['disabled_reason'] == reason


@pytest.mark.parametrize('realm,profile', [('cn', 'cli'), ('global', 'ide'), ('global', 'workbuddy-cli')])
def test_workbuddy_relogin_uses_original_region(isolated_accounts, monkeypatch, realm, profile):
    ctl = isolated_accounts
    key, original = account('workbuddy', realm=realm, workbuddy_client_profile=profile)
    # Real start_login_sync returns the selected region/profile with the URL.
    start = Mock(return_value=dict(status='pending', auth_url='https://example.test/login',
                                  realm=realm, workbuddy_client_profile=profile))
    monkeypatch.setattr(ctl.backend, 'workbuddy_start_login', start)
    ctl.start_login_flow(context(), OAuthProvider.WORKBUDDY, relogin_account_id=key,
                         realm='global' if realm == 'cn' else 'cn',
                         client_profile='workbuddy-cli' if profile != 'workbuddy-cli' else 'ide')
    if realm == 'cn':
        start.assert_called_once_with()
    else:
        start.assert_called_once_with(realm='global', client_profile=profile)
    assert om.get_account(key) == original




















@pytest.mark.parametrize('provider', ['workbuddy', 'zhipu'])
def test_two_bound_flows_cannot_replace_each_others_fresh_login(isolated_accounts, monkeypatch, provider):
    ctl = isolated_accounts
    key, old = account(provider)
    mock_start(monkeypatch, ctl, provider)
    flow1 = ctl.start_login_flow(context('admin-one'), OAuthProvider(provider), relogin_account_id=key)
    flow2 = ctl.start_login_flow(context('admin-two'), OAuthProvider(provider), relogin_account_id=key)
    monkeypatch.setattr(ctl.backend, provider + '_poll_login', lambda p: p.update(status='ready', entry=dict(old, access_token='new-at')))
    assert ctl.poll_login_flow(context('admin-one'), flow1.flow_id, flow1.flow_secret).status == 'completed'
    saved = copy.deepcopy(om.get_account(key))
    with pytest.raises(ManagementError):
        ctl.poll_login_flow(context('admin-two'), flow2.flow_id, flow2.flow_secret)
    assert om.get_account(key) == saved
