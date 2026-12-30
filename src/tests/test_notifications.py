"""Offline notification contract and lifecycle tests."""
import copy
import json
import pytest
from src import config, notifier, state_db
from src.state_store import StateStore
from src.notifications import emit, subjects, store, delivery
from src.notifications.events import NotificationEvent, Effect
from src.notifications import content, providers


@pytest.fixture
def env(tmp_path, monkeypatch):
    cfg = copy.deepcopy(config.DEFAULT_CONFIG)
    cfg["oauthAccounts"] = [{"provider": "openai", "email": "same@example.test", "workspace_id": "w1", "workspace_name": "Team", "generationId": "nt-g1", "label": "A<b>", "enabled": True}]
    monkeypatch.setattr(config, "get", lambda: cfg)
    db = StateStore(str(tmp_path / "runtime.json"), str(tmp_path / "durable.json"))
    db.start()
    monkeypatch.setattr(state_db, "_store", db)
    queue = []
    # `enqueue_delivery` was the removed Telegram transport handoff.  Keep a
    # local queue sink for durable notification contract tests without
    # restoring that production transport API.
    monkeypatch.setattr(notifier, "enqueue_delivery", lambda key: queue.append(key) or True, raising=False)
    yield cfg, db, queue
    db.close()


def event(kind="account.quota.blocked", **kwargs):
    return NotificationEvent(kind, subjects.account("openai:same@example.test:w1"), Effect("confirmed", "account_paused" if kind.endswith("blocked") else "account_resumed"),
        {"windows": ["5h"]}, **kwargs)


def test_durable_dedup_recovery_and_old_observation(env):
    _, _, queue = env
    emit(event(version=2))
    emit(event(version=2, source="ws"))
    assert len(queue) == 2
    emit(event("account.quota.recovered", version=3))
    assert len(queue) == 4
    emit(event(version=1))
    assert len(queue) == 4
    delivery.deliver(queue[0])
    assert store.get("deliveries", queue[0])["reason"] == "recovered_before_send"
    assert {"local", "ws"} <= set(next(iter(store.items("incidents").values()))["sources"])


def test_initial_healthy_no_recovery_broadcast(env):
    assert not emit(event("account.quota.recovered"))
    assert not env[2]


def test_old_switch_and_explicit_new_switch(env):
    cfg, _, queue = env
    cfg["notifications"]["events"]["quota_disabled"] = False
    assert not emit(event())
    cfg["notifications"]["events"]["account.quota.blocked"] = True
    assert emit(event())
    assert len(queue) == 2


def test_facts_fail_closed_no_raw_exception(env):
    e = event()
    e.facts["access_token"] = "DO_NOT_STORE"
    assert not emit(e)
    assert "DO_NOT_STORE" not in json.dumps(store.items("events"))


@pytest.mark.parametrize("provider", ["claude", "openai", "xai", "cursor", "antigravity", "workbuddy", "zhipu", "virtual"])
def test_registered_provider_same_template(env, provider):
    cfg, _, _ = env
    providers.register("virtual", providers.Provider("Virtual Service", identity_fields=("nickname",), capabilities=("quota",)))
    a = {"provider": provider, "email": "test@example.test", "label": "remark", "nickname": "Nick", "site": "zai", "credential_mode": "oauth", "subject": "u", "uid": "u", "realm": "cn", "project_id": "p", "generationId": "nt-" + provider}
    cfg["oauthAccounts"] = [a]
    s = subjects.account(a)
    e = NotificationEvent("account.quota.blocked", s, Effect("confirmed", "account_paused"), {"metrics": [{"metric_id": "credit", "display_name": "积分", "kind": "credits"}]}).record()
    html = content.render(e)
    assert s.service in html and "数值未取得" in html and "0%" not in html
    assert "oauth:" not in html


def test_restart_marks_sending_unknown(env):
    _, _, queue = env
    emit(event())
    store.update_delivery(queue[0], state="sending")
    assert store.recover_queue() == [queue[1]]
    assert store.get("deliveries", queue[0])["state"] == "unknown"


def test_dynamic_reset_not_in_entitlement_key(env):
    _, _, queue = env
    for reset in ("later1", "later2"):
        emit(NotificationEvent("model.entitlement.blocked", event().subject, Effect("confirmed", "model_paused"), {"model": "m", "retry_at": reset, "error_code": "1311"}, scope="model", scope_ref="m"))
    assert len(queue) == 2


def test_queue_full_allows_next_observation(env, monkeypatch):
    monkeypatch.setattr(notifier, 'enqueue_delivery', lambda key: False)
    assert not emit(event())
    assert {r['reason'] for r in store.items('deliveries').values()} == {'queue_full'}
    monkeypatch.setattr(notifier, 'enqueue_delivery', lambda key: env[2].append(key) or True)
    assert emit(event()) and len(env[2]) == 2


def test_identity_conflict_legacy_restart_and_long_html(env, monkeypatch):
    cfg=env[0]
    old=event().subject
    cfg['oauthAccounts'].append({**cfg['oauthAccounts'][0], 'workspace_id':'w2'})
    assert subjects.current(old) is None  # duplicated generation is ambiguous, never first-match
    cfg['oauthAccounts']=cfg['oauthAccounts'][:1]
    cfg['oauthAccounts'][0].pop('generationId')
    from src import channel_state
    legacy=subjects.account(cfg['oauthAccounts'][0])
    monkeypatch.setattr(channel_state,'_legacy_oauth_generations',{})
    assert subjects.current(legacy) is None
    cfg['oauthAccounts'][0]['label']='<i>&'*500
    html=content.render(NotificationEvent('account.quota.blocked',subjects.account(cfg['oauthAccounts'][0]),Effect('unknown','account_paused'),{'metrics':[{'metric_id':'unknown','display_name':'unknown','kind':'credits'}]}).record())
    assert len(html)<3900 and '<i>' not in html and '数值未取得' in html and '0%' not in html





def publish(value):
    return emit(value, recipients=[11, 22])


class FakeOperations:
    def __init__(self):
        self.jobs, self.results = [], {}

    def submit(self, key, fn):
        self.jobs.append(fn)


@pytest.fixture
def controlled():
    """Compatibility scheduler fixture for tests that only need queue semantics."""
    return None, None, [], FakeOperations()



