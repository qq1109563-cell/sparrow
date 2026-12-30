"""Transactional single-recipient operation results; operational mute never hides them."""
from . import subjects, store
from .events import NotificationEvent, Effect, COMPLETED_STAGES


def present(chat_id, message_id, subject, *, operation, stages, saved=True, error=None, result_text=None, continuation=None):
    import time
    from .. import config
    pending = not saved or any(stage["status"] not in COMPLETED_STAGES for stage in stages)
    facts = {"operation": operation, "result": result_text or ("部分完成或仍在处理中" if pending else "各阶段已完成"), "saved": bool(saved), "stages": stages}
    if error is not None:
        from .. import oauth_errors
        info = oauth_errors.describe_oauth_error(error, provider=subject.provider, operation="initialize")
        facts.update(error_code=info.code, error_title=info.title, error_reason=info.reason, advice=info.action)
        pending = True
    event = NotificationEvent("operation.attention" if pending else "operation.completed", subject,
        Effect("confirmed" if saved else "unknown", "saved" if saved else "not_saved"),
        facts,
        scope="operation", source="operation").record()
    try:
        recipients = [] if chat_id is None else [chat_id]
        store.record(event, config.get().get("notifications") or {}, recipients, transactional=True)
    except Exception:
        pass  # A completed business operation must never be retried for this.
    return event
