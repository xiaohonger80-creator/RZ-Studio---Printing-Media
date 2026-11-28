"""
RZ Creative & Media Studio (វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ)
Unified App Shell:
- Top Navigation Rail (56px) with 3 colorful Module Tabs, PC Spec Switcher, and Live EN|ខ្មែរ Toggle
- Bottom Telemetry Status Bar (28px) with CPU, RAM, FFmpeg, and AI engine status
- Dynamic Cross-Module Handoff between ID Studio and PicsArt Editor
- High-DPI scaling & vibrant Dark-Slate/Neon theme loading
"""

import sys
import os
from pathlib import Path
from PyQt5.QtCore import Qt, QSize
from PyQt5.QtGui import QIcon, QFont
from PyQt5.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QStackedWidget, QPushButton, QLabel, QFrame, QButtonGroup
)

# Workspace path resolution
PROJECT_ROOT = Path(__file__).resolve().parent.parent
if str(PROJECT_ROOT) not in sys.path:
    sys.path.insert(0, str(PROJECT_ROOT))

from rz_creative_suite.shared.i18n import tr, i18n, LANG_EN, LANG_KM
from rz_creative_suite.shared.widgets import TelemetryBar, ToastOverlay
from rz_creative_suite.shared.asset_init import ensure_all_assets, get_assets_root
from rz_creative_suite.shared.updater import show_update_dialog
from rz_creative_suite.modules.id_photo_studio.ui_id_photo import IDPhotoStudioWidget
from rz_creative_suite.modules.picsart_editor.ui_picsart import PicsArtEditorWidget
from rz_creative_suite.modules.print_prepress.ui_print_shop import PrintShopDashboardWidget
from rz_creative_suite.modules.video_downloader.ui_downloader import VideoDownloaderWidget


