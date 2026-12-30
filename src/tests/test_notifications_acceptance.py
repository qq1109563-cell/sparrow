"""Approved notification acceptance matrix for durable notifications."""
import copy
import json
import os
from dataclasses import replace
import pytest
from src import notifier, state_db, config
from src.state_store import StateStore
from src.notifications import subjects, store, content, delivery, reporting, providers
from src.notifications.catalog import CATALOG, enabled, Spec, register
from src.notifications.events import NotificationEvent, Effect, Subject
from src.tests.test_notifications import event, publish


@pytest.fixture
def env(tmp_path, monkeypatch):
    """Create the durable notification store without the removed transport API."""
    cfg = copy.deepcopy(config.DEFAULT_CONFIG)
    cfg["oauthAccounts"] = [{
        "provider": "openai",
        "email": "same@example.test",
        "workspace_id": "w1",
        "workspace_name": "Team",
        "generationId": "nt-g1",
        "label": "A<b>",
        "enabled": True,
    }]
    monkeypatch.setattr(config, "get", lambda: cfg)
    db = StateStore(str(tmp_path / "runtime.json"), str(tmp_path / "durable.json"))
    db.start()
    monkeypatch.setattr(state_db, "_store", db)
    queue = []
    monkeypatch.setattr(
        notifier, "enqueue_delivery", lambda key: queue.append(key) or True, raising=False
    )
    yield cfg, db, queue
    db.close()


SCENES = {
    'account.auth.refreshed': ({'expires_at': '未取得'}, 'confirmed', 'auth_refreshed'),
    'account.auth.refresh_failed': ({'error_code': 'network_timeout', 'retryable': True, 'auth_error': False, 'advice': '稍后重试'}, 'unchanged', 'not_disabled'),
    'account.auth.recovered': ({'expires_at': '2027-01-01T00:00:00Z'}, 'confirmed', 'auth_refreshed'),
    'account.quota.blocked': ({'windows': ['5h'], 'threshold': 95, 'metrics': [{'metric_id': '5h', 'display_name': '5小时', 'kind': 'percent', 'used': 96, 'unit': '%'}]}, 'confirmed', 'account_paused'),
    'account.quota.recovered': ({'windows': [], 'metrics': []}, 'confirmed', 'still_paused'),
    'model.quota.blocked': ({'models': ['m'], 'pool': '自有模型额度池', 'count': 1}, 'confirmed', 'model_paused'),
    'model.quota.recovered': ({'models': ['m'], 'pool': '自有模型额度池', 'count': 1}, 'confirmed', 'model_resumed'),
    'account.access.blocked': ({'error_code': '1309', 'error_reason': '套餐已到期或失效，续订后手动启用'}, 'confirmed', 'account_paused'),
    'account.credits.started': ({'metrics': []}, 'confirmed', 'credits_allowed'),
    'account.action.attention': ({'operation': '自动签到', 'result': 'unknown', 'error_code': 'result_unknown'}, 'unknown', 'action_unknown'),
    'account.benefit.granted': ({'operation': '领取', 'result': '新增尚未核实', 'inventory': [{'name': '周卡库存', 'count': 2}]}, 'confirmed', 'benefit_saved'),
    'account.catalog.changed': ({'added': ['new'], 'removed': ['old']}, 'confirmed', 'catalog_updated'),
    'request.model.changed': ({'requested_model': 'asked', 'outbound_model': 'sent', 'actual_model': 'reported', 'request_id': 'safe-rid'}, 'confirmed', 'model_changed'),
    'request.model.conflict': ({'requested_model': 'asked', 'outbound_model': 'sent', 'signals': [{'source': 'header', 'models': ['a']}, {'source': 'body', 'models': ['b']}]}, 'confirmed', 'model_conflict'),
    'request.upload.large': ({'model': 'm', 'size_mb': 47.5, 'upload_seconds': 186, 'api_key_name': 'fixture-key', 'request_id': 'safe-rid'}, 'confirmed', 'upload_extended'),
    'api_key.guard.warning': ({'api_key_name': 'fixture-key', 'error_reason': '请求参数错误', 'guard_rule': 'continuous', 'count': 5, 'total': 5}, 'confirmed', 'key_warning'),
    'api_key.guard.suspended': ({'api_key_name': 'fixture-key', 'error_reason': '模型不支持此推理设置', 'guard_rule': 'repeated', 'count': 20, 'total': 40, 'level': 1, 'suspended_until': 1792109100000}, 'confirmed', 'key_suspended'),
    'api_key.guard.permanent': ({'api_key_name': 'fixture-key', 'error_reason': '模型不存在', 'guard_rule': 'continuous', 'count': 10, 'total': 10, 'level': 4}, 'confirmed', 'key_permanent'),
    'error.rule.matched': ({'rule_name': 'MiniMax Token Plan 用尽', 'category': '额度用尽', 'model': 'm', 'error_code': '2067', 'reset_at': '2027-01-01T00:00:00Z'}, 'confirmed', 'rule_applied'),
    'channel.model.frozen': ({'model': 'm', 'count': 6, 'error_code': 'repeated_upstream_failure'}, 'confirmed', 'model_paused'),
    'channel.model.recovered': ({'model': 'm', 'previous': '永久冻结'}, 'confirmed', 'model_resumed'),
    'model.entitlement.blocked': ({'model': 'm', 'error_code': '1311', 'retry_at': '2027-01-01T00:00:00Z'}, 'confirmed', 'model_paused'),
    'model.entitlement.recovered': ({'model': 'm', 'previous': '套餐排除冷却'}, 'confirmed', 'model_resumed'),
    'routing.unavailable': ({'model': 'm', 'ingress': 'responses_ws', 'exclusions': [{'subject': 'Fixture', 'reason': 'disabled'}]}, 'confirmed', 'route_blocked'),
    'system.responses_store.failed': ({'model': 'm', 'response_id': 'resp_fixture', 'error_code': 'OSError'}, 'failed', 'history_unavailable'),
    'operation.completed': ({'operation': '初始化', 'result': '各阶段已完成', 'saved': True, 'stages': [{'name': '模型目录', 'status': 'succeeded'}]}, 'confirmed', 'saved'),
    'operation.attention': ({'operation': '初始化', 'result': '部分完成', 'saved': True, 'stages': [{'name': '模型目录', 'status': 'failed'}, {'name': '额度快照', 'status': 'succeeded'}]}, 'confirmed', 'saved'),
}


