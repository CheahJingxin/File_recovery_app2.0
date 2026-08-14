"""Thin wrapper around ScanWorker creation, kept for structural parity."""
from __future__ import annotations

from ..engine.base import EngineBase, ScanMode
from ..workers.background_workers import ScanWorker


class ScanController:
    def __init__(self, engine: EngineBase):
        self.engine = engine
        self.active_worker: ScanWorker | None = None

    def start(self, device_id: str, mode: ScanMode) -> ScanWorker:
        self.active_worker = ScanWorker(self.engine, device_id, mode)
        return self.active_worker

    def pause(self) -> None:
        if self.active_worker:
            self.active_worker.pause()

    def resume(self) -> None:
        if self.active_worker:
            self.active_worker.resume()

    def cancel(self) -> None:
        if self.active_worker:
            self.active_worker.cancel()
