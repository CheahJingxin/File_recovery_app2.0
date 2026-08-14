"""Applies a FilterState to a list of RecoverableItem."""
from __future__ import annotations

import time
from typing import List

from ..engine.base import RecoverableItem
from ..models.filters import DateRange, FilterState, SizeBucket, SortOrder

_DATE_RANGE_SECONDS = {
    DateRange.LAST_24H: 86400,
    DateRange.LAST_7_DAYS: 7 * 86400,
    DateRange.LAST_30_DAYS: 30 * 86400,
    DateRange.LAST_YEAR: 365 * 86400,
}


def _in_size_bucket(size_bytes: int, bucket: SizeBucket) -> bool:
    mb = size_bytes / (1024 * 1024)
    if bucket == SizeBucket.ANY:
        return True
    if bucket == SizeBucket.UNDER_1MB:
        return mb < 1
    if bucket == SizeBucket.MB_1_10:
        return 1 <= mb < 10
    if bucket == SizeBucket.MB_10_100:
        return 10 <= mb < 100
    if bucket == SizeBucket.OVER_100MB:
        return mb >= 100
    return True


def apply_filters(items: List[RecoverableItem], state: FilterState) -> List[RecoverableItem]:
    now = time.time()
    result = []

    for item in items:
        if state.search_text and state.search_text.lower() not in item.name.lower():
            continue

        if state.type_filter and not state.type_filter.startswith("All"):
            if item.extension.upper() != state.type_filter.upper():
                continue

        if state.date_range != DateRange.ALL_TIME and item.deleted_at_epoch:
            window = _DATE_RANGE_SECONDS.get(state.date_range)
            if window and (now - item.deleted_at_epoch) > window:
                continue

        if not _in_size_bucket(item.size_bytes, state.size_bucket):
            continue

        if state.confidence is not None and item.confidence != state.confidence:
            continue

        result.append(item)

    return sort_items(result, state.sort_order)


def sort_items(items: List[RecoverableItem], order: SortOrder) -> List[RecoverableItem]:
    if order == SortOrder.LATEST_FIRST:
        return sorted(items, key=lambda i: i.deleted_at_epoch, reverse=True)
    if order == SortOrder.OLDEST_FIRST:
        return sorted(items, key=lambda i: i.deleted_at_epoch)
    if order == SortOrder.NAME:
        return sorted(items, key=lambda i: i.name.lower())
    if order == SortOrder.SIZE:
        return sorted(items, key=lambda i: i.size_bytes, reverse=True)
    if order == SortOrder.FILE_TYPE:
        return sorted(items, key=lambda i: i.extension.lower())
    return items
