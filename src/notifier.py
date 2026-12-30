"""管理员通知抽象。

提供统一的通知接口。默认实现输出到 stdout。

**关键设计：notify() 永远不阻塞调用方**。
- 通知调用方不应被慢速外部操作阻塞
- 因此 notify() 把文本推入队列，由独立 daemon 线程消费

使用：
  - 服务内部任何需要告知运维的事件都调 `notifier.notify(text)`
  - 同步 / 异步上下文都安全
"""

from __future__ import annotations

import queue
import threading
from typing import Optional

_lock = threading.Lock()

# 异步发送队列：notify() 入队，worker 出队并输出
_queue: "queue.Queue[tuple]" = queue.Queue(maxsize=1000)
_worker_thread: Optional[threading.Thread] = None
_worker_started = False


def escape_html(s) -> str:
    """对用户提供的字符串做 HTML 字符 escape，供通知文案中嵌入用户内容前调用。

    通知 handler 不会再对整段文本做 escape（否则 <b>/<code> 等标签也会被转义），
    所以**调用方负责** escape 任何来自用户/外部的字符串。
    """
    return (str(s).replace("&", "&amp;")
                  .replace("<", "&lt;")
                  .replace(">", "&gt;"))


_PROVIDER_BTN_EMOJI = {"claude": "🅰️", "anthropic": "🅰️", "openai": "🅾️", "xai": "𝕏", "cursor": "🖱️", "antigravity": "✨", "qoder": "🧩"}
_PROVIDER_LABEL = {"claude": "Claude", "anthropic": "Claude", "openai": "OpenAI", "xai": "Grok", "cursor": "Cursor", "antigravity": "Antigravity", "workbuddy": "WorkBuddy", "zhipu": "智谱 / Z.ai", "qoder": "Qoder"}


def _provider_key(provider: str | None) -> str:
    p = str(provider or "").strip().lower()
    return "claude" if p == "anthropic" else p


def provider_btn_emoji(provider: str | None) -> str:
    """Plain-text/provider button emoji for notifications that cannot use rich entities."""
    p = _provider_key(provider)
    return str(_PROVIDER_BTN_EMOJI.get(p) or "✉")


def provider_custom_emoji_html(provider: str | None) -> str:
    """HTML custom emoji for notification/message body provider badges."""
    raw = str(provider or "").strip().lower()
    p = _provider_key(raw)
    # Rich custom emoji belonged to the removed chat transport.
    return escape_html(provider_btn_emoji(p))


def provider_label(provider: str | None) -> str:
    p = _provider_key(provider)
    return _PROVIDER_LABEL.get(p, p or "OAuth")


def provider_tag(provider: str | None, *, rich: bool = True) -> str:
    p = _provider_key(provider)
    icon = provider_custom_emoji_html(provider) if rich else provider_btn_emoji(p)
    label = provider_label(p)
    return f"{icon} {escape_html(label) if rich else label}" if label else icon


def _worker_loop() -> None:
    while True:
        try:
            item = _queue.get()
        except Exception:
            continue
        if isinstance(item, dict) and "notification_delivery" in item:
            try:
                from .notifications.delivery import deliver
                deliver(item["notification_delivery"])
            except Exception as exc:
                print(f"[notification] delivery interrupted error={type(exc).__name__}")
                try:
                    from .notifications.delivery import interrupted
                    interrupted(item["notification_delivery"])
                except Exception:
                    # Durable storage may still be unavailable. Reconcile this
                    # known queue orphan after the transient outage, not by send.
                    def reconcile(key=item["notification_delivery"]):
                        try:
                            interrupted(key)
                        except Exception:
                            # No transport retry here: only reconcile the already
                            # consumed item once durable writes become available.
                            timer = threading.Timer(5, reconcile)
                            timer.daemon = True
                            timer.start()
                    timer = threading.Timer(5, reconcile)
                    timer.daemon = True
                    timer.start()
            finally:
                _queue.task_done()
            continue
        # 兼容字符串或带附加参数的旧入队格式。
        text = None
        auto_delete = None
        reply_markup = None
        meta = None
        if isinstance(item, tuple):
            if len(item) >= 4:
                text, auto_delete, reply_markup, meta = item[0], item[1], item[2], item[3]
            elif len(item) == 3:
                text, auto_delete, reply_markup = item
            else:
                text, auto_delete = item
        else:
            text = item
        try:
            print(f"[notify] {text}")
        finally:
            _queue.task_done()


def _ensure_worker() -> None:
    global _worker_thread, _worker_started
    if _worker_started:
        return
    with _lock:
        if _worker_started:
            return
        _worker_thread = threading.Thread(
            target=_worker_loop, daemon=True, name="notifier-worker",
        )
        _worker_thread.start()
        _worker_started = True


