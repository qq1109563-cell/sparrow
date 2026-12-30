"""统一渠道默认 + 模型专属 priority 调度与 priority scheduling测试。"""

from __future__ import annotations

import asyncio
import json
import os
import sys

from src.tests import _isolation

_isolation.isolate()


def _import_modules():
    root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    if root not in sys.path:
        sys.path.insert(0, root)
    from src import affinity, channel_state, concurrency, config, load_balancing, scheduler, state_db
    from src.channel import registry
    from src.openai.channel.registration import register_factories
    return {
        "affinity": affinity,
        "concurrency": concurrency,
        "config": config,
        "load_balancing": load_balancing,
        "scheduler": scheduler,
        "state_db": state_db,
        "registry": registry,
        "channel_state": channel_state,
        "register_factories": register_factories,
    }


class ApiRecorder:
    def __init__(self):
        self.calls = []

    def __call__(self, method, data=None):
        self.calls.append((method, dict(data) if data else {}))
        return {"ok": True, "result": {}}

    def by(self, method):
        return [data for called, data in self.calls if called == method]

    def last(self, method):
        values = self.by(method)
        return values[-1] if values else None

    def clear(self):
        self.calls.clear()


def _setup(m):
    m["state_db"].init()
    m["register_factories"]()

    def mutate(cfg):
        cfg["oauthAccounts"] = []
        cfg["channels"] = []
        cfg["channelSelection"] = "smart"
        cfg["loadBalancing"] = {
            "initialized": False,
            "channelPriorityOrder": [],
            "modelPriorityOrders": {},
            "priorityOrders": {"anthropic": [], "openai": []},
        }
        cfg.setdefault("scoring", {})["explorationRate"] = 0.0

    m["config"].update(mutate)
    m["registry"].rebuild_from_config()
    m["affinity"]._initialized = False
    m["affinity"]._client_initialized = False
    m["affinity"].init()
    m["affinity"].client_init()
    m["concurrency"]._slots.clear()


def _add_api(m, name, models=("m",), protocol="anthropic"):
    m["registry"].add_api_channel({
        "name": name,
        "baseUrl": "https://example.com",
        "apiKey": "sk-testkey12345",
        "protocol": protocol,
        "models": [{"real": model, "alias": model} for model in models],
        "enabled": True,
    })
    m["registry"].rebuild_from_config()


def _candidate_keys(result):
    return [channel.key for channel, _model in result.candidates]


def _schedule(m, model, ip="1.1.1.1"):
    return m["scheduler"].schedule(
        {"model": model, "messages": [{"role": "user", "content": "hi"}]},
        "key",
        ip,
    )


def test_model_priority_overrides_unified_channel_priority_and_affinity_still_wins(m):
    _setup(m)
    _add_api(m, "anth-a", models=("m", "n"), protocol="anthropic")
    _add_api(m, "open-b", models=("m", "n"), protocol="openai-chat")
    _add_api(m, "anth-c", models=("m", "n"), protocol="anthropic")

    m["load_balancing"].save_channel_order([
        "api:anth-a", "api:open-b", "api:anth-c",
    ])
    m["load_balancing"].save_model_order("m", [
        "api:anth-c", "api:open-b", "api:anth-a",
    ])
    m["config"].update(lambda cfg: cfg.__setitem__("channelSelection", "priority"))

    assert _candidate_keys(_schedule(m, "m")) == [
        "api:anth-c", "api:open-b", "api:anth-a",
    ]
    assert _candidate_keys(_schedule(m, "n")) == [
        "api:anth-a", "api:open-b", "api:anth-c",
    ]

    # Model order is the priority layer; affinity remains the separate final layer.
    client_key = m["affinity"].make_client_key("key", "1.1.1.1", "m")
    m["affinity"].client_upsert(client_key, "api:open-b", "m")
    result = _schedule(m, "m")
    assert _candidate_keys(result) == [
        "api:open-b", "api:anth-c", "api:anth-a",
    ]
    assert result.affinity_hit is True


