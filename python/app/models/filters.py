"""Filter/sort state for the Photos and Files result tabs."""
from __future__ import annotations

from dataclasses import dataclass, field
from enum import Enum
from typing import Optional

from ..engine.base import ConfidenceLevel


class SortOrder(Enum):
    LATEST_FIRST = "Latest → Oldest"
    OLDEST_FIRST = "Oldest → Latest"
    NAME = "Name"
    SIZE = "Size"
    FILE_TYPE = "File Type"


class DateRange(Enum):
    ALL_TIME = "All time"
    LAST_24H = "Last 24 hours"
    LAST_7_DAYS = "Last 7 days"
    LAST_30_DAYS = "Last 30 days"
    LAST_YEAR = "Last year"


class SizeBucket(Enum):
    ANY = "Any size"
    UNDER_1MB = "Under 1 MB"
    MB_1_10 = "1–10 MB"
    MB_10_100 = "10–100 MB"
    OVER_100MB = "Over 100 MB"


PHOTO_TYPE_OPTIONS = ["All Photos", "JPG", "PNG", "GIF", "BMP", "TIFF", "HEIC", "RAW"]
FILE_TYPE_OPTIONS = ["All Files", "PDF", "DOC", "ZIP", "MP3", "DB", "PST", "EML"]


@dataclass
class FilterState:
    search_text: str = ""
    type_filter: str = "All Photos"
    date_range: DateRange = DateRange.ALL_TIME
    size_bucket: SizeBucket = SizeBucket.ANY
    confidence: Optional[ConfidenceLevel] = None
    sort_order: SortOrder = SortOrder.LATEST_FIRST

    def reset(self) -> "FilterState":
        return FilterState()