def enqueue_delivery(delivery_id: str) -> bool:
    """Queue a durable structured notification delivery reference."""
    _ensure_worker()
    try:
        _queue.put_nowait({"notification_delivery": delivery_id})
        return True
    except queue.Full:
        return False


def notify(text: str, auto_delete_seconds: Optional[int] = None,
           reply_markup: Optional[dict] = None, meta: Optional[dict] = None) -> bool:
    """发送一条通知消息。**不阻塞**：把 text 推入队列，由 worker 线程异步发出。

    附加参数仅为兼容旧调用方，不参与本地通知处理。
    返回是否成功入队。
    """
    _ensure_worker()
    try:
        _queue.put_nowait((text, auto_delete_seconds, reply_markup, meta))
        return True
    except queue.Full:
        print(f"[notify] queue full, dropping message: {text[:80]}")
        return False


def notify_event(event_key: str, text: str,
                 auto_delete_seconds: Optional[int] = None,
                 reply_markup: Optional[dict] = None,
                 meta: Optional[dict] = None) -> bool:
    """事件级通知：受 config.notifications.enabled 总开关 + events[event_key] 单独开关控制。

    任一关闭则跳过（仍打印到 stdout，便于排查）。配置不存在时按"开"处理（向前兼容）。
    """
    try:
        from . import config
        cfg = config.get()
        notif = cfg.get("notifications") or {}
        if not notif.get("enabled", True):
            print(f"[notify:{event_key}:disabled] {text}")
            return False
        events = notif.get("events") or {}
        if event_key in events and not events[event_key]:
            print(f"[notify:{event_key}:off] {text}")
            return False
    except Exception as exc:
        print(f"[notify_event] config check failed ({exc}), sending anyway")
    from .notifications import inbox
    inbox.remember(event_key, text)
    return notify(text, auto_delete_seconds=auto_delete_seconds,
                  reply_markup=reply_markup, meta=meta)


# ─── 异步节流通知（同 event_key N 秒内仅触发一次） ─────────────────
#
# 用于像 "no_channels:<model>" 这种"频繁重复但不需要每次都通知"的场景。
# 先检查剩余窗口，notify_event 通过开关且成功入队后才占用新窗口。

import asyncio as _asyncio
import time as _t

# 节流桶由 sync 与 async 两个入口共享，用普通 threading.Lock 保证两边安全。
_throttle_last_sent: dict[str, float] = {}
_throttle_lock_sync = threading.Lock()
_throttle_lock = _asyncio.Lock()   # 兼容旧调用（async）
_THROTTLE_DEFAULT_SEC = 300


async def throttled_notify_event(event_key: str, alert_key: str, text: str,
                                 *, cooldown_seconds: int = _THROTTLE_DEFAULT_SEC,
                                 reply_markup: Optional[dict] = None) -> None:
    """节流版事件通知（async 版本）。

    `event_key` 决定 notify_event 的开关；`alert_key` 决定节流桶
    （同 alert_key 在 cooldown_seconds 内只发一次，哪怕 text 不同）。
    """
    throttled_notify_event_sync(
        event_key, alert_key, text,
        cooldown_seconds=cooldown_seconds, reply_markup=reply_markup,
    )


def throttled_notify_event_sync(event_key: str, alert_key: str, text: str,
                                *, cooldown_seconds: int = _THROTTLE_DEFAULT_SEC,
                                reply_markup: Optional[dict] = None) -> bool:
    """同 throttled_notify_event，但可从同步上下文调用。

    用在那些没法 await 的场景（如 sync 翻译器收尾、sync 的 Store save 回调）。
    返回是否实际进入发送队列，供同步调用方避免重复日志。
    """
    # Keep the check/enqueue/commit atomic across synchronous and asynchronous
    # callers. notify_event only checks configuration and enqueues.
    with _throttle_lock_sync:
        now = _t.time()
        last = _throttle_last_sent.get(alert_key)
        if last is not None and now - last < cooldown_seconds:
            return False
        if not notify_event(event_key, text, reply_markup=reply_markup):
            return False
        _throttle_last_sent[alert_key] = _t.time()
        return True


def wait_drain(timeout: float = 5.0) -> bool:
    """等待 queue 中所有消息被 worker 处理完毕。仅供测试 / 关停场景使用。

    返回 True = 全部处理完；False = 超时。
    """
    import time as _t
    deadline = _t.time() + timeout
    while _t.time() < deadline:
        if _queue.unfinished_tasks == 0:
            return True
        _t.sleep(0.02)
    return False