def scene(kind):
    facts, status, code = SCENES[kind]
    subject = subjects.system() if kind.startswith('system.') else subjects.system('请求路由', kind='route') if kind.startswith('routing.') \
        else subjects.system('请求上传', kind='route') if kind.startswith('request.upload.') else event().subject
    scope = 'model' if kind.startswith(('model.', 'channel.')) else 'account'
    if kind.startswith('api_key.guard.'):
        subject, scope = subjects.system('API Key 异常保护'), 'system'
    return NotificationEvent(kind, subject, Effect(status, code), copy.deepcopy(facts), scope=scope,
                             scope_ref='m' if scope == 'model' else '', occurred_at=1792108800)


@pytest.mark.parametrize('kind', ['account.quota.recovered', 'model.quota.recovered', 'account.auth.recovered', 'channel.model.recovered', 'model.entitlement.recovered'])
@pytest.mark.parametrize('status', ['unknown', 'failed', 'unchanged'])
def test_unverified_recovery_rejected(env, kind, status):
    sample = scene(kind)
    with pytest.raises(ValueError):
        replace(sample, effect=Effect(status, sample.effect.code)).record()


def test_scene_specific_copy_and_long_fallback_truth(env):
    assert '重试' not in content.render(scene('account.auth.refreshed').record())
    assert '套餐开放前跳过' not in content.render(scene('model.entitlement.recovered').record())
    assert '累计失败次数：6' in content.render(scene('channel.model.frozen').record())
    subject = replace(event().subject, scopes=tuple(('作用域'*50, '<&>'*200) for _ in range(60)))
    e = NotificationEvent('account.quota.blocked', subject, Effect('unknown', 'account_paused'), {'windows': []}).record()
    text = content.render(e)
    assert '实际影响尚未确认' in text and '（待核实）' in text
    assert '已暂停调用此账号' not in text and len(text) < 3900


@pytest.mark.parametrize('kind,facts', [
    ('request.model.changed', {'requested_model':'x', 'outbound_model':'x', 'actual_model':'X'}),
    ('request.model.conflict', {'requested_model':'x', 'outbound_model':'x', 'signals':[{'source':'a', 'models':['x']}]}),
    ('account.auth.refresh_failed', {'error_code':'Bearer secret', 'retryable':True, 'auth_error':False}),
    ('account.catalog.changed', {'added':[], 'removed':[]}),
])
def test_invalid_scene_combinations_fail_closed(env, kind, facts):
    with pytest.raises(ValueError):
        replace(scene(kind), facts=facts).record()


