"""
AI Remove BG Settings & Model Fetcher Dialog for RZ Studio.
Covers BOTH:
  - Tab 1: Online Cloud AI APIs (Auto Hybrid, Remove.bg, PhotoRoom, Clipdrop,
           Google Gemini, withoutBG, HuggingFace Inference, Custom Endpoint)
  - Tab 2: Local Offline AI Models (Auto Smart Portrait, BiRefNet-Lite, BRIA RMBG-1.4,
           Hivision MODNet, U2Net Cloth Seg Shirt Shield, BiRefNet-Portrait Pro, U2NetP)
           with built-in 1-click model downloader & progress bar.
"""

from typing import Dict
from PyQt5.QtCore import Qt, QThread, pyqtSignal
from PyQt5.QtWidgets import (
    QDialog,
    QVBoxLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QComboBox,
    QPushButton,
    QGroupBox,
    QMessageBox,
    QTabWidget,
    QWidget,
    QScrollArea,
    QCheckBox,
    QProgressBar,
    QFrame,
)

from rz_studio.core.config_manager import config_manager
from rz_studio.core.api_client import test_provider_connection
from rz_studio.core.model_fetcher import (
    LOCAL_AI_MODELS,
    LOCAL_ENGINE_MODES,
    is_model_downloaded,
    download_model,
)


class ModelDownloadWorker(QThread):
    """Non-blocking background downloader for local ONNX AI models."""

    progress_changed = pyqtSignal(str, int, float, float)  # model_id, pct, dl_mb, total_mb
    model_finished = pyqtSignal(str, bool, str)            # model_id, ok, msg
    all_finished = pyqtSignal()

    def __init__(self, model_ids, parent=None):
        super().__init__(parent)
        self.model_ids = list(model_ids)
        self._cancelled = False

    def cancel(self):
        self._cancelled = True

    def run(self):
        for mid in self.model_ids:
            if self._cancelled:
                break
            try:
                def _cb(pct, dl, tot, m=mid):
                    self.progress_changed.emit(m, pct, dl, tot)

                p = download_model(mid, progress_callback=_cb, cancel_check=lambda: self._cancelled)
                self.model_finished.emit(mid, True, str(p))
            except Exception as e:
                self.model_finished.emit(mid, False, str(e))
        self.all_finished.emit()