def test_unlisted_model_channel_appends_using_unified_default(m):
    _setup(m)
    _add_api(m, "a", models=("m",), protocol="anthropic")
    _add_api(m, "b", models=("m",), protocol="openai-chat")
    _add_api(m, "c", models=("m",), protocol="anthropic")
    m["load_balancing"].save_channel_order(["api:c", "api:b", "api:a"])
    m["load_balancing"].save_model_order("m", ["api:a"])
    m["config"].update(lambda cfg: cfg.__setitem__("channelSelection", "priority"))

    # Explicit model item first; missing candidates follow unified channel order.
    assert _candidate_keys(_schedule(m, "m")) == [
        "api:a", "api:c", "api:b",
    ]


def test_legacy_family_orders_migrate_to_one_stable_channel_order(m):
    _setup(m)
    _add_api(m, "a1", protocol="anthropic")
    _add_api(m, "o1", protocol="openai-chat")
    _add_api(m, "a2", protocol="anthropic")
    _add_api(m, "o2", protocol="openai-chat")
    m["load_balancing"].save_family_order("anthropic", ["api:a2", "api:a1"])
    m["load_balancing"].save_family_order("openai", ["api:o2", "api:o1"])

    migrated = m["load_balancing"].initialize_priority_orders()
    # Rank 0 from both families, then rank 1; registry order breaks equal ranks.
    assert migrated == ["api:a2", "api:o2", "api:a1", "api:o1"]
    cfg = m["config"].get()["loadBalancing"]
    assert cfg["channelPriorityOrder"] == migrated
    assert cfg["priorityOrders"]["anthropic"] == ["api:a2", "api:a1"]
    assert cfg["priorityOrders"]["openai"] == ["api:o2", "api:o1"]


def test_channel_remove_and_rename_sync_unified_and_all_model_orders(m):
    _setup(m)
    _add_api(m, "a", models=("m1", "m2"), protocol="anthropic")
    _add_api(m, "b", models=("m1", "m2"), protocol="openai-chat")
    m["load_balancing"].save_channel_order(["api:b", "api:a"])
    m["load_balancing"].save_model_orders({
        "m1": ["api:a", "api:b"],
        "m2": ["api:b", "api:a"],
    })

    m["registry"].update_api_channel("b", {"name": "renamed"})
    lb = m["config"].get()["loadBalancing"]
    assert lb["channelPriorityOrder"] == ["api:renamed", "api:a"]
    assert lb["modelPriorityOrders"]["m1"] == ["api:a", "api:renamed"]
    assert lb["modelPriorityOrders"]["m2"] == ["api:renamed", "api:a"]

    m["registry"].delete_api_channel("renamed")
    lb = m["config"].get()["loadBalancing"]
    assert lb["channelPriorityOrder"] == ["api:a"]
    assert lb["modelPriorityOrders"]["m1"] == ["api:a"]
    assert lb["modelPriorityOrders"]["m2"] == ["api:a"]


def test_priority_sorts_available_and_saturated_separately(m):
    _setup(m)
    _add_api(m, "a")
    _add_api(m, "b")
    m["registry"].update_api_channel("a", {"maxConcurrent": 1})
    m["load_balancing"].save_channel_order(["api:a", "api:b"])
    m["config"].update(lambda cfg: cfg.__setitem__("channelSelection", "priority"))

    channel = m["registry"].get_channel("api:a")
    effect_key = m["channel_state"].effect_key(channel)
    assert asyncio.run(m["concurrency"].try_acquire(effect_key)) is True
    try:
        result = _schedule(m, "m")
        assert _candidate_keys(result) == ["api:b"]
        assert [channel.key for channel, _model in result.saturated] == ["api:a"]
    finally:
        m["concurrency"].release(effect_key)


def main():
    modules = _import_modules()
    original = json.loads(json.dumps(modules["config"].get()))
    tests = [
        test_model_priority_overrides_unified_channel_priority_and_affinity_still_wins,
        test_unlisted_model_channel_appends_using_unified_default,
        test_legacy_family_orders_migrate_to_one_stable_channel_order,
        test_channel_remove_and_rename_sync_unified_and_all_model_orders,
        test_priority_sorts_available_and_saturated_separately,
    ]
    passed = 0
    try:
        for test in tests:
            try:
                test(modules)
                passed += 1
            except Exception as exc:
                print(f"  [FAIL] {test.__name__}: {exc}")
                import traceback
                traceback.print_exc()
    finally:
        modules["config"].update(lambda cfg: (cfg.clear(), cfg.update(original)))
    print(f"\nRESULT: {passed} / {len(tests)} passed")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())
