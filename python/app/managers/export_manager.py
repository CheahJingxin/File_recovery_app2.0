"""Exports a list of RecoverableItem to CSV or JSON."""
from __future__ import annotations

import csv
import json
from dataclasses import asdict
from typing import List

from ..engine.base import RecoverableItem


def export_csv(items: List[RecoverableItem], path: str) -> None:
    fieldnames = [
        "id", "name", "extension", "original_path", "file_type", "size_bytes",
        "deleted_at_epoch", "category", "confidence", "is_carved",
    ]
    with open(path, "w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in items:
            row = asdict(item)
            row["category"] = item.category.value
            row["confidence"] = item.confidence.value
            writer.writerow({k: row[k] for k in fieldnames})


def export_json(items: List[RecoverableItem], path: str) -> None:
    data = []
    for item in items:
        row = asdict(item)
        row["category"] = item.category.value
        row["confidence"] = item.confidence.value
        data.append(row)
    with open(path, "w", encoding="utf-8") as f:
        json.dump(data, f, indent=2)