class ApiSettingsDialog(QDialog):
    """Unified Local + Online AI Background Removal Settings & Model Manager."""

    settings_changed = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("🤖 ការកំណត់ AI Remove BG — Local & Online (AI Engine & API Keys)")
        self.resize(640, 620)
        self.setModal(True)
        self._dl_worker = None
        self._model_status_labels: Dict[str, QLabel] = {}
        self._model_dl_buttons: Dict[str, QPushButton] = {}
        self._init_ui()

    def _init_ui(self):
        layout = QVBoxLayout(self)
        layout.setSpacing(10)
        layout.setContentsMargins(14, 14, 14, 14)

        header = QLabel(
            "<b>ម៉ាស៊ីន AI កាត់ផ្ទៃខាងក្រោយ — ស្គាល់មនុស្ស សរសៃសក់ និងអាវយ៉ាងច្បាស់ (Local + Online)</b><br>"
            "<span style='color: #9CA3AF; font-size: 11px;'>"
            "គាំទ្រ Local AI Offline (RMBG-1.4, Hivision MODNet, BiRefNet-Lite, Cloth-Seg) "
            "និង Online API (Remove.bg, PhotoRoom, Clipdrop, Gemini, withoutBG, HuggingFace)។"
            "</span>"
        )
        header.setWordWrap(True)
        layout.addWidget(header)

        # Provider Mode Selector (Top-Level)
        grp_provider = QGroupBox("ជ្រើសរើសម៉ាស៊ីន AI សកម្ម (Active AI Mode — Local / Online)")
        prov_layout = QVBoxLayout(grp_provider)
        prov_layout.setSpacing(6)

        self.combo_provider = QComboBox()
        self.combo_provider.addItem("⚡ Local AI Offline (ឥតគិតថ្លៃ • ស្គាល់មនុស្ស សក់ & អាវ)", "local")
        self.combo_provider.addItem("🌐 Auto Hybrid (Online API មុន → ប្តូរមក Local AI បើ Offline)", "auto_hybrid")
        self.combo_provider.addItem("✨ Remove.bg API (Person + Hair + Shirt)", "remove_bg")
        self.combo_provider.addItem("📸 PhotoRoom API (Pro Studio Portrait Segment)", "photoroom")
        self.combo_provider.addItem("🎨 Clipdrop API (Stability AI)", "clipdrop")
        self.combo_provider.addItem("🚀 Google Gemini API (AI Studio Portrait Isolation)", "gemini")
        self.combo_provider.addItem("🧩 withoutBG API (High-Precision Alpha Matting)", "withoutbg")
        self.combo_provider.addItem("🤗 HuggingFace Inference API (Cloud RMBG / BiRefNet)", "huggingface")
        self.combo_provider.addItem("🔧 Custom API Endpoint (Self-Hosted / FastAPI)", "custom")

        active_prov = config_manager.active_ai_provider
        idx = self.combo_provider.findData(active_prov)
        if idx >= 0:
            self.combo_provider.setCurrentIndex(idx)
        prov_layout.addWidget(self.combo_provider)

        self.chk_fallback = QCheckBox("បើ Online API មានបញ្ហា ឬគ្មានអ៊ីនធឺណិត ឱ្យប្ដូរមក Local AI ស្វ័យប្រវត្តិ (Auto Fallback to Local AI)")
        self.chk_fallback.setChecked(config_manager.online_fallback_to_local)
        prov_layout.addWidget(self.chk_fallback)
        layout.addWidget(grp_provider)

        # Two clean tabs: Local AI Models & Online Cloud APIs
        self.tabs = QTabWidget()
        self.tabs.addTab(self._build_local_tab(), "🧠 Local Offline AI Models (Fetch)")
        self.tabs.addTab(self._build_online_tab(), "☁️ Online Cloud API Keys")
        layout.addWidget(self.tabs, 1)

        # Bottom Action Buttons
        btn_layout = QHBoxLayout()
        btn_layout.setSpacing(8)

        self.btn_test = QPushButton("🔍 ធ្វើតេស្តសាកល្បង (Test Active Engine)")
        self.btn_test.setObjectName("SecondaryCTA")
        self.btn_test.clicked.connect(self._test_connection)

        self.btn_save = QPushButton("💾 រក្សាទុក & អនុវត្តភ្លាម (Save & Apply)")
        self.btn_save.setObjectName("PrimaryCTA")
        self.btn_save.clicked.connect(self._save_settings)

        self.btn_close = QPushButton("បិទ (Close)")
        self.btn_close.setObjectName("SecondaryCTA")
        self.btn_close.clicked.connect(self.close)

        btn_layout.addWidget(self.btn_test)
        btn_layout.addStretch()
        btn_layout.addWidget(self.btn_save)
        btn_layout.addWidget(self.btn_close)
        layout.addLayout(btn_layout)

    # =========================================================================
    # Tab 1: Local Offline AI Engine & Model Fetcher
    # =========================================================================
    def _build_local_tab(self) -> QWidget:
        tab = QWidget()
        v = QVBoxLayout(tab)
        v.setSpacing(8)
        v.setContentsMargins(8, 8, 8, 8)

        # Local Engine Mode
        v.addWidget(QLabel("<b>ជ្រើសរើសម៉ូដែល Local AI (Local Segmentation Model):</b>"))
        self.combo_local_model = QComboBox()
        for m in LOCAL_ENGINE_MODES:
            self.combo_local_model.addItem(m["title_km"], m["id"])
        cur_local = config_manager.local_ai_model
        idx_l = self.combo_local_model.findData(cur_local)
        if idx_l >= 0:
            self.combo_local_model.setCurrentIndex(idx_l)
        v.addWidget(self.combo_local_model)

        # Hair & Shirt Precision Toggles
        toggles_row = QHBoxLayout()
        self.chk_hair_matting = QCheckBox("✨ កាត់សរសៃសក់ & លុបគែមពណ៌ (Fine Hair Matting)")
        self.chk_hair_matting.setChecked(config_manager.hair_matting_enabled)
        self.chk_shirt_protect = QCheckBox("👔 ការពារអាវស/អាវធំកុំឱ្យដាច់ (Shirt Shield)")
        self.chk_shirt_protect.setChecked(config_manager.shirt_protect_enabled)
        toggles_row.addWidget(self.chk_hair_matting)
        toggles_row.addWidget(self.chk_shirt_protect)
        v.addLayout(toggles_row)

        # Model Fetcher List inside ScrollArea
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        list_widget = QWidget()
        list_layout = QVBoxLayout(list_widget)
        list_layout.setSpacing(6)
        list_layout.setContentsMargins(4, 4, 4, 4)

        for mid, spec in LOCAL_AI_MODELS.items():
            row_frame = QFrame()
            row_frame.setStyleSheet(
                "QFrame { background-color: #1E222B; border: 1px solid #2D3442; border-radius: 6px; }"
            )
            rl = QHBoxLayout(row_frame)
            rl.setContentsMargins(8, 6, 8, 6)
            rl.setSpacing(8)

            info_lbl = QLabel(
                f"<b>{spec['title_en'].split('—')[0].strip()}</b> "
                f"<span style='color:#9CA3AF; font-size:10px;'>({spec['size_mb']} MB)</span><br>"
                f"<span style='color:#D1D5DB; font-size:10px;'>{spec['title_km']}</span>"
            )
            info_lbl.setWordWrap(True)
            info_lbl.setStyleSheet("border: none; background: transparent;")

            installed = is_model_downloaded(mid)
            st_lbl = QLabel("✅ Installed" if installed else "⬇️ Not Installed")
            st_lbl.setFixedWidth(95)
            st_lbl.setAlignment(Qt.AlignCenter)
            st_lbl.setStyleSheet(
                "border: none; background: transparent; font-weight: bold; font-size: 10px; "
                + ("color: #34D399;" if installed else "color: #FBBF24;")
            )
            self._model_status_labels[mid] = st_lbl

            btn_dl = QPushButton("✔ រួចរាល់" if installed else "⬇️ Fetch")
            btn_dl.setFixedWidth(82)
            btn_dl.setEnabled(not installed)
            btn_dl.clicked.connect(lambda checked=False, m=mid: self._start_download([m]))
            self._model_dl_buttons[mid] = btn_dl

            rl.addWidget(info_lbl, 1)
            rl.addWidget(st_lbl)
            rl.addWidget(btn_dl)
            list_layout.addWidget(row_frame)

        list_layout.addStretch()
        scroll.setWidget(list_widget)
        v.addWidget(scroll, 1)

        # Fetch Progress Bar & Batch Fetch Button
        dl_bar_row = QHBoxLayout()
        self.btn_fetch_recommended = QPushButton("⬇️ ទាញយកឈុត AI ពេញនិយម (Fetch Recommended Pack)")
        self.btn_fetch_recommended.setObjectName("SecondaryCTA")
        self.btn_fetch_recommended.clicked.connect(self._fetch_recommended_pack)

        self.btn_cancel_dl = QPushButton("បោះបង់ (Cancel)")
        self.btn_cancel_dl.setVisible(False)
        self.btn_cancel_dl.clicked.connect(self._cancel_download)

        dl_bar_row.addWidget(self.btn_fetch_recommended)
        dl_bar_row.addWidget(self.btn_cancel_dl)
        v.addLayout(dl_bar_row)

        self.dl_progress = QProgressBar()
        self.dl_progress.setRange(0, 100)
        self.dl_progress.setVisible(False)
        v.addWidget(self.dl_progress)

        self.lbl_dl_status = QLabel("")
        self.lbl_dl_status.setStyleSheet("color: #60A5FA; font-size: 11px;")
        self.lbl_dl_status.setVisible(False)
        v.addWidget(self.lbl_dl_status)

        return tab

    # =========================================================================
    # Tab 2: Online Cloud API Credentials
    # =========================================================================
    def _build_online_tab(self) -> QWidget:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        content = QWidget()
        keys_layout = QVBoxLayout(content)
        keys_layout.setSpacing(7)
        keys_layout.setContentsMargins(10, 10, 10, 10)

        # Remove.bg
        keys_layout.addWidget(QLabel("<b>Remove.bg API Key</b> (Person + Hair + Shirt):"))
        self.txt_remove_bg = QLineEdit()
        self.txt_remove_bg.setPlaceholderText("ឧទាហរណ៍: aBcDeFgHiJkLmNoPqRsTuVwXyZ123456")
        self.txt_remove_bg.setText(config_manager.get_api_key("remove_bg"))
        self.txt_remove_bg.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_remove_bg)

        # PhotoRoom
        keys_layout.addWidget(QLabel("<b>PhotoRoom API Key</b> (Pro Studio Segment):"))
        self.txt_photoroom = QLineEdit()
        self.txt_photoroom.setPlaceholderText("ឧទាហរណ៍: sandbox_sk_pr_... ឬ sk_pr_...")
        self.txt_photoroom.setText(config_manager.get_api_key("photoroom"))
        self.txt_photoroom.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_photoroom)

        # Clipdrop
        keys_layout.addWidget(QLabel("<b>Clipdrop API Key</b> (Stability AI):"))
        self.txt_clipdrop = QLineEdit()
        self.txt_clipdrop.setPlaceholderText("ឧទាហរណ៍: cd_api_...")
        self.txt_clipdrop.setText(config_manager.get_api_key("clipdrop"))
        self.txt_clipdrop.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_clipdrop)

        # Google Gemini
        keys_layout.addWidget(QLabel("<b>Google Gemini API Key</b> (AI Studio):"))
        self.txt_gemini = QLineEdit()
        self.txt_gemini.setPlaceholderText("ឧទាហរណ៍: AIzaSyD-...")
        self.txt_gemini.setText(config_manager.get_api_key("gemini"))
        self.txt_gemini.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_gemini)

        # withoutBG
        keys_layout.addWidget(QLabel("<b>withoutBG API Key</b> (Alpha Channel Matting):"))
        self.txt_withoutbg = QLineEdit()
        self.txt_withoutbg.setPlaceholderText("ឧទាហរណ៍: sk_live_...")
        self.txt_withoutbg.setText(config_manager.get_api_key("withoutbg"))
        self.txt_withoutbg.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_withoutbg)

        # HuggingFace
        keys_layout.addWidget(QLabel("<b>HuggingFace Token</b> (Cloud BRIA RMBG / BiRefNet):"))
        self.txt_hf = QLineEdit()
        self.txt_hf.setPlaceholderText("ឧទាហរណ៍: hf_...")
        self.txt_hf.setText(config_manager.get_api_key("huggingface"))
        self.txt_hf.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_hf)

        keys_layout.addWidget(QLabel("HuggingFace Model ID:"))
        self.txt_hf_model = QLineEdit()
        self.txt_hf_model.setPlaceholderText("briaai/RMBG-1.4")
        self.txt_hf_model.setText(config_manager.get("huggingface_model", "briaai/RMBG-1.4"))
        keys_layout.addWidget(self.txt_hf_model)

        # Custom Endpoint
        keys_layout.addWidget(QLabel("<b>Custom Endpoint URL</b> (Self-Hosted / FastAPI):"))
        self.txt_custom_url = QLineEdit()
        self.txt_custom_url.setPlaceholderText("https://your-api-endpoint.com/remove-bg")
        self.txt_custom_url.setText(config_manager.get("custom_api_endpoint", ""))
        keys_layout.addWidget(self.txt_custom_url)

        keys_layout.addWidget(QLabel("Custom API Key:"))
        self.txt_custom_key = QLineEdit()
        self.txt_custom_key.setPlaceholderText("Bearer token (if required)")
        self.txt_custom_key.setText(config_manager.get_api_key("custom"))
        self.txt_custom_key.setEchoMode(QLineEdit.PasswordEchoOnEdit)
        keys_layout.addWidget(self.txt_custom_key)

        keys_layout.addStretch()
        scroll.setWidget(content)
        return scroll

    # =========================================================================
    # Model Download Handling
    # =========================================================================
    def _fetch_recommended_pack(self):
        missing = [
            mid for mid in ("hivision_modnet", "rmbg_1_4", "birefnet_lite", "u2net_cloth_seg")
            if not is_model_downloaded(mid)
        ]
        if not missing:
            QMessageBox.information(
                self,
                "Models Ready",
                "✅ ឈុត Local AI ទាំង ៤ (Hivision MODNet, BRIA RMBG-1.4, BiRefNet-Lite, U2Net Cloth Seg) ត្រូវបានដំឡើងរួចរាល់ហើយ!",
            )
            return
        self._start_download(missing)

    def _start_download(self, model_ids):
        if self._dl_worker and self._dl_worker.isRunning():
            return
        self.dl_progress.setValue(0)
        self.dl_progress.setVisible(True)
        self.lbl_dl_status.setText(f"កំពុងទាញយក {model_ids[0]}...")
        self.lbl_dl_status.setVisible(True)
        self.btn_cancel_dl.setVisible(True)
        self.btn_fetch_recommended.setEnabled(False)
        for btn in self._model_dl_buttons.values():
            btn.setEnabled(False)

        self._dl_worker = ModelDownloadWorker(model_ids, self)
        self._dl_worker.progress_changed.connect(self._on_dl_progress)
        self._dl_worker.model_finished.connect(self._on_dl_model_finished)
        self._dl_worker.all_finished.connect(self._on_dl_all_finished)
        self._dl_worker.start()

    def _cancel_download(self):
        if self._dl_worker and self._dl_worker.isRunning():
            self._dl_worker.cancel()
            self.lbl_dl_status.setText("កំពុងបោះបង់ការទាញយក...")

    def _on_dl_progress(self, mid: str, pct: int, dl_mb: float, total_mb: float):
        self.dl_progress.setValue(pct)
        self.lbl_dl_status.setText(f"⬇️ កំពុងទាញយក {mid}: {pct}% ({dl_mb:.1f} / {total_mb:.1f} MB)")

    def _on_dl_model_finished(self, mid: str, ok: bool, msg: str):
        if ok:
            if mid in self._model_status_labels:
                self._model_status_labels[mid].setText("✅ Installed")
                self._model_status_labels[mid].setStyleSheet(
                    "border: none; background: transparent; font-weight: bold; font-size: 10px; color: #34D399;"
                )
            if mid in self._model_dl_buttons:
                self._model_dl_buttons[mid].setText("✔ រួចរាល់")
                self._model_dl_buttons[mid].setEnabled(False)
            self.lbl_dl_status.setText(f"✅ ទាញយក {mid} ជោគជ័យ!")
        else:
            self.lbl_dl_status.setText(f"❌ ទាញយក {mid} បរាជ័យ: {msg[:100]}")

    def _on_dl_all_finished(self):
        self.btn_cancel_dl.setVisible(False)
        self.btn_fetch_recommended.setEnabled(True)
        for mid, btn in self._model_dl_buttons.items():
            if not is_model_downloaded(mid):
                btn.setEnabled(True)

    # =========================================================================
    # Test & Save
    # =========================================================================
    def _test_connection(self):
        prov = self.combo_provider.currentData()
        key_widgets = {
            "remove_bg": self.txt_remove_bg,
            "photoroom": self.txt_photoroom,
            "clipdrop": self.txt_clipdrop,
            "gemini": self.txt_gemini,
            "withoutbg": self.txt_withoutbg,
            "huggingface": self.txt_hf,
            "custom": self.txt_custom_key,
        }
        if prov in ("local", "auto_hybrid"):
            installed = [m for m in LOCAL_AI_MODELS if is_model_downloaded(m)]
            msg = (
                f"✅ Local AI Engine រួចរាល់ (Offline 100%)!\n"
                f"ម៉ូដែលដែលបានដំឡើង ({len(installed)}): {', '.join(installed) or 'None (GrabCut Fallback)'}"
            )
            if prov == "auto_hybrid":
                msg += "\n\n🌐 Auto Hybrid: នឹងសាកល្បង Online API មុន បើ Offline នឹងប្រើ Local AI ដោយស្វ័យប្រវត្តិ។"
            QMessageBox.information(self, "AI Engine Status", msg)
            return

        key = key_widgets[prov].text().strip() if prov in key_widgets else ""
        extra = self.txt_custom_url.text().strip() if prov == "custom" else ""
        ok, msg = test_provider_connection(prov, api_key=key, extra=extra)
        if ok:
            QMessageBox.information(self, "API Test Success", msg)
        else:
            QMessageBox.warning(self, "API Test Result", msg)

    def _save_settings(self):
        config_manager.active_ai_provider = self.combo_provider.currentData()
        config_manager.local_ai_model = self.combo_local_model.currentData()
        config_manager.hair_matting_enabled = self.chk_hair_matting.isChecked()
        config_manager.shirt_protect_enabled = self.chk_shirt_protect.isChecked()
        config_manager.online_fallback_to_local = self.chk_fallback.isChecked()

        config_manager.set_api_key("remove_bg", self.txt_remove_bg.text())
        config_manager.set_api_key("photoroom", self.txt_photoroom.text())
        config_manager.set_api_key("clipdrop", self.txt_clipdrop.text())
        config_manager.set_api_key("gemini", self.txt_gemini.text())
        config_manager.set_api_key("withoutbg", self.txt_withoutbg.text())
        config_manager.set_api_key("huggingface", self.txt_hf.text())
        config_manager.set("huggingface_model", self.txt_hf_model.text().strip() or "briaai/RMBG-1.4")
        config_manager.set_api_key("custom", self.txt_custom_key.text())
        config_manager.set("custom_api_endpoint", self.txt_custom_url.text().strip())

        self.settings_changed.emit()
        QMessageBox.information(
            self,
            "ជោគជ័យ (Saved)",
            "✅ បានរក្សាទុកការកំណត់ AI Remove BG (Local & Online) រួចរាល់!",
        )
        self.accept()
