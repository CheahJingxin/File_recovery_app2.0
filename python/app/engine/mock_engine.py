"""
MockRecoveryEngine — works with no phone and no native build. Used whenever
FILE_RECOVERY_MOCK=1, demo_mode is set in settings.json, or the native
`recovery_engine` module fails to import.
"""
from __future__ import annotations

import io
import os
import random
import threading
import time
import uuid
from typing import Dict, List, Optional

from .base import (
    ConfidenceLevel,
    ConnectionStatus,
    DeviceInfo,
    EngineBase,
    ErrorCode,
    ItemCallback,
    ItemCategory,
    ProgressCallback,
    RecoverableItem,
    RecoveryProgress,
    RecoveryProgressCallback,
    RecoveryReport,
    ScanHandle,
    ScanMode,
    ScanProgress,
)

MOCK_DEVICE_ID = "MOCK-DEVICE-0001"

_SAMPLE_PHOTO_NAMES = [
    "IMG_{:04d}.jpg", "PXL_{:04d}.jpg", "Screenshot_{:04d}.png",
    "VID_{:04d}.mp4", "IMG_{:04d}.heic", "Photo_{:04d}.png",
]
_SAMPLE_FILE_NAMES = [
    "Document_{:04d}.pdf", "Report_{:04d}.docx", "Backup_{:04d}.zip",
    "Notes_{:04d}.txt", "Voicemail_{:04d}.mp3", "Contacts_{:04d}.vcf",
]
_TRASH_PATHS = [
    "/sdcard/DCIM/.trashed",
    "/sdcard/Android/media/com.google.android.apps.photos/files/trash",
    "/sdcard/.Trash",
    "/sdcard/Download",
]
_CARVED_EXTS = [
    ("jpg", "JPEG"), ("png", "PNG"), ("mp4", "MP4/MOV"), ("pdf", "PDF"),
    ("zip", "ZIP/OOXML"), ("db", "SQLite"), ("gif", "GIF"), ("doc", "OLE Document"),
]


class _ScanState:
    def __init__(self):
        self.items: List[RecoverableItem] = []
        self.progress = ScanProgress()
        self.paused = False
        self.cancelled = False
        self.lock = threading.Lock()