def test_future_event_registration_requires_contract(env, monkeypatch):
    with pytest.raises(ValueError):
        register('virtual.empty', Spec('Empty', 'virtual', None, ()))
    monkeypatch.setattr('src.notifications.catalog.CATALOG', dict(CATALOG))
    register('virtual.typed', Spec('Virtual fact', 'virtual', None, ('result',), required=('result',), effects=('saved',)))


def test_episodic_new_grants_not_suppressed_or_capacity_leak(env, monkeypatch):
    monkeypatch.setattr(store, 'MAX_INCIDENTS', 3)
    monkeypatch.setattr(store, 'MAX_EVENTS', 4)
    for i in range(9):
        value = replace(scene('account.benefit.granted'), correlation_ref=str(i))
        assert publish(value)
        for key in env[2][-2:]:
            delivery.deliver(key)
            assert store.get('deliveries', key)['state'] == 'sent'
        assert not publish(value)
    assert len(store.items('incidents')) <= 3
    assert len(store.items('events')) <= 4
    assert not any(v['active'] for v in store.items('incidents').values())


def test_routing_reasons_are_grouped_translated_and_advised(env):
    exclusions = [{'subject': 'OpenAI · a@example.test（Personal）', 'reason': 'global_model_disabled'},
                  {'subject': 'Antigravity · a@example.test', 'reason': 'source_model_disabled'},
                  {'subject': 'Cursor · a@example.test', 'reason': 'global_model_disabled'},
                  {'subject': 'Claude · c@example.test', 'reason': 'cooldown', 'detail': 'permanent'},
                  {'subject': 'Claude · d@example.test', 'reason': 'disabled_reason', 'detail': 'quota'}]
    sample = replace(scene('routing.unavailable'), facts={'model': 'gpt-x', 'ingress': 'responses', 'exclusions': exclusions,
                                                          'api_key_name': 'msdev', 'request_id': 'rid'})
    text = content.render(sample.record())
    lines = text.splitlines()
    assert lines[:3] == ['❌ <b>无可用渠道 · gpt-x</b>', '来源 Key：msdev', '入口：Responses API']
    assert lines[4:7] == ['模型已在模型中心全局停用（2 个渠道）', '· OpenAI · a@example.test（Personal）', '· Cursor · a@example.test']
    assert '· Claude · c@example.test（永久冻结）' in lines and '· Claude · d@example.test（额度用尽）' in lines
    assert '处理：在模型详情中启用该模型，或让 msdev 改用其他模型。' in text
    assert '_disabled' not in text and 'rid' not in text and '本地编号' not in text
    none = replace(sample, facts={**sample.facts, 'exclusions': []})
    assert '没有任何渠道提供此模型' in content.render(none.record())


def test_muted_recipient_upgrade_and_family_disabled_recovery(env):
    publish(event());first=store.get('deliveries',env[2][0])
    store.mutate('policy',lambda rows:rows.update({f"mute:11:{first['incident_id']}":{'until':9999999999}, f"recipient:22:{event().subject.generation}:quota":{'disabled':True}}))
    env[2].clear()
    publish(replace(event(), facts={'windows':['5h','7d']}, severity='error'))
    assert len(env[2])==1
    publish(event('account.quota.recovered'))
    assert len(env[2])==2 and store.get('deliveries',env[2][-1])['recipient']==11


def test_refresh_failure_actual_committed_truth(env, monkeypatch):
    from src import oauth_manager as om, oauth_refresh_failure
    import httpx
    account=env[0]['oauthAccounts'][0];key='openai:same@example.test:w1'
    expected=om.account_state_key(account)
    calls=[]
    def setter(*args,**kwargs):calls.append((args,kwargs));raise OSError('SECRET')
    monkeypatch.setattr(om,'set_enabled',setter)
    req=httpx.Request('POST','https://auth.example.test/token')
    failure=httpx.HTTPStatusError('SECRET',request=req,response=httpx.Response(401,request=req))
    info,effect=oauth_refresh_failure.apply(key,failure,expected_state_key=expected)
    assert info.auth_error and effect==Effect('failed','disable_failed') and len(calls)==1
    report=NotificationEvent('account.auth.refresh_failed',subjects.account(account),effect,{'error_code':info.code,'retryable':info.retryable,'auth_error':info.auth_error}).record()
    assert '暂停账号时保存失败' in content.render(report) and account['enabled']
    calls.clear()
    info,effect=oauth_refresh_failure.apply(key,httpx.ReadTimeout('SECRET'),expected_state_key=expected)
    assert effect==Effect('unchanged','not_disabled') and not calls