class RZCreativeSuiteWindow(QMainWindow):
    """Unified Desktop Shell combining all three creative workspaces."""

    def __init__(self):
        super().__init__()
        self.setWindowTitle("RZ Creative & Media Studio — វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ")
        self.setMinimumSize(1200, 780)
        self.resize(1340, 860)

        # Ensure all sample assets exist on startup
        ensure_all_assets()

        # Set Window Icon
        icon_path = get_assets_root() / "branding" / "rz_logo.png"
        if icon_path.exists():
            self.setWindowIcon(QIcon(str(icon_path)))

        self.is_high_spec: bool = False
        self._build_ui()
        self._detect_hardware_profile()
        i18n.language_changed.connect(self._retranslate_ui)

    def _build_ui(self):
        central = QWidget()
        central.setObjectName("central_widget")
        self.setCentralWidget(central)

        main_layout = QVBoxLayout(central)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Top Navigation Bar (56px)
        nav_bar = QFrame()
        nav_bar.setObjectName("top_nav_bar")
        nav_bar.setFixedHeight(58)
        nav_layout = QHBoxLayout(nav_bar)
        nav_layout.setContentsMargins(14, 4, 14, 4)
        nav_layout.setSpacing(12)

        # Brand Title
        brand_col = QVBoxLayout()
        brand_col.setSpacing(0)
        self.lbl_brand_title = QLabel(tr("app_title"))
        self.lbl_brand_title.setObjectName("brand_title")
        self.lbl_brand_sub = QLabel("វេឡូ & អ៊ែរហ្សិត ស្ទូឌីយោ • Multi-Workspace Desktop Suite")
        self.lbl_brand_sub.setObjectName("brand_subtitle")
        brand_col.addWidget(self.lbl_brand_title)
        brand_col.addWidget(self.lbl_brand_sub)
        nav_layout.addLayout(brand_col)
        nav_layout.addSpacing(20)

        # 4 Module Navigation Tabs
        self.tab_group = QButtonGroup(self)
        self.btn_tab_id = self._create_tab_btn(tr("tab_id_photo"), 0)
        self.btn_tab_picsart = self._create_tab_btn(tr("tab_picsart"), 1)
        self.btn_tab_print = self._create_tab_btn(tr("tab_print_shop"), 2)
        self.btn_tab_dl = self._create_tab_btn(tr("tab_downloader"), 3)

        nav_layout.addWidget(self.btn_tab_id)
        nav_layout.addWidget(self.btn_tab_picsart)
        nav_layout.addWidget(self.btn_tab_print)
        nav_layout.addWidget(self.btn_tab_dl)
        nav_layout.addStretch()

        # PC Hardware Profile Toggle
        self.btn_spec_toggle = QPushButton(tr("profile_low"))
        self.btn_spec_toggle.setObjectName("spec_toggle_btn")
        self.btn_spec_toggle.clicked.connect(self._toggle_pc_spec)
        nav_layout.addWidget(self.btn_spec_toggle)

        # In-App Auto-Updater Button
        self.btn_update = QPushButton(tr("btn_check_update"))
        self.btn_update.setObjectName("update_nav_btn")
        self.btn_update.setStyleSheet("""
            QPushButton#update_nav_btn {
                background: qlineargradient(x1:0, y1:0, x2:1, y2:0, stop:0 #0284C7, stop:1 #0284C7);
                border: 1px solid #38BDF8;
                border-radius: 6px;
                color: #FFFFFF;
                font-weight: bold;
                padding: 6px 14px;
            }
            QPushButton#update_nav_btn:hover {
                background: #0369A1;
                border-color: #7DD3FC;
            }
        """)
        self.btn_update.clicked.connect(lambda: show_update_dialog(self))
        nav_layout.addWidget(self.btn_update)

        # Live Language Switcher Toggle
        self.btn_lang_toggle = QPushButton("ខ្មែរ (KM)")
        self.btn_lang_toggle.setObjectName("lang_toggle_btn")
        self.btn_lang_toggle.clicked.connect(self._toggle_language)
        nav_layout.addWidget(self.btn_lang_toggle)

        main_layout.addWidget(nav_bar)

        # 2. Central Workspace Stack (4 Modules)
        self.stack = QStackedWidget()
        self.module_id_studio = IDPhotoStudioWidget()
        self.module_picsart = PicsArtEditorWidget()
        self.module_print_shop = PrintShopDashboardWidget()
        self.module_downloader = VideoDownloaderWidget()

        self.stack.addWidget(self.module_id_studio)
        self.stack.addWidget(self.module_picsart)
        self.stack.addWidget(self.module_print_shop)
        self.stack.addWidget(self.module_downloader)

        main_layout.addWidget(self.stack, stretch=1)

        # Cross-Module Handoff Connections
        self.module_id_studio.send_to_editor_signal.connect(self._handoff_id_to_editor)
        self.module_id_studio.send_to_imposition_signal.connect(self._handoff_id_to_imposition)

        # 3. Bottom Telemetry Status Bar (30px)
        self.telemetry_bar = TelemetryBar()
        main_layout.addWidget(self.telemetry_bar)

        # Select first tab by default
        self.btn_tab_id.click()

    def _create_tab_btn(self, text: str, stack_index: int) -> QPushButton:
        btn = QPushButton(text)
        btn.setProperty("class", "nav_tab_btn")
        btn.setCheckable(True)
        self.tab_group.addButton(btn, stack_index)
        btn.clicked.connect(lambda: self._switch_tab(btn, stack_index))
        return btn

    def _switch_tab(self, btn: QPushButton, index: int):
        self.stack.setCurrentIndex(index)
        for b in self.tab_group.buttons():
            b.setProperty("active", "true" if b == btn else "false")
            b.style().unpolish(b)
            b.style().polish(b)

    def _toggle_pc_spec(self):
        self.is_high_spec = not self.is_high_spec
        self.module_downloader.set_hardware_profile(self.is_high_spec)
        if self.is_high_spec:
            self.btn_spec_toggle.setText(tr("profile_high"))
            self.btn_spec_toggle.setStyleSheet("background-color: #7C2D12; border: 1px solid #EA580C; color: #FFEDD5;")
            ToastOverlay(self, "Switched to High-Spec Profile (4x Downloads, Best Stream Merge)")
        else:
            self.btn_spec_toggle.setText(tr("profile_low"))
            self.btn_spec_toggle.setStyleSheet("background-color: #334155; border: 1px solid #475569; color: #F8FAFC;")
            ToastOverlay(self, "Switched to Low-Spec Profile (Optimized 1x Downloads, Low CPU/RAM)")

    def _toggle_language(self):
        current = i18n.current_language
        new_lang = LANG_KM if current == LANG_EN else LANG_EN
        i18n.set_language(new_lang)
        self.btn_lang_toggle.setText("English (EN)" if new_lang == LANG_KM else "ខ្មែរ (KM)")
        ToastOverlay(self, "Switched language to ខ្មែរ (Khmer)" if new_lang == LANG_KM else "Switched language to English (EN)")

    def _handoff_id_to_editor(self, image):
        """Receive edited ID photo and open directly in Module 2 (PicsArt Editor)."""
        self.module_picsart.set_source_image(image)
        self.btn_tab_picsart.click()

    def _handoff_id_to_imposition(self, image):
        """Receive edited ID photo and open directly in Module 3 (Print Imposition)."""
        self.module_print_shop.set_imposition_source(image)
        self.btn_tab_print.click()

    def _detect_hardware_profile(self):
        """Auto-detect system hardware to optimize for lower-spec PCs automatically."""
        try:
            import psutil
            ram_gb = psutil.virtual_memory().total / (1024 ** 3)
            cores = os.cpu_count() or 4
        except Exception:
            ram_gb = 4.0
            cores = 4

        # Low-spec threshold: <= 8.5GB RAM or <= 4 CPU cores
        if ram_gb <= 8.5 or cores <= 4:
            self.is_high_spec = False
            self.module_downloader.set_hardware_profile(False)
            self.btn_spec_toggle.setText(tr("profile_low"))
            self.btn_spec_toggle.setStyleSheet("background-color: #334155; border: 1px solid #475569; color: #F8FAFC;")
            ToastOverlay(self, tr("auto_low_spec_applied", cores, ram_gb))
        else:
            self.is_high_spec = True
            self.module_downloader.set_hardware_profile(True)
            self.btn_spec_toggle.setText(tr("profile_high"))
            self.btn_spec_toggle.setStyleSheet("background-color: #7C2D12; border: 1px solid #EA580C; color: #FFEDD5;")

    def _retranslate_ui(self, lang: str):
        self.lbl_brand_title.setText(tr("app_title"))
        self.btn_tab_id.setText(tr("tab_id_photo"))
        self.btn_tab_picsart.setText(tr("tab_picsart"))
        self.btn_tab_print.setText(tr("tab_print_shop"))
        self.btn_tab_dl.setText(tr("tab_downloader"))
        self.btn_spec_toggle.setText(tr("profile_high") if self.is_high_spec else tr("profile_low"))
        self.btn_update.setText(tr("btn_check_update"))


def main():
    """Application launcher."""
    # High-DPI Support
    if hasattr(Qt, "AA_EnableHighDpiScaling"):
        QApplication.setAttribute(Qt.AA_EnableHighDpiScaling, True)
    if hasattr(Qt, "AA_UseHighDpiPixmaps"):
        QApplication.setAttribute(Qt.AA_UseHighDpiPixmaps, True)

    app = QApplication(sys.argv)
    app.setApplicationName("RZ Creative & Media Studio")

    # Load vibrant Dark-Slate Theme
    theme_file = Path(__file__).resolve().parent / "shared" / "theme.qss"
    if theme_file.exists():
        with open(theme_file, "r", encoding="utf-8") as f:
            app.setStyleSheet(f.read())

    window = RZCreativeSuiteWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
