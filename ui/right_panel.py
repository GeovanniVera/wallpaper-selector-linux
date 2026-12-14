"""Right panel: preview image, status indicator, and log viewer."""

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QPixmap
from PyQt6.QtWidgets import (
    QLabel,
    QTextEdit,
    QVBoxLayout,
    QWidget,
)

_PREVIEW_WIDTH = 400
_PREVIEW_HEIGHT = 250
_PREVIEW_MIN_HEIGHT = 200


class RightPanel(QWidget):
    """Self-contained right panel for display-only information."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._build_ui()

    # ------------------------------------------------------------------
    # Public API
    # ------------------------------------------------------------------

    def show_preview(self, preview_path: str) -> None:
        """Display a scaled preview image from *preview_path*."""
        pix = QPixmap(preview_path)
        self.preview_label.setPixmap(
            pix.scaled(
                _PREVIEW_WIDTH,
                _PREVIEW_HEIGHT,
                Qt.AspectRatioMode.KeepAspectRatio,
                Qt.TransformationMode.SmoothTransformation,
            )
        )

    def show_no_preview(self) -> None:
        """Show the fallback text when no preview is available."""
        self.preview_label.setText("Sin vista previa disponible")

    def set_status(self, html: str) -> None:
        """Set the status label to an arbitrary HTML snippet."""
        self.status_label.setText(html)

    def append_log(self, msg: str) -> None:
        """Append a line to the log viewer."""
        self.log_view.append(msg)

    # ------------------------------------------------------------------
    # Internals
    # ------------------------------------------------------------------

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)

        self.preview_label = QLabel("Selecciona un wallpaper para ver detalles")
        self.preview_label.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.preview_label.setMinimumHeight(_PREVIEW_MIN_HEIGHT)

        self.status_label = QLabel()
        self.status_label.setTextFormat(Qt.TextFormat.RichText)

        self.log_view = QTextEdit()
        self.log_view.setReadOnly(True)

        layout.addWidget(self.preview_label)
        layout.addWidget(self.status_label)
        layout.addWidget(QLabel("Logs:"))
        layout.addWidget(self.log_view)
