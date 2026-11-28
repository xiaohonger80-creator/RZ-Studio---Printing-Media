"""
RZ Studio — AI ID Photo & 8-Photo Card Print Utility
Entry point application for Desktop.
"""

import sys
import os
import signal
from pathlib import Path

# Add project root to sys.path before adaptive perf bootstrap
current_dir = Path(__file__).resolve().parent
project_root = current_dir.parent
if str(project_root) not in sys.path:
    sys.path.insert(0, str(project_root))

# Adaptive Low-Spec / Balanced / High-Spec thread pool configuration
from rz_studio.core.perf_profile import configure_runtime_env
_STARTUP_PROFILE = configure_runtime_env()

# Windows C-runtime DLL preload: load onnxruntime before PyQt5 to prevent access violation crashes
# (No slow rembg/numba import needed — pure ONNX engine starts 10x faster!)
try:
    import onnxruntime
except Exception:
    pass

try:
    import cv2
    cv2.ocl.setUseOpenCL(False)
    cv2.setNumThreads(_STARTUP_PROFILE.omp_threads)
except Exception:
    pass

from PyQt5.QtCore import Qt
from PyQt5.QtWidgets import QApplication
from PyQt5.QtGui import QIcon, QFont, QFontDatabase

from rz_studio.core.asset_generator import ensure_fallback_assets
from rz_studio.core.logo_generator import ensure_branding_assets
from rz_studio.ui.main_window import MainWindow


def load_application_fonts():
    """
    Register Kantumruy Pro (Bold Italic primary for Khmer/bilingual UI) and fallback fonts
    using addApplicationFontFromData so OneDrive / Windows sandbox paths always load cleanly.
    """
    fonts_dir = current_dir / "assets" / "fonts"
    if not fonts_dir.exists():
        return

    priority_names = [
        "KantumruyPro-BoldItalic.ttf",
        "KantumruyPro-Bold.ttf",
        "KantumruyPro-Italic.ttf",
        "KantumruyPro-Regular.ttf",
        "Poppins-BoldItalic.ttf",
        "Poppins-Bold.ttf",
        "Poppins-Regular.ttf",
    ]
    loaded = set()
    ordered_files = []
    for name in priority_names:
        p = fonts_dir / name
        if p.exists():
            ordered_files.append(p)
            loaded.add(p.name)
    for p in sorted(fonts_dir.glob("*.ttf")):
        if p.name not in loaded:
            ordered_files.append(p)

    for font_file in ordered_files:
        try:
            fid = QFontDatabase.addApplicationFontFromData(font_file.read_bytes())
            if fid < 0:
                QFontDatabase.addApplicationFont(str(font_file))
        except Exception:
            try:
                QFontDatabase.addApplicationFont(str(font_file))
            except Exception:
                pass


def load_stylesheet() -> str:
    """Load QSS stylesheet from ui/theme.qss."""
    qss_path = current_dir / "ui" / "theme.qss"
    if qss_path.exists():
        with open(qss_path, "r", encoding="utf-8") as f:
            return f.read()
    return ""


def main():
    # Allow Ctrl+C in terminal
    signal.signal(signal.SIGINT, signal.SIG_DFL)

    # Enable High-DPI scaling for crisp rendering on modern displays
    QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("RZ Studio")
    app.setOrganizationName("RZStudioCambodia")

    # Load custom fonts (Kantumruy Pro Bold Italic primary)
    load_application_fonts()

    # Set default app font to Kantumruy Pro Bold Italic for crisp Khmer & bilingual UI
    app_font = QFont()
    app_font.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
    app_font.setBold(True)
    app_font.setItalic(True)
    app_font.setPointSize(10)
    app.setFont(app_font)

    # Ensure branding logo assets & transparent outfit assets exist before GUI mounts
    branding = ensure_branding_assets()
    if branding["ico"].exists():
        app.setWindowIcon(QIcon(str(branding["ico"])))
    elif branding["mark"].exists():
        app.setWindowIcon(QIcon(str(branding["mark"])))
    ensure_fallback_assets()

    # Apply global stylesheet
    stylesheet = load_stylesheet()
    if stylesheet:
        app.setStyleSheet(stylesheet)

    # Launch Main Studio Window
    window = MainWindow()
    window.show()

    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
