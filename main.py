"""Entry point for TypingKhmer desktop application."""

from __future__ import annotations

import ctypes
import sys

from PySide6.QtGui import QColor, QFontDatabase, QPalette
from PySide6.QtWidgets import QApplication

from src.main_window import MainWindow, load_app_icon
from src.paths import ASSETS_DIR


def _build_light_palette() -> QPalette:
    palette = QPalette()
    palette.setColor(QPalette.ColorRole.Window, QColor("#f4f6f9"))
    palette.setColor(QPalette.ColorRole.WindowText, QColor("#1f2937"))
    palette.setColor(QPalette.ColorRole.Base, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.AlternateBase, QColor("#f1f5f9"))
    palette.setColor(QPalette.ColorRole.ToolTipBase, QColor("#ffffff"))
    palette.setColor(QPalette.ColorRole.ToolTipText, QColor("#111827"))
    palette.setColor(QPalette.ColorRole.Text, QColor("#111827"))
    palette.setColor(QPalette.ColorRole.Button, QColor("#f8fafc"))
    palette.setColor(QPalette.ColorRole.ButtonText, QColor("#1f2937"))
    palette.setColor(QPalette.ColorRole.Highlight, QColor("#4f46e5"))
    palette.setColor(QPalette.ColorRole.HighlightedText, QColor("#ffffff"))
    return palette


def main() -> int:
    if sys.platform == "win32":
        try:
            ctypes.windll.shell32.SetCurrentProcessExplicitAppUserModelID(
                "typingkhmer.desktop.app"
            )
        except Exception:
            pass

    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    app.setPalette(_build_light_palette())
    app.setApplicationName("TypingKhmer")
    app.setOrganizationName("TypingKhmer")
    icon = load_app_icon()
    if not icon.isNull():
        app.setWindowIcon(icon)

    bundled_font = ASSETS_DIR / "KhmerOSbattambang.ttf"
    if bundled_font.is_file():
        QFontDatabase.addApplicationFont(str(bundled_font))

    window = MainWindow()
    window.show()
    window.login_view.name_edit.setFocus()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
