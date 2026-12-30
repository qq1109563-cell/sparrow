"""Business-trigger test adapters. Core delivery/lifecycle is tested without these spies."""
from src import config, notifications
from src.notifications import content
from src.notifications.catalog import enabled


def capture(monkeypatch, receive):
    """Capture the typed contract at the facade, not obsolete notifier HTML calls."""
    records = []
    def emit(event, **kwargs):
        record = event.record()  # unknown fields/types still fail the test
        records.append(record)
        if not kwargs.get("transactional") and not enabled(event.event_type, config.get().get("notifications") or {}):
            return False
        result = receive(event.event_type, content.render(record), record)
        return result is not False
    monkeypatch.setattr(notifications, "emit", emit)
    return records
