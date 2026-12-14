"""Left panel: filters, wallpaper list, audio checkboxes, and action buttons."""

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QIcon
from PyQt6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from domain.entities import Wallpaper

_ALL_TYPES_LABEL = "Todos"
_WALLPAPER_TYPES: tuple[str, ...] = (_ALL_TYPES_LABEL, "video", "scene", "web")
_ICON_SCALE_FACTOR = 3


class LeftPanel(QWidget):
    """Self-contained left panel that owns filtering and list display."""

    apply_requested = pyqtSignal()
    stop_requested = pyqtSignal()
    autostart_requested = pyqtSignal()
    minimize_requested = pyqtSignal()
    refresh_requested = pyqtSignal()
    quit_requested = pyqtSignal()
    selection_changed = pyqtSignal(str)
    screen_changed = pyqtSignal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._wallpapers: dict[str, Wallpaper] = {}
        self._active_path: str | None = None

        self._build_ui()

    # ------------------------------------------------------------------
    # Public API (called by MainWindow)
    # ------------------------------------------------------------------

    def populate(self, wallpapers: dict[str, Wallpaper], active_path: str | None = None) -> None:
        """Store wallpapers and rebuild the visible list."""
        self._wallpapers = wallpapers
        self._active_path = active_path
        self._apply_filter()

    def select_by_path(self, path: str) -> None:
        """Select the item whose folder path matches *path*."""
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            if item is not None and item.data(Qt.ItemDataRole.UserRole) == path:
                self.list_widget.setCurrentItem(item)
                return

    def get_wallpaper(self, path: str) -> Wallpaper | None:
        """Return the wallpaper metadata for *path*, or *None*."""
        return self._wallpapers.get(path)

    def get_selected_path(self) -> str | None:
        """Return the folder path of the currently selected item, or *None*."""
        item = self.list_widget.currentItem()
        if item is None:
            return None
        return item.data(Qt.ItemDataRole.UserRole)

    def set_audio_state(self, audio: bool, silent: bool) -> None:
        """Set the two audio checkboxes programmatically."""
        self.audio_checkbox.setChecked(audio)
        self.silent_checkbox.setChecked(silent)

    def set_screens(self, screens: list[str], current: str) -> None:
        """Populate the monitor combo with *screens*, selecting *current*."""
        self.screen_combo.blockSignals(True)
        self.screen_combo.clear()
        self.screen_combo.addItems(screens)
        if current in screens:
            self.screen_combo.setCurrentText(current)
        elif screens:
            self.screen_combo.setCurrentText(screens[0])
        self.screen_combo.blockSignals(False)

    def get_screen(self) -> str:
        """Return the monitor currently selected in the combo."""
        return self.screen_combo.currentText()

    def get_audio_state(self) -> tuple[bool, bool]:
        """Return ``(audio_processing, silent)`` checkbox states."""
        return self.audio_checkbox.isChecked(), self.silent_checkbox.isChecked()

    def set_active_highlight(self, path: str) -> None:
        """Bold the item matching *path*; unbold everything else."""
        self._active_path = path
        self._refresh_bold()

    def clear_active_highlight(self) -> None:
        """Remove bold from all items."""
        self._active_path = None
        self._refresh_bold()

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        # --- filter row ---
        filter_row = QHBoxLayout()
        self.search_input = QLineEdit()
        self.search_input.setPlaceholderText("Buscar wallpaper...")
        self.search_input.setClearButtonEnabled(True)
        self.search_input.textChanged.connect(self._apply_filter)
        self.type_combo = QComboBox()
        self.type_combo.addItems(list(_WALLPAPER_TYPES))
        self.type_combo.currentTextChanged.connect(self._apply_filter)
        filter_row.addWidget(self.search_input, 1)
        filter_row.addWidget(self.type_combo)
        layout.addLayout(filter_row)

        # --- monitor selector ---
        screen_row = QHBoxLayout()
        screen_label = QLabel("Monitor:")
        self.screen_combo = QComboBox()
        self.screen_combo.currentTextChanged.connect(self.screen_changed.emit)
        screen_row.addWidget(screen_label)
        screen_row.addWidget(self.screen_combo, 1)
        layout.addLayout(screen_row)

        # --- list ---
        self.list_widget = QListWidget()
        self.list_widget.setIconSize(self.list_widget.iconSize() * _ICON_SCALE_FACTOR)
        self.list_widget.itemSelectionChanged.connect(self._on_selection)
        layout.addWidget(self.list_widget)

        # --- audio checkboxes ---
        audio_row = QHBoxLayout()
        self.audio_checkbox = QCheckBox("Procesar audio del wallpaper")
        self.audio_checkbox.setChecked(False)
        self.silent_checkbox = QCheckBox("Silenciar completamente")
        self.silent_checkbox.setChecked(False)
        self.audio_checkbox.toggled.connect(self._on_audio_toggle)
        self.silent_checkbox.toggled.connect(self._on_silent_toggle)
        audio_row.addWidget(self.audio_checkbox)
        audio_row.addWidget(self.silent_checkbox)
        layout.addLayout(audio_row)

        # --- action buttons ---
        btn_row = QHBoxLayout()
        apply_btn = QPushButton("Aplicar")
        apply_btn.clicked.connect(self.apply_requested.emit)
        stop_btn = QPushButton("Detener")
        stop_btn.clicked.connect(self.stop_requested.emit)
        autostart_btn = QPushButton("Fijar como autostart")
        autostart_btn.clicked.connect(self.autostart_requested.emit)
        btn_row.addWidget(apply_btn)
        btn_row.addWidget(stop_btn)
        btn_row.addWidget(autostart_btn)
        layout.addLayout(btn_row)

        minimize_row = QHBoxLayout()
        refresh_btn = QPushButton("Refrescar")
        refresh_btn.clicked.connect(self.refresh_requested.emit)
        minimize_btn = QPushButton("Minimizar a bandeja")
        minimize_btn.clicked.connect(self.minimize_requested.emit)
        minimize_row.addWidget(refresh_btn)
        minimize_row.addWidget(minimize_btn)
        layout.addLayout(minimize_row)

        quit_row = QHBoxLayout()
        quit_btn = QPushButton("Salir")
        quit_btn.clicked.connect(self.quit_requested.emit)
        quit_row.addWidget(quit_btn)
        layout.addLayout(quit_row)

    # --- filtering ---

    def _apply_filter(self) -> None:
        """Rebuild the list according to text search and type combo."""
        search = self.search_input.text().strip().lower()
        wtype = self.type_combo.currentText()

        self.list_widget.clear()
        for path, info in sorted(self._wallpapers.items()):
            if search and search not in info.title.lower():
                continue
            if wtype != _ALL_TYPES_LABEL and info.type != wtype:
                continue
            item = QListWidgetItem(f"{info.title}  [{info.type}]")
            item.setData(Qt.ItemDataRole.UserRole, path)
            if info.preview is not None:
                item.setIcon(QIcon(str(info.preview)))
            if path == self._active_path:
                font = item.font()
                font.setBold(True)
                item.setFont(font)
            self.list_widget.addItem(item)

    def _refresh_bold(self) -> None:
        """Update bold state for all visible items without a full rebuild."""
        for i in range(self.list_widget.count()):
            item = self.list_widget.item(i)
            font = item.font()
            font.setBold(item.data(Qt.ItemDataRole.UserRole) == self._active_path)
            item.setFont(font)

    # --- audio mutual exclusion ---

    def _on_audio_toggle(self, checked: bool) -> None:
        if checked and self.silent_checkbox.isChecked():
            self.silent_checkbox.setChecked(False)

    def _on_silent_toggle(self, checked: bool) -> None:
        if checked and self.audio_checkbox.isChecked():
            self.audio_checkbox.setChecked(False)

    # --- selection ---

    def _on_selection(self) -> None:
        path = self.get_selected_path()
        if path is not None:
            self.selection_changed.emit(path)
