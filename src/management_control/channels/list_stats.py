"""Month statistics for the channel list.

Uses the shared month snapshot (``by_channel``, same buckets as
``tokens_for_channel``) through the non-blocking statistics cache. While the
first computation runs, the list reports ``monthStatsLoading``.
"""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any

from src import log_db


def month_start() -> float:
    now = datetime.now(timezone(timedelta(hours=8)))
    return datetime(now.year, now.month, 1, tzinfo=now.tzinfo).timestamp()


def month_stats_by_channel(context) -> tuple[dict[str, dict[str, Any]], bool]:
    from src.management_control.stats_cache import STATS_CACHE, snapshot_key

    since = month_start()
    value, loading = STATS_CACHE.peek_or_refresh(
        snapshot_key("month", since), lambda: log_db.stats_period_snapshot(since),
    )
    return dict((value or {}).get("by_channel") or {}), loading
