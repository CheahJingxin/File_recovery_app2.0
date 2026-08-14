"""
Minimum parity tests for MockRecoveryEngine (spec section 13).

Run from python/ with the venv active:
    pytest tests/test_mock_engine.py -v
or plain unittest:
    python -m unittest tests.test_mock_engine -v
"""
import os
import sys
import time
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.engine.mock_engine import MockRecoveryEngine
from app.engine.base import ScanMode


class TestMockRecoveryEngine(unittest.TestCase):
    def setUp(self):
        self.engine = MockRecoveryEngine()

    def test_list_devices_returns_at_least_one(self):
        devices = self.engine.list_devices()
        self.assertGreaterEqual(len(devices), 1)
        self.assertTrue(devices[0].is_mock)

    def test_quick_scan_completes(self):
        device = self.engine.list_devices()[0]
        progresses = []
        handle = self.engine.start_scan(
            device.id, ScanMode.QUICK, progress_cb=progresses.append
        )

        deadline = time.time() + 10
        while time.time() < deadline:
            if progresses and progresses[-1].completed:
                break
            time.sleep(0.05)

        self.assertTrue(progresses, "Expected at least one progress update")
        self.assertTrue(progresses[-1].completed, "Scan did not report completion in time")

    def test_scan_items_available_after_scan(self):
        device = self.engine.list_devices()[0]
        done = {"completed": False}

        def on_progress(p):
            if p.completed:
                done["completed"] = True

        handle = self.engine.start_scan(device.id, ScanMode.QUICK, progress_cb=on_progress)

        deadline = time.time() + 10
        while time.time() < deadline and not done["completed"]:
            time.sleep(0.05)

        items = self.engine.get_scan_items(handle.id)
        self.assertGreaterEqual(len(items), 1)

    def test_raw_scan_returns_carved_items(self):
        device = self.engine.list_devices()[0]
        done = {"completed": False}
        handle = self.engine.start_scan(
            device.id, ScanMode.RAW, progress_cb=lambda p: done.update(completed=p.completed)
        )
        deadline = time.time() + 10
        while time.time() < deadline and not done["completed"]:
            time.sleep(0.05)

        items = self.engine.get_scan_items(handle.id)
        self.assertTrue(all(i.is_carved for i in items))

    def test_recover_items_writes_files(self):
        import tempfile
        device = self.engine.list_devices()[0]
        done = {"completed": False}
        handle = self.engine.start_scan(
            device.id, ScanMode.QUICK, progress_cb=lambda p: done.update(completed=p.completed)
        )
        deadline = time.time() + 10
        while time.time() < deadline and not done["completed"]:
            time.sleep(0.05)

        items = self.engine.get_scan_items(handle.id)[:2]
        with tempfile.TemporaryDirectory() as tmp:
            report = self.engine.recover_items(device.id, items, tmp)
            self.assertEqual(report.success_count, len(items))
            self.assertTrue(os.path.exists(report.report_path))


if __name__ == "__main__":
    unittest.main()
