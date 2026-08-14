from __future__ import annotations

import datetime
import os
import time
from typing import List, Optional

from PySide6.QtCore import Qt, QTimer
from PySide6.QtWidgets import (
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QMainWindow,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QSplitter,
    QStatusBar,
    QTabWidget,
    QTextEdit,
    QToolBar,
    QVBoxLayout,
    QWidget,
)

from .engine import create_engine
from .engine.base import (
    ConnectionStatus,
    DeviceInfo,
    ErrorCode,
    RecoverableItem,
    ScanMode,
    ScanProgress,
)
from .managers.error_messages import message_for
from .managers.export_manager import export_csv, export_json
from .managers.history_manager import HistoryManager
from .managers.preview_manager import PreviewManager
from .managers.results_manager import ResultsManager
from .managers.settings_manager import SettingsManager
from .models.filters import PHOTO_TYPE_OPTIONS, FILE_TYPE_OPTIONS
from .utils import default_recovery_dir, format_bytes, format_epoch
from .widgets.results_tab import ResultsTab
from .workers.background_workers import DeviceWorker, RecoveryWorker, ScanWorker


# --------------------------------------------------------------------- Dialogs
class SettingsDialog(QDialog):
    def __init__(self, settings_manager: SettingsManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Settings")
        self.settings_manager = settings_manager

        layout = QVBoxLayout(self)

        self.demo_checkbox = QCheckBox("Demo mode (use the mock engine, no phone required)")
        self.demo_checkbox.setChecked(settings_manager.settings.demo_mode)
        layout.addWidget(self.demo_checkbox)

        dir_row = QHBoxLayout()
        dir_row.addWidget(QLabel("Default recovery folder:"))
        self.dir_input = QLineEdit(settings_manager.settings.default_recovery_dir or default_recovery_dir())
        dir_row.addWidget(self.dir_input)
        browse_btn = QPushButton("Browse…")
        browse_btn.clicked.connect(self._browse)
        dir_row.addWidget(browse_btn)
        layout.addLayout(dir_row)

        buttons = QDialogButtonBox(QDialogButtonBox.Save | QDialogButtonBox.Cancel)
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _browse(self) -> None:
        path = QFileDialog.getExistingDirectory(self, "Choose default recovery folder")
        if path:
            self.dir_input.setText(path)

    def _save(self) -> None:
        self.settings_manager.update(
            demo_mode=self.demo_checkbox.isChecked(),
            default_recovery_dir=self.dir_input.text(),
        )
        self.accept()


class HistoryDialog(QDialog):
    def __init__(self, history_manager: HistoryManager, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Recovery History")
        self.resize(560, 360)

        layout = QVBoxLayout(self)
        listw = QListWidget()
        for entry in history_manager.list_entries():
            listw.addItem(
                f"{entry.scan_date}  •  {entry.device_name}  •  "
                f"{entry.files_recovered} files  •  {entry.destination}  •  "
                f"{entry.duration_seconds:.1f}s"
            )
        if listw.count() == 0:
            listw.addItem("No recovery history yet.")
        layout.addWidget(listw)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self.accept)
        buttons.button(QDialogButtonBox.Close).clicked.connect(self.accept)
        layout.addWidget(buttons)


class SetupHelpDialog(QDialog):
    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("Setup Help")
        self.resize(480, 360)

        layout = QVBoxLayout(self)
        text = QTextEdit()
        text.setReadOnly(True)
        text.setPlainText(
            "How to connect your Android phone:\n\n"
            "1. On your phone, open Settings → About phone.\n"
            "2. Tap \"Build number\" seven times to unlock Developer Options.\n"
            "3. Go to Settings → System → Developer Options.\n"
            "4. Enable \"USB debugging\".\n"
            "5. Connect the phone to this PC with a USB cable.\n"
            "6. On the phone, tap \"Allow\" on the USB debugging authorization prompt.\n"
            "7. Click Refresh in this app — your device should appear in the list.\n\n"
            "Limitation: modern Android (10+) encrypts internal storage, so without root "
            "access, true deleted-block recovery isn't possible. This app can still find "
            "items in accessible trash/media locations (Quick/Deep scan), and can attempt "
            "raw block carving (RAW Recovery) if the device is rooted."
        )
        layout.addWidget(text)

        buttons = QDialogButtonBox(QDialogButtonBox.Close)
        buttons.rejected.connect(self.reject)
        buttons.button(QDialogButtonBox.Close).clicked.connect(self.accept)
        layout.addWidget(buttons)


# ------------------------------------------------------------------- MainWindow
class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Phone File Recovery")
        self.resize(1280, 820)

        self.settings_manager = SettingsManager()
        self.history_manager = HistoryManager()
        self.engine = create_engine(force_mock=self.settings_manager.settings.demo_mode)
        self.preview_manager = PreviewManager(self.engine)
        self.results_manager = ResultsManager()

        self.devices: List[DeviceInfo] = []
        self.selected_device: Optional[DeviceInfo] = None
        self.scan_worker: Optional[ScanWorker] = None
        self.recovery_worker: Optional[RecoveryWorker] = None
        self._scan_start_time: Optional[float] = None

        self._build_ui()
        self._wire_signals()

        self.device_refresh_timer = QTimer(self)
        self.device_refresh_timer.setInterval(5000)
        self.device_refresh_timer.timeout.connect(self.refresh_devices)
        self.device_refresh_timer.start()

        self.refresh_devices()

    # ------------------------------------------------------------------- UI
    def _build_ui(self) -> None:
        toolbar = QToolBar("Main")
        self.addToolBar(toolbar)

        self.cancel_scan_action = toolbar.addAction("Cancel Scan", self.cancel_scan)
        self.recover_action = toolbar.addAction("Recover", self.recover_selected)
        self.export_action = toolbar.addAction("Export", self.export_selected)
        toolbar.addAction("Settings", self.open_settings)
        toolbar.addAction("History", self.open_history)
        self.cancel_scan_action.setEnabled(False)

        splitter = QSplitter(Qt.Horizontal)
        splitter.addWidget(self._build_left_panel())
        splitter.addWidget(self._build_center_panel())
        splitter.addWidget(self._build_right_panel())
        splitter.setSizes(self.settings_manager.settings.splitter_sizes)
        self._splitter = splitter
        self.setCentralWidget(splitter)

        status_bar = QStatusBar()
        self.progress_bar = QProgressBar()
        self.progress_bar.setMaximumWidth(240)
        self.status_label = QLabel("Ready")
        status_bar.addPermanentWidget(self.status_label, stretch=1)
        status_bar.addPermanentWidget(self.progress_bar)
        self.setStatusBar(status_bar)

    def _build_left_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("leftPanel")
        layout = QVBoxLayout(panel)

        brand = QLabel("Phone File Recovery")
        brand.setObjectName("brandLabel")
        layout.addWidget(brand)

        top_row = QHBoxLayout()
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh_devices)
        top_row.addWidget(self.refresh_btn)
        self.status_chip = QLabel("Not connected")
        self.status_chip.setObjectName("statusChip")
        self.status_chip.setProperty("state", "disconnected")
        top_row.addWidget(self.status_chip)
        layout.addLayout(top_row)

        self.device_list = QListWidget()
        self.device_list.currentRowChanged.connect(self._on_device_row_changed)
        layout.addWidget(self.device_list)

        self.device_details = QLabel("No device selected.")
        self.device_details.setWordWrap(True)
        layout.addWidget(self.device_details)

        self.quick_scan_btn = QPushButton("Quick Scan")
        self.quick_scan_btn.setObjectName("primaryButton")
        self.quick_scan_btn.clicked.connect(lambda: self.start_scan(ScanMode.QUICK))
        layout.addWidget(self.quick_scan_btn)

        self.deep_scan_btn = QPushButton("Deep Scan")
        self.deep_scan_btn.clicked.connect(lambda: self.start_scan(ScanMode.DEEP))
        layout.addWidget(self.deep_scan_btn)

        self.raw_scan_btn = QPushButton("RAW Recovery")
        self.raw_scan_btn.clicked.connect(lambda: self.start_scan(ScanMode.RAW))
        layout.addWidget(self.raw_scan_btn)

        self.pause_btn = QPushButton("Pause")
        self.pause_btn.clicked.connect(self.toggle_pause_scan)
        self.pause_btn.setEnabled(False)
        layout.addWidget(self.pause_btn)

        self.cancel_btn = QPushButton("Cancel Scan")
        self.cancel_btn.clicked.connect(self.cancel_scan)
        self.cancel_btn.setEnabled(False)
        layout.addWidget(self.cancel_btn)

        setup_help_btn = QPushButton("Setup Help")
        setup_help_btn.clicked.connect(self.open_setup_help)
        layout.addWidget(setup_help_btn)

        layout.addStretch()
        return panel

    def _build_center_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("centerPanel")
        layout = QVBoxLayout(panel)

        self.scan_banner = QLabel("No scan running.")
        layout.addWidget(self.scan_banner)

        self.tabs = QTabWidget()

        self.photos_tab = ResultsTab(PHOTO_TYPE_OPTIONS, self.results_manager.photo_filters)
        self.files_tab = ResultsTab(FILE_TYPE_OPTIONS, self.results_manager.file_filters)
        self.tabs.addTab(self.photos_tab, "Photos (0)")
        self.tabs.addTab(self.files_tab, "Files (0)")
        layout.addWidget(self.tabs)

        return panel

    def _build_right_panel(self) -> QWidget:
        panel = QWidget()
        panel.setObjectName("rightPanel")
        layout = QVBoxLayout(panel)

        self.preview_label = QLabel("Select an item to preview.")
        self.preview_label.setAlignment(Qt.AlignCenter)
        self.preview_label.setMinimumHeight(280)
        layout.addWidget(self.preview_label)

        controls = QHBoxLayout()
        rotate_btn = QPushButton("Rotate")
        rotate_btn.clicked.connect(lambda: self._apply_rotate(90))
        zoom_in_btn = QPushButton("Zoom In")
        zoom_in_btn.clicked.connect(lambda: self._apply_zoom(0.25))
        zoom_out_btn = QPushButton("Zoom Out")
        zoom_out_btn.clicked.connect(lambda: self._apply_zoom(-0.25))
        controls.addWidget(rotate_btn)
        controls.addWidget(zoom_in_btn)
        controls.addWidget(zoom_out_btn)
        layout.addLayout(controls)

        self.metadata_label = QLabel("")
        self.metadata_label.setWordWrap(True)
        layout.addWidget(self.metadata_label)

        layout.addStretch()
        return panel

    def _wire_signals(self) -> None:
        self.photos_tab.filters_changed.connect(self._on_photo_filters_changed)
        self.photos_tab.reset_requested.connect(self._reset_photo_filters)
        self.photos_tab.item_activated.connect(self.preview_item)

        self.files_tab.filters_changed.connect(self._on_file_filters_changed)
        self.files_tab.reset_requested.connect(self._reset_file_filters)
        self.files_tab.item_activated.connect(self.preview_item)

    # --------------------------------------------------------------- devices
    def refresh_devices(self) -> None:
        worker = DeviceWorker(self.engine, self)
        worker.devices_ready.connect(self._on_devices_ready)
        worker.error.connect(lambda msg: self.status_label.setText(f"Device refresh error: {msg}"))
        worker.finished.connect(worker.deleteLater)
        worker.start()
        self._device_worker = worker  # keep a reference alive until it finishes

    def _on_devices_ready(self, devices: List[DeviceInfo]) -> None:
        self.devices = devices
        current_id = self.selected_device.id if self.selected_device else None

        self.device_list.clear()
        for d in devices:
            label = f"{d.name}" + ("  (Demo)" if d.is_mock else "")
            self.device_list.addItem(label)

        if devices:
            restore_row = next((i for i, d in enumerate(devices) if d.id == current_id), 0)
            self.device_list.setCurrentRow(restore_row)
            any_connected = any(d.status == ConnectionStatus.CONNECTED for d in devices)
            if devices[restore_row].is_mock:
                self._set_status_chip("Demo mode", "demo")
            elif any_connected:
                self._set_status_chip("Connected", "connected")
            else:
                self._set_status_chip("Not connected", "disconnected")
        else:
            self.device_details.setText("No device selected.")
            self._set_status_chip("Not connected", "disconnected")

    def _set_status_chip(self, text: str, state: str) -> None:
        self.status_chip.setText(text)
        self.status_chip.setProperty("state", state)
        self.status_chip.style().unpolish(self.status_chip)
        self.status_chip.style().polish(self.status_chip)

    def _on_device_row_changed(self, row: int) -> None:
        if row < 0 or row >= len(self.devices):
            self.selected_device = None
            return
        d = self.selected_device = self.devices[row]
        self.device_details.setText(
            f"<b>{d.name}</b><br>"
            f"Manufacturer: {d.manufacturer or '—'}<br>"
            f"Model: {d.model or '—'}<br>"
            f"Android: {d.android_version or '—'}<br>"
            f"Storage: {format_bytes(d.storage_free_bytes)} free of {format_bytes(d.storage_total_bytes)}<br>"
            f"Status: {d.status.value}<br>"
            f"Root: {'Yes' if d.is_rooted else 'No'}"
        )

    # ------------------------------------------------------------------ scan
    def start_scan(self, mode: ScanMode) -> None:
        if not self.selected_device:
            QMessageBox.warning(self, "No device", "Select a device first.")
            return
        if self.scan_worker and self.scan_worker.isRunning():
            QMessageBox.information(self, "Scan in progress", "A scan is already running.")
            return

        self.results_manager.reset()
        self._refresh_result_tabs()
        self._scan_start_time = time.time()

        self.scan_worker = ScanWorker(self.engine, self.selected_device.id, mode)
        self.scan_worker.progress_updated.connect(self._on_scan_progress)
        self.scan_worker.item_found.connect(self._on_scan_item)
        self.scan_worker.scan_finished.connect(self._on_scan_finished)
        self.scan_worker.error.connect(lambda msg: self.status_label.setText(f"Scan error: {msg}"))
        self.scan_worker.start()

        self.cancel_scan_action.setEnabled(True)
        self.cancel_btn.setEnabled(True)
        self.pause_btn.setEnabled(True)
        self.pause_btn.setText("Pause")
        self.scan_banner.setText(f"{mode.value} scan starting…")

    def _on_scan_progress(self, progress: ScanProgress) -> None:
        self.progress_bar.setValue(int(progress.percent))
        self.status_label.setText(progress.current_operation or progress.message or "Scanning…")
        eta = f", ETA {progress.eta_seconds:.0f}s" if progress.eta_seconds else ""
        self.scan_banner.setText(
            f"{progress.percent:.0f}% • {progress.items_found} items found{eta}"
        )
        if progress.error != ErrorCode.NONE:
            self.scan_banner.setText(message_for(progress.error))

    def _on_scan_item(self, item: RecoverableItem) -> None:
        self.results_manager.add_item(item)
        self._refresh_result_tabs()

    def _on_scan_finished(self, scan_id: str) -> None:
        self.cancel_scan_action.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)
        self.status_label.setText("Scan complete")
        self.scan_banner.setText(f"Scan complete — {len(self.results_manager.photos.all_items) + len(self.results_manager.files.all_items)} items found.")
        self._refresh_result_tabs()

    def toggle_pause_scan(self) -> None:
        if not self.scan_worker:
            return
        if self.pause_btn.text() == "Pause":
            self.scan_worker.pause()
            self.pause_btn.setText("Resume")
        else:
            self.scan_worker.resume()
            self.pause_btn.setText("Pause")

    def cancel_scan(self) -> None:
        if self.scan_worker:
            self.scan_worker.cancel()
        self.cancel_scan_action.setEnabled(False)
        self.cancel_btn.setEnabled(False)
        self.pause_btn.setEnabled(False)

    # ---------------------------------------------------------------- filters
    def _on_photo_filters_changed(self, state) -> None:
        self.results_manager.photo_filters = state
        self._refresh_result_tabs()

    def _on_file_filters_changed(self, state) -> None:
        self.results_manager.file_filters = state
        self._refresh_result_tabs()

    def _reset_photo_filters(self) -> None:
        from .models.filters import FilterState
        self.results_manager.photo_filters = FilterState(type_filter="All Photos")
        self.photos_tab.reset_ui()
        self._refresh_result_tabs()

    def _reset_file_filters(self) -> None:
        from .models.filters import FilterState
        self.results_manager.file_filters = FilterState(type_filter="All Files")
        self.files_tab.reset_ui()
        self._refresh_result_tabs()

    def _refresh_result_tabs(self) -> None:
        self.results_manager.refresh_visible()
        self.photos_tab.set_visible_items(self.results_manager.photos.visible_items)
        self.files_tab.set_visible_items(self.results_manager.files.visible_items)
        self.tabs.setTabText(0, f"Photos ({len(self.results_manager.photos.all_items)})")
        self.tabs.setTabText(1, f"Files ({len(self.results_manager.files.all_items)})")

    # ---------------------------------------------------------------- preview
    def preview_item(self, item: RecoverableItem) -> None:
        if not self.selected_device:
            return
        pixmap = self.preview_manager.load(self.selected_device.id, item)
        self._render_preview(pixmap)
        self.metadata_label.setText(
            f"<b>Name:</b> {item.name}<br>"
            f"<b>Path:</b> {item.original_path}<br>"
            f"<b>Size:</b> {format_bytes(item.size_bytes)}<br>"
            f"<b>Deleted:</b> {format_epoch(item.deleted_at_epoch)}<br>"
            f"<b>Type:</b> {item.file_type}<br>"
            f"<b>Confidence:</b> {item.confidence.value}<br>"
            f"<b>Resolution:</b> {item.width}x{item.height}" if item.width else
            f"<b>Name:</b> {item.name}<br><b>Path:</b> {item.original_path}<br>"
            f"<b>Size:</b> {format_bytes(item.size_bytes)}<br>"
            f"<b>Deleted:</b> {format_epoch(item.deleted_at_epoch)}<br>"
            f"<b>Type:</b> {item.file_type}<br><b>Confidence:</b> {item.confidence.value}"
        )

    def _render_preview(self, pixmap) -> None:
        if pixmap.isNull():
            self.preview_label.setText("No preview available.")
            return
        scaled = pixmap.scaled(
            self.preview_label.width() or 400, self.preview_label.height() or 300,
            Qt.KeepAspectRatio, Qt.SmoothTransformation,
        )
        self.preview_label.setPixmap(scaled)

    def _apply_rotate(self, degrees: int) -> None:
        if not self.preview_manager.current_item:
            return
        self._render_preview(self.preview_manager.rotate(degrees))

    def _apply_zoom(self, delta: float) -> None:
        if not self.preview_manager.current_item:
            return
        self._render_preview(self.preview_manager.zoom(delta, self.preview_label.size()))

    # -------------------------------------------------------------- recovery
    def _current_tab_selection(self) -> List[RecoverableItem]:
        current = self.tabs.currentWidget()
        if isinstance(current, ResultsTab):
            return current.selected_items()
        return []

    def recover_selected(self) -> None:
        items = self._current_tab_selection()
        if not items:
            QMessageBox.information(self, "Nothing selected", "Select one or more items to recover.")
            return
        if not self.selected_device:
            return

        default_dir = self.settings_manager.settings.default_recovery_dir or default_recovery_dir()
        destination = QFileDialog.getExistingDirectory(self, "Choose recovery destination", default_dir)
        if not destination:
            return

        self.recovery_worker = RecoveryWorker(self.engine, self.selected_device.id, items, destination)
        self.recovery_worker.progress_updated.connect(self._on_recovery_progress)
        self.recovery_worker.finished_report.connect(
            lambda report: self._on_recovery_finished(report, destination)
        )
        self.recovery_worker.error.connect(lambda msg: self.status_label.setText(f"Recovery error: {msg}"))
        self.recovery_worker.start()
        self.status_label.setText("Recovering…")

    def _on_recovery_progress(self, progress) -> None:
        self.progress_bar.setValue(int(progress.percent))
        self.status_label.setText(f"Recovering {progress.current_file}…")

    def _on_recovery_finished(self, report, destination: str) -> None:
        self.status_label.setText(
            f"Recovery complete: {report.success_count} succeeded, {report.failed_count} failed."
        )
        duration = time.time() - (self._scan_start_time or time.time())
        self.history_manager.add_entry(
            scan_date=datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
            device_name=self.selected_device.name if self.selected_device else "Unknown",
            files_recovered=report.success_count,
            destination=destination,
            duration_seconds=duration,
        )
        QMessageBox.information(
            self, "Recovery complete",
            f"Recovered {report.success_count} file(s) to:\n{destination}\n\n"
            f"See recovery_report.txt for details."
            + (f"\n\n{report.failed_count} file(s) failed." if report.failed_count else ""),
        )

    # ---------------------------------------------------------------- export
    def export_selected(self) -> None:
        items = self._current_tab_selection() or (
            self.results_manager.photos.visible_items + self.results_manager.files.visible_items
        )
        if not items:
            QMessageBox.information(self, "Nothing to export", "No items to export.")
            return

        path, selected_filter = QFileDialog.getSaveFileName(
            self, "Export items", "attendance_export", "CSV files (*.csv);;JSON files (*.json)"
        )
        if not path:
            return

        if path.endswith(".json") or "JSON" in selected_filter:
            export_json(items, path)
        else:
            export_csv(items, path)
        self.status_label.setText(f"Exported {len(items)} item(s) to {path}")

    # ----------------------------------------------------------------dialogs
    def open_settings(self) -> None:
        dialog = SettingsDialog(self.settings_manager, self)
        if dialog.exec() == QDialog.Accepted:
            self.engine = create_engine(force_mock=self.settings_manager.settings.demo_mode)
            self.preview_manager = PreviewManager(self.engine)
            self.refresh_devices()

    def open_history(self) -> None:
        HistoryDialog(self.history_manager, self).exec()

    def open_setup_help(self) -> None:
        SetupHelpDialog(self).exec()

    # ------------------------------------------------------------- lifecycle
    def closeEvent(self, event) -> None:
        self.settings_manager.update(splitter_sizes=self._splitter.sizes())
        self.history_manager.close()
        super().closeEvent(event)