def test_auth_recovery_only_once_across_credential_and_background(env):
    sample=scene('account.auth.refresh_failed');publish(sample)
    reporting.refreshed('openai:same@example.test:w1',source='credential_commit',recovery_only=True)
    reporting.refreshed('openai:same@example.test:w1',source='background')
    assert len(env[2])==4
    assert [e['event_type'] for e in store.items('events').values()]==['account.auth.refresh_failed','account.auth.recovered']


def test_all_four_store_routes_share_system_incident_not_provider(env):
    from src.notifications import store_failed
    for source in ('native_responses','responses_nonstream','chat_responses_stream','anthropic_responses_stream'):
        store_failed(model='m',api_key_name='display-only',response_id='safe-id',error=OSError('SECRET_PATH'),source=source)
    assert len(env[2])==2
    records=list(store.items('events').values())
    assert len(records)==4 and all(e['subject']['kind']=='system' and e['effect']['code']=='history_unavailable' for e in records)
    assert 'SECRET_PATH' not in json.dumps(records)
    assert len(next(iter(store.items('incidents').values()))['sources'])==4


def test_generation_rename_retains_incident_and_historical_name(env,monkeypatch):
    from src import channel_state
    original=event().subject
    publish(event())
    account=env[0]['oauthAccounts'][0]
    old_key='oauth:openai:same@example.test:w1'
    account['email']='renamed@example.test';account['label']='New Name'
    monkeypatch.setattr(channel_state,'_aliases',dict(channel_state._aliases))
    channel_state._install_alias(old_key,'oauth:openai:renamed@example.test:w1')
    renamed=subjects.account(account)
    assert subjects.current(original)['account']['label']=='New Name'
    assert not publish(replace(event(),subject=renamed))
    stored=next(iter(store.items('events').values()))
    assert stored['subject']['label']=='A<b>'
    assert store.incident_for('account.quota.blocked',original)==store.incident_for('account.quota.blocked',renamed)


def test_registered_units_unknown_never_zero(env):
    ag=providers.REGISTRY['antigravity'].facts({'antigravity':{'known':True,'credit_amount':12.5}})
    assert ag[-1]['remaining']==12.5 and ag[-1]['kind']=='credits'
    missing=providers.REGISTRY['antigravity'].facts({'antigravity':{'known':False}})
    assert 'remaining' not in missing[-1]
    zh=providers.REGISTRY['zhipu'].facts({'zhipu':{'limits':[{'type':'TIME_LIMIT','remaining':40,'usage':999,'currentValue':44}]}})
    assert zh[-1]['kind']=='requests' and zh[-1]['remaining']==40
    assert 'used' not in zh[-1] and 'total' not in zh[-1]


def test_initialization_result_not_silenced_and_continuation_does_not_persist_secret(env):
    from src.notifications.operations import present
    env[0]['notifications']['enabled']=False
    result=present(11,None,event().subject,operation='导入结果',stages=[{'name':'账户保存','status':'succeeded'}],
        result_text='请发送账户名称',continuation=[[{'text':'跳过命名','callback_data':'oa:zh:name_skip:nonce'}]])
    rows=list(store.items('deliveries').values())
    assert len(rows)==1 and rows[0]['transactional'] and rows[0]['state']=='queued'
    assert 'nonce' not in json.dumps(store.items('events'))


def test_legacy_migration_cannot_erase_new_durable_notification_domains(env):
    publish(event())
    before={domain:store.items(domain) for domain in ('events','incidents','deliveries','policy')}
    env[1].install_migration({'performance_stats':{},'workbuddy_actions':{}})
    assert before=={domain:store.items(domain) for domain in before}


def test_translation_failure_alert_uses_switch_and_links_settings(monkeypatch):
    from src import notifier, translation
    sent = []
    monkeypatch.setattr(notifier, 'notify_event', lambda key, text, **kw: sent.append((key, text, kw)) or True)
    monkeypatch.setattr(translation, '_consecutive_failures', 0)
    translation._record_failure({'failureAlertThreshold': 1, 'model': 'tr-<main>', 'fallbackModel': 'tr-backup'})
    (key, text, kw), = sent
    assert key == 'translation_failed' and 'tr-&lt;main&gt;' in text
    assert kw['reply_markup']['inline_keyboard'][0][0]['callback_data'] == 'nt:open:translation'

