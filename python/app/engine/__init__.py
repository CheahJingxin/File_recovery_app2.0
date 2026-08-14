"""
Engine selection: create_engine() implements the fallback chain described
in the spec.

  1. force_mock=True or FILE_RECOVERY_MOCK=1  -> MockRecoveryEngine
  2. otherwise try NativeRecoveryEngine (import recovery_engine .pyd/.so)
  3. on ImportError                            -> MockRecoveryEngine
"""
from __future__ import annotations

import os

from .base import EngineBase
from .mock_engine import MockRecoveryEngine

__all__ = ["EngineBase", "MockRecoveryEngine", "create_engine"]


def create_engine(force_mock: bool = False) -> EngineBase:
    if force_mock or os.environ.get("FILE_RECOVERY_MOCK") == "1":
        return MockRecoveryEngine()

    try:
        from .native_engine import NativeRecoveryEngine
        return NativeRecoveryEngine()
    except ImportError:
        return MockRecoveryEngine()
