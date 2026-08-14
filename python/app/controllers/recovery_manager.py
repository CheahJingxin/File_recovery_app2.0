"""Thin wrapper around RecoveryWorker creation, kept for structural parity."""
from __future__ import annotations

from typing import List

from ..engine.base import EngineBase, RecoverableItem
from ..workers.background_workers import RecoveryWorker


class RecoveryManager:
    def __init__(self, engine: EngineBase):
        self.engine = engine

    def start(self, device_id: str, items: List[RecoverableItem], destination: str) -> RecoveryWorker:
        return RecoveryWorker(self.engine, device_id, items, destination)
