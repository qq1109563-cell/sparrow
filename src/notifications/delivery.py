"""Per-recipient notification receipts. Enqueue != delivery != read."""
import threading
import time
from . import store
from .catalog import CATALOG

_transport = None
_lock = threading.RLock()


def install(transport, *, recover=True):
    global _transport
    _transport = transport
    if recover:
        from .. import notifier
        for key in store.recover_queue():
            if not notifier.enqueue_delivery(key):
                row = store.get("deliveries", key) or {}
                if row.get("state") == "retry_wait":
                    _schedule_retry(key, max(time.time() + 5, row.get("retry_at", 0)))
                else:
                    store.not_submitted(key)


def transport():
    if _transport is None:
        raise RuntimeError("notification transport unavailable")
    return _transport


def request(method, payload):
    try:
        result = transport()(method, payload)
        return result if isinstance(result, dict) else None
    except Exception:
        # Exception messages can contain bot credentials; retain no raw exception.
        return None


def deliver(delivery_id):
    # Worker is serial; lock also protects explicit diagnostic/manual retries.
    with _lock:
        row = store.get("deliveries", delivery_id)
        if not row or row["state"] not in {"queued", "retry_wait"}:
            return
        if row["state"] == "retry_wait":
            if row.get("retry_at", 0) > time.time():
                _schedule_retry(delivery_id, row["retry_at"])
                return
            row = store.update_delivery(delivery_id, state="queued")
        event = store.get("events", row["event_id"])
        incident = store.get("incidents", row["incident_id"])
        if not event:
            store.update_delivery(delivery_id, state="failed", reason="event_expired")
            return
        from .. import config
        from .catalog import enabled
        if row.get("transactional") is not True and not enabled(event["event_type"], config.get().get("notifications") or {}):
            store.update_delivery(delivery_id, state="suppressed", reason="policy_changed")
            return
        policy = store.get("policy", f"recipient:{row['recipient']}:{event['subject']['generation']}:{CATALOG[event['event_type']].family}") or {}
        mute = store.get("policy", f"mute:{row['recipient']}:{row['incident_id']}") or {}
        if not row.get("transactional") and (policy.get("disabled") or (mute.get("until", 0) > time.time() and not row.get("bypass_repeat_mute"))):
            store.update_delivery(delivery_id, state="suppressed", reason="recipient_policy_changed")
            return
        # Superseded failure never sends as if still current. The recovery queued
        # behind it carries both history reference and the actual current effect.
        if incident and not incident.get("active") and event["phase"] != "recovered" and not CATALOG[event["event_type"]].episodic:
            store.update_delivery(delivery_id, state="suppressed", reason="recovered_before_send")
            return
        if incident and not CATALOG[event["event_type"]].episodic and (
                (event["phase"] == "recovered" and incident.get("active")) or
                row.get("episode", 0) < incident.get("episode", 0)):
            store.update_delivery(delivery_id, state="suppressed", reason="superseded_before_send")
            return
        store.update_delivery(delivery_id, state="failed", reason="channel_removed")


def _schedule_retry(delivery_id, retry_at):
    def retry():
        from .. import notifier
        try:
            row = store.get("deliveries", delivery_id)
            if row and row["state"] == "retry_wait":
                if not notifier.enqueue_delivery(delivery_id):
                    _schedule_retry(delivery_id, time.time() + 5)
        except Exception:
            # Retain the already persisted retry across temporary local failures.
            _schedule_retry(delivery_id, time.time() + 5)
    timer = threading.Timer(max(0.01, retry_at - time.time()), retry)
    timer.daemon = True
    timer.start()


def interrupted(delivery_id):
    """Worker consumed the queue item: never leave a false queued claim."""
    row = store.get("deliveries", delivery_id)
    if not row:
        return
    if row["state"] == "queued":
        store.not_submitted(delivery_id, "pretransport_failed")
    elif row["state"] == "sending":
        store.update_delivery(delivery_id, state="unknown", reason="receipt_persistence_failed")