class MockRecoveryEngine(EngineBase):
    def __init__(self):
        self._scans: Dict[str, _ScanState] = {}
        self._logs: List[str] = []
        self._log("MockRecoveryEngine initialized (demo mode)")

    # ----------------------------------------------------------------- logging
    def _log(self, line: str) -> None:
        stamped = f"{time.strftime('%H:%M:%S')}  {line}"
        self._logs.append(stamped)
        if len(self._logs) > 500:
            self._logs.pop(0)

    # --------------------------------------------------------------- devices
    def list_devices(self) -> List[DeviceInfo]:
        return [
            DeviceInfo(
                id=MOCK_DEVICE_ID,
                name="Demo Pixel 8 (Mock)",
                manufacturer="Google",
                model="Pixel 8",
                android_version="14",
                storage_total_bytes=128 * 1024 ** 3,
                storage_free_bytes=41 * 1024 ** 3,
                status=ConnectionStatus.CONNECTED,
                is_rooted=False,
                is_mock=True,
            )
        ]

    # ------------------------------------------------------------------ scan
    def _make_sample_item(self, index: int, category: ItemCategory, is_carved: bool = False) -> RecoverableItem:
        if is_carved:
            ext, ftype = random.choice(_CARVED_EXTS)
            name = f"carved_{index * 4096}.{ext}"
            return RecoverableItem(
                id=str(uuid.uuid4()),
                name=name,
                extension=ext,
                original_path="(carved from raw storage block)",
                file_type=ftype,
                size_bytes=random.randint(20_000, 4_000_000),
                deleted_at_epoch=int(time.time()) - random.randint(3600, 60 * 86400),
                category=ItemCategory.PHOTO if ext in ("jpg", "png", "gif") else ItemCategory.FILE,
                confidence=ConfidenceLevel.PARTIAL,
                is_carved=True,
            )

        if category == ItemCategory.PHOTO:
            template = random.choice(_SAMPLE_PHOTO_NAMES)
            ext = template.split(".")[-1]
        else:
            template = random.choice(_SAMPLE_FILE_NAMES)
            ext = template.split(".")[-1]

        name = template.format(index)
        path = f"{random.choice(_TRASH_PATHS)}/{name}"

        return RecoverableItem(
            id=str(uuid.uuid4()),
            name=name,
            extension=ext,
            original_path=path,
            file_type=ext.upper(),
            size_bytes=random.randint(50_000, 12_000_000),
            deleted_at_epoch=int(time.time()) - random.randint(600, 30 * 86400),
            width=random.choice([1080, 3024, 4032]) if category == ItemCategory.PHOTO else 0,
            height=random.choice([1920, 4032, 3024]) if category == ItemCategory.PHOTO else 0,
            category=category,
            confidence=random.choice([ConfidenceLevel.EXCELLENT, ConfidenceLevel.GOOD]),
            is_carved=False,
        )

    def start_scan(
        self,
        device_id: str,
        mode: ScanMode,
        progress_cb: Optional[ProgressCallback] = None,
        item_cb: Optional[ItemCallback] = None,
    ) -> ScanHandle:
        scan_id = str(uuid.uuid4())
        state = _ScanState()
        self._scans[scan_id] = state
        self._log(f"Starting {mode.value} scan {scan_id} on {device_id}")

        if mode == ScanMode.QUICK:
            total_items = random.randint(8, 18)
        elif mode == ScanMode.DEEP:
            total_items = random.randint(20, 45)
        else:  # RAW
            total_items = random.randint(30, 70)

        def worker():
            start = time.time()
            for i in range(total_items):
                with state.lock:
                    if state.cancelled:
                        break
                while state.paused and not state.cancelled:
                    time.sleep(0.15)
                if state.cancelled:
                    break

                category = ItemCategory.PHOTO if i % 3 != 0 else ItemCategory.FILE
                item = self._make_sample_item(i, category, is_carved=(mode == ScanMode.RAW))

                with state.lock:
                    state.items.append(item)

                if item_cb:
                    item_cb(item)

                elapsed = time.time() - start
                progress = ScanProgress(
                    percent=round(100.0 * (i + 1) / total_items, 1),
                    current_operation=f"Scanning {item.original_path or 'raw storage'}",
                    items_found=len(state.items),
                    speed_items_per_sec=round((i + 1) / elapsed, 2) if elapsed > 0 else 0.0,
                    elapsed_seconds=round(elapsed, 1),
                    eta_seconds=round((total_items - i - 1) * 0.12, 1),
                )
                with state.lock:
                    state.progress = progress
                if progress_cb:
                    progress_cb(progress)

                time.sleep(0.08)  # simulate scan work

            with state.lock:
                state.progress.percent = 100.0
                state.progress.completed = not state.cancelled
                state.progress.cancelled = state.cancelled
                final_progress = state.progress
            if progress_cb:
                progress_cb(final_progress)
            self._log(f"Scan {scan_id} finished: {len(state.items)} items found")

        threading.Thread(target=worker, daemon=True).start()
        return ScanHandle(id=scan_id)

    def pause_scan(self, scan_id: str) -> None:
        if scan_id in self._scans:
            self._scans[scan_id].paused = True

    def resume_scan(self, scan_id: str) -> None:
        if scan_id in self._scans:
            self._scans[scan_id].paused = False

    def cancel_scan(self, scan_id: str) -> None:
        if scan_id in self._scans:
            self._scans[scan_id].cancelled = True

    def get_scan_items(self, scan_id: str) -> List[RecoverableItem]:
        state = self._scans.get(scan_id)
        if not state:
            return []
        with state.lock:
            return list(state.items)

    # -------------------------------------------------------------- recover
    def recover_items(
        self,
        device_id: str,
        items: List[RecoverableItem],
        destination: str,
        progress_cb: Optional[RecoveryProgressCallback] = None,
    ) -> RecoveryReport:
        os.makedirs(destination, exist_ok=True)
        report = RecoveryReport()

        for i, item in enumerate(items):
            dest_path = os.path.join(destination, item.name)
            try:
                # Demo mode has no real file to pull — write a small
                # placeholder so the recovery flow is fully exercisable.
                with open(dest_path, "wb") as f:
                    f.write(f"[MOCK RECOVERED FILE]\nOriginal path: {item.original_path}\n".encode())
                report.success_count += 1
                report.recovered_paths.append(dest_path)
            except OSError:
                report.failed_count += 1
                report.failed_items.append(item.name)

            if progress_cb:
                progress_cb(
                    RecoveryProgress(
                        percent=round(100.0 * (i + 1) / max(1, len(items)), 1),
                        current_file=item.name,
                        success_count=report.success_count,
                        failed_count=report.failed_count,
                        completed=(i == len(items) - 1),
                    )
                )
            time.sleep(0.03)

        report_path = os.path.join(destination, "recovery_report.txt")
        with open(report_path, "w", encoding="utf-8") as f:
            f.write("Phone File Recovery - Recovery Report (DEMO MODE)\n")
            f.write(f"Recovered: {report.success_count}\nFailed: {report.failed_count}\n\n")
            for p in report.recovered_paths:
                f.write(f"OK    {p}\n")
            for name in report.failed_items:
                f.write(f"FAIL  {name}\n")
        report.report_path = report_path

        self._log(f"Recovery complete: {report.success_count} ok, {report.failed_count} failed")
        return report

    # --------------------------------------------------------------- preview
    def get_preview_bytes(self, device_id: str, item: RecoverableItem, temp_dir: str) -> bytes:
        """Generates a placeholder image via Pillow labeled with the item's
        name, so the preview pane always has something to show in demo mode."""
        try:
            from PIL import Image, ImageDraw
        except ImportError:
            return b""

        width, height = 640, 480
        img = Image.new("RGB", (width, height), color=(21, 34, 56))
        draw = ImageDraw.Draw(img)
        draw.rectangle([20, 20, width - 20, height - 20], outline=(121, 192, 255), width=3)
        draw.text((40, height // 2 - 20), f"[DEMO PREVIEW]\n{item.name}", fill=(255, 255, 255))

        buf = io.BytesIO()
        img.save(buf, format="PNG")
        return buf.getvalue()

    # ------------------------------------------------------------------ logs
    def recent_logs(self) -> List[str]:
        return list(self._logs[-500:])
