"""Real notification storage and inbox."""
import json
import time

import pytest

from src import notifications
from src.apikey_guard_notify import notify
from src.notifications import inbox, store
from src.notifications.catalog import settings_entries
from src.tests.test_notifications import env  # noqa: F401


pytestmark = pytest.mark.asyncio


def decision(event_id, level=0, **changes):
    now = int(time.time() * 1000)
    return {"id": event_id, "level": level, "permanent": level == 4,
            "reason": "请求参数错误", "triggeredAt": now,
            "until": now + 300_000 if 0 < level < 4 else None,
            "rule": "continuous", "count": 10 if level else 5, "total": 10 if level else 5,
            **changes}


async def test_each_guard_decision_reaches_inbox_and_every_recipient_once(env):
    warning = decision("warn")
    pause = decision("first", 1, rule="repeated", count=20, total=40)
    pause["until"] = (pause["until"] // 1000) * 1000 + 123
    later = {**pause, "id": "second", "level": 2, "until": pause["triggeredAt"] + 1_800_000}
    for event, details in [("warning", warning), ("warning", warning),
                           ("warning", decision("next-window")), ("suspended", pause),
                           ("suspended", later), ("permanent", decision("last", 4))]:
        await notify("client-a", event, details)

    items, total, unread = inbox.listing("unread", 1, 20)
    assert total == unread == len(store.items("events")) == 5
    assert all(i["status"] is None and i["count"] == 1 for i in items)
    assert all(i["subject"] == "来源 Key：client-a" and "请求参数错误" in i["summary"] for i in items)
    assert sorted(i["tone"] for i in items) == ["critical", "error", "error", "warning", "warning"]
    assert len(store.items("deliveries")) == 0


async def test_existing_switches_and_web_only_installations(env):
    cfg, _, queue = env
    flags = dict(settings_entries())
    assert [flags["apiKeyGuard" + name.title()] for name in ("warning", "suspended", "permanent")] == [
        "api_key.guard.warning", "api_key.guard.suspended", "api_key.guard.permanent"]
    cfg["notifications"] = {"enabled": False}
    await notify("client-a", "warning", decision("off"))
    assert not queue and inbox.listing("unread", 1, 10)[2] == 0
    cfg["notifications"] = {"events": {"api_key.guard.warning": False}}
    await notify("client-a", "warning", decision("muted"))
    await notify("client-a", "suspended", decision("pause", 1))
    assert inbox.listing("unread", 1, 10)[2] == 1
    await notify("client-a", "permanent", decision("web", 4))
    items, _, unread = inbox.listing("unread", 1, 10)
    assert unread == 1 and items[0]["type"] == "api_key.guard.permanent" and len(queue) == 0


async def test_credentials_never_enter_storage_links_or_messages(env):
    secret = "custom-private-key"
    env[0]["apiKeys"] = {"client-a": {"key": secret}, "legacy": "legacy-private-key"}
    await notify("client-a", "warning", decision(secret, rule="repeated", count=20, total=41,
                 reason="模型 <a&b> 不支持此设置", body="private-body", token=secret, account="private-account"))
    await notify(secret, "warning", decision("redacted", reason="错误：legacy-private-key"))
    await notify("task-background", "warning", decision("literal", reason="错误：sk-not-for-display"))
    items, _, count = inbox.listing("unread", 1, 10)
    assert count == 3 and any(i["subject"] == "来源 Key：task-background" for i in items)
    assert any("<a&b>" in i["summary"] for i in items)
    assert any(not i["links"] and "已隐藏" in i["summary"] for i in items)
    stored = [store.db().items(domain) for domain in store.DOMAINS]
    wire = json.dumps([stored, items], ensure_ascii=False)
    for value in (secret, "legacy-private-key", "sk-not-for-display", "private-body", "private-account"):
        assert value not in wire


async def test_publish_failure_is_auxiliary_and_does_not_log_details(env, monkeypatch, capsys):
    def fail(event):
        raise RuntimeError("private-error")
    monkeypatch.setattr(notifications, "emit", fail)
    await notify("client-a", "warning", decision("failed"))
    assert not env[2] and "private-error" not in capsys.readouterr().out
