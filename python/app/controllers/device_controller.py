"""Thin wrapper kept for structural parity with the original app — spawns a
DeviceWorker on request. MainWindow owns the QThread lifecycle; this class
just centralizes "how do we ask for devices" in one place."""
from __future__ import annotations

from ..engine.base import EngineBase
from ..workers.background_workers import DeviceWorker


class DeviceController:
    def __init__(self, engine: EngineBase):
        self.engine = engine

    def create_worker(self) -> DeviceWorker:
        return DeviceWorker(self.engine)
