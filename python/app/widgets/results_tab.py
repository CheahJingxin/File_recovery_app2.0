"""One Photos or Files tab: filter toolbar + results table."""
from __future__ import annotations

from typing import List

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from ..engine.base import RecoverableItem
from ..models.filters import DateRange, FilterState, SizeBucket, SortOrder
from ..utils import format_bytes, format_epoch

_COLUMNS = ["Name", "Type", "Size", "Deleted", "Confidence"]


class ResultsTab(QWidget):
    filters_changed = Signal(object)     # FilterState
    reset_requested = Signal()
    selection_changed = Signal(list)     # List[RecoverableItem]
    item_activated = Signal(object)      # RecoverableItem

    def __init__(self, type_options: List[str], initial_filters: FilterState, parent=None):
        super().__init__(parent)
        self._items: List[RecoverableItem] = []
        self._build_ui(type_options, initial_filters)

    def _build_ui(self, type_options: List[str], initial_filters: FilterState) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(8, 8, 8, 8)

        # --- filter toolbar -------------------------------------------------
        toolbar = QHBoxLayout()

        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Search by name…")
        self.search_input.textChanged.connect(self._emit_filters)
        toolbar.addWidget(self.search_input, stretch=2)

        self.type_combo = QComboBox()
        self.type_combo.addItems(type_options)
        self.type_combo.currentTextChanged.connect(self._emit_filters)
        toolbar.addWidget(self.type_combo)

        self.date_combo = QComboBox()
        self.date_combo.addItems([d.value for d in DateRange])
        self.date_combo.currentTextChanged.connect(self._emit_filters)
        toolbar.addWidget(self.date_combo)

        self.size_combo = QComboBox()
        self.size_combo.addItems([s.value for s in SizeBucket])
        self.size_combo.currentTextChanged.connect(self._emit_filters)
        toolbar.addWidget(self.size_combo)

        self.confidence_combo = QComboBox()
        self.confidence_combo.addItems(["Any confidence", "Excellent", "Good", "Partial", "Corrupted"])
        self.confidence_combo.currentTextChanged.connect(self._emit_filters)
        toolbar.addWidget(self.confidence_combo)

        self.sort_combo = QComboBox()
        self.sort_combo.addItems([s.value for s in SortOrder])
        self.sort_combo.currentTextChanged.connect(self._emit_filters)
        toolbar.addWidget(self.sort_combo)

        reset_btn = QPushButton("Reset")
        reset_btn.clicked.connect(self.reset_requested.emit)
        toolbar.addWidget(reset_btn)

        layout.addLayout(toolbar)

        # --- count label ------------------------------------------------
        self.count_label = QLabel("0 items")
        layout.addWidget(self.count_label)

        # --- table --------------------------------------------------------
        self.table = QTableWidget(0, len(_COLUMNS))
        self.table.setHorizontalHeaderLabels(_COLUMNS)
        self.table.horizontalHeader().setSectionResizeMode(0, QHeaderView.Stretch)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.ExtendedSelection)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.itemSelectionChanged.connect(self._on_selection_changed)
        self.table.cellDoubleClicked.connect(self._on_row_activated)
        layout.addWidget(self.table)

    # ------------------------------------------------------------------ data
    def set_visible_items(self, items: List[RecoverableItem]) -> None:
        self._items = items
        self.table.setRowCount(len(items))
        for row, item in enumerate(items):
            self.table.setItem(row, 0, QTableWidgetItem(item.name))
            self.table.setItem(row, 1, QTableWidgetItem(item.file_type or item.extension.upper()))
            self.table.setItem(row, 2, QTableWidgetItem(format_bytes(item.size_bytes)))
            self.table.setItem(row, 3, QTableWidgetItem(format_epoch(item.deleted_at_epoch)))
            self.table.setItem(row, 4, QTableWidgetItem(item.confidence.value))
        self.count_label.setText(f"{len(items)} item{'s' if len(items) != 1 else ''}")

    def selected_items(self) -> List[RecoverableItem]:
        rows = sorted({idx.row() for idx in self.table.selectedIndexes()})
        return [self._items[r] for r in rows if r < len(self._items)]

    # --------------------------------------------------------------- signals
    def _on_selection_changed(self) -> None:
        self.selection_changed.emit(self.selected_items())

    def _on_row_activated(self, row: int, _col: int) -> None:
        if 0 <= row < len(self._items):
            self.item_activated.emit(self._items[row])

    def _emit_filters(self, *_args) -> None:
        confidence_text = self.confidence_combo.currentText()
        from ..engine.base import ConfidenceLevel
        confidence = None
        if confidence_text != "Any confidence":
            confidence = next((c for c in ConfidenceLevel if c.value == confidence_text), None)

        state = FilterState(
            search_text=self.search_input.text(),
            type_filter=self.type_combo.currentText(),
            date_range=next(d for d in DateRange if d.value == self.date_combo.currentText()),
            size_bucket=next(s for s in SizeBucket if s.value == self.size_combo.currentText()),
            confidence=confidence,
            sort_order=next(s for s in SortOrder if s.value == self.sort_combo.currentText()),
        )
        self.filters_changed.emit(state)

    def reset_ui(self) -> None:
        self.search_input.clear()
        self.type_combo.setCurrentIndex(0)
        self.date_combo.setCurrentIndex(0)
        self.size_combo.setCurrentIndex(0)
        self.confidence_combo.setCurrentIndex(0)
        self.sort_combo.setCurrentIndex(0)
