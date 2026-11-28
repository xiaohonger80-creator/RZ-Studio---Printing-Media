"""
Main Window for RZ Studio — Pro ID Photo & 8-Photo Card Print Utility.
Implements:
- Responsive layout with horizontal QSplitter adapting to all window and display sizes
- Ergonomic 44px top toolbar with quick view mode switchers, Direct Print (Ctrl+P), and Copy (Ctrl+C)
- Direct on-canvas mouse drag-to-position and mouse wheel zoom
- Full-window and canvas drag-and-drop support
- Instant background color replacement with cached segmentation
- Automated standard 4R 8-Photo Card print generator with guillotine cut lines
- High-precision A4 / A3 print sheet generation
"""

import os
import sys
from pathlib import Path
from typing import Optional, List, Dict, Any
from PIL import Image, ImageOps

from PyQt5.QtCore import Qt, QSize, QPointF, QTimer
from PyQt5.QtGui import QIcon, QKeySequence, QPixmap, QPainter
from PyQt5.QtWidgets import (
    QMainWindow,
    QWidget,
    QPushButton,
    QHBoxLayout,
    QVBoxLayout,
    QToolBar,
    QAction,
    QActionGroup,
    QStatusBar,
    QLabel,
    QFileDialog,
    QMessageBox,
    QShortcut,
    QSplitter,
    QApplication,
)
from PyQt5.QtPrintSupport import QPrinter, QPrintDialog, QPrintPreviewDialog

from rz_studio.core.presets import (
    tr,
    LANG_KM,
    LANG_EN,
    DPI_STANDARD,
    DPI_HIGH,
    ID_SIZES_MM,
)
from rz_studio.core.image_processor import ImageProcessor
from rz_studio.core.logo_generator import ensure_branding_assets
from rz_studio.core.config_manager import config_manager
from rz_studio.core.perf_profile import (
    get_active_perf_profile,
    set_active_perf_mode,
    next_perf_mode,
)
from rz_studio.core.worker import ImageProcessingWorker, AsyncBgCutWorker
from rz_studio.ui.split_canvas import SplitCanvas, pil_to_qpixmap
from rz_studio.ui.inspector_panel import InspectorPanel
from rz_studio.ui.api_dialog import ApiSettingsDialog
from rz_studio.ui.outfit_picker_dialog import OutfitCatalogDialog


class MainWindow(QMainWindow):
    """Main Application Window for RZ Studio."""

    def __init__(self):
        super().__init__()
        self.current_lang = LANG_KM

        # Core Engines & Adaptive Hardware Profile (Low / Balanced / High PCs)
        self.perf_profile = get_active_perf_profile()
        self.processor = ImageProcessor()
        self.worker: Optional[ImageProcessingWorker] = None
        self._bg_cut_req_id: int = 0
        self._bg_cut_workers: List[AsyncBgCutWorker] = []

        # Images & File State
        self.current_file_path: Optional[str] = None
        self.original_image: Optional[Image.Image] = None
        self.preview_source_img: Optional[Image.Image] = None
        self.aligned_preview_img: Optional[Image.Image] = None
        self.edited_image: Optional[Image.Image] = None
        self.card8_image: Optional[Image.Image] = None
        self.sheet_image: Optional[Image.Image] = None

        # 3-Stage Live Preview Cache (Retouch -> Color/BG -> Outfit = 60+ FPS dragging!)
        self._stage_retouched_img: Optional[Image.Image] = None
        self._stage_bg_cut_img: Optional[Image.Image] = None
        self._dirty_retouch: bool = True
        self._dirty_bg_stage: bool = True

        # Face Alignment Detection State
        self.detected_face_rect = None
        self.preview_face_rect = None
        self.aligned_face_rect = None
        self.detected_tilt_angle = 0.0

        # Parameters State
        self.param_zoom = 1.0
        self.param_x = 0.0
        self.param_y = 0.0
        self.param_tilt = 0.0
        self.param_rotation = 0
        self.param_bg_rgb = (26, 86, 219)  # Default Blue
        self.param_studio_lighting = True
        self.param_skin_smooth = 0.40
        self.param_blemish_removal = 0.50
        self.param_hair_refine = 0.30
        self.param_skin_brighten = 0.30
        self.param_eye_clarity = 0.25
        self.param_soft_makeup = 0.0
        self.param_rosy_boost = 0.0
        self.param_brightness = 0.0
        self.param_contrast = 0.0
        self.param_sharpness = 15.0
        self.param_is_child = False
        self.param_outfit_id = "original"
        self.param_custom_outfit_path = None
        self.param_outfit_x_offset = 0.0
        self.param_outfit_y_offset = 0.0
        self.param_outfit_scale = 1.0
        self.param_outfit_width_scale = 1.0
        self._outfit_dialog = None
        self.param_size_key = "card_8_3x4"
        self.param_a3_cols = 4
        self.param_dpi = DPI_STANDARD
        self.param_cut_lines = True
        self.param_white_border = True

        # Adaptive debounce timers tuned per Low/Balanced/High PC profile
        self._card8_dirty = True
        self._sheet_dirty = True
        self.live_preview_timer = QTimer(self)
        self.live_preview_timer.setSingleShot(True)
        self.live_preview_timer.setInterval(self.perf_profile.live_debounce_ms)
        self.live_preview_timer.timeout.connect(self._render_debounced_preview)

        # Alignment settling timer for fluid real-time framing
        self.align_debounce_timer = QTimer(self)
        self.align_debounce_timer.setSingleShot(True)
        self.align_debounce_timer.setInterval(self.perf_profile.align_debounce_ms)
        self.align_debounce_timer.timeout.connect(self._on_alignment_settled)

        # Undo / Redo History Stack
        self.undo_stack: List[Dict[str, Any]] = []
        self.redo_stack: List[Dict[str, Any]] = []

        self._init_window()
        self._init_toolbar()
        self._init_central_layout()
        self._init_statusbar()
        self._init_shortcuts()
        self._update_ui_strings()

    def _init_window(self):
        """Set window dimensions, title, RZ Studio icon, drag-drop, and minimum sizes."""
        self.setWindowTitle(tr("app_title", self.current_lang))
        branding = ensure_branding_assets()
        if branding["ico"].exists():
            self.setWindowIcon(QIcon(str(branding["ico"])))
        elif branding["mark"].exists():
            self.setWindowIcon(QIcon(str(branding["mark"])))
        self.resize(1260, 780)
        self.setMinimumSize(960, 560)
        self.setAcceptDrops(True)

    # =========================================================================
    # Top Action Toolbar (54px — accommodates RZ logo + name below)
    # =========================================================================
    def _init_toolbar(self):
        self.toolbar = QToolBar("MainToolbar", self)
        self.toolbar.setFixedHeight(54)
        self.toolbar.setMovable(False)
        self.addToolBar(Qt.TopToolBarArea, self.toolbar)

        # RZ Studio Vertical Brand Lockup (RZ emblem on top + "RZ STUDIO" name below)
        self.brand_widget = QWidget(self)
        brand_layout = QVBoxLayout(self.brand_widget)
        brand_layout.setContentsMargins(4, 1, 8, 1)
        brand_layout.setSpacing(1)
        brand_layout.setAlignment(Qt.AlignCenter)

        self.lbl_brand_logo = QLabel(self.brand_widget)
        self.lbl_brand_logo.setAlignment(Qt.AlignCenter)
        branding = ensure_branding_assets()
        if branding["mark"].exists():
            logo_pix = QPixmap(str(branding["mark"])).scaled(
                30, 30, Qt.KeepAspectRatio, Qt.SmoothTransformation
            )
            self.lbl_brand_logo.setPixmap(logo_pix)
        else:
            self.lbl_brand_logo.setText("RZ")

        self.lbl_brand = QLabel("RZ STUDIO", self.brand_widget)
        self.lbl_brand.setAlignment(Qt.AlignCenter)
        self.lbl_brand.setStyleSheet("""
            QLabel {
                font-family: "Kantumruy Pro", "Poppins", "Segoe UI", sans-serif;
                font-size: 9px;
                font-weight: 800;
                font-style: italic;
                letter-spacing: 1px;
                color: #38BDF8;
                padding: 0px;
                margin: 0px;
            }
        """)
        brand_layout.addWidget(self.lbl_brand_logo)
        brand_layout.addWidget(self.lbl_brand)
        self.toolbar.addWidget(self.brand_widget)
        self.toolbar.addSeparator()

        # Prominent Language Switcher Button (Always visible on all screen sizes)
        self.btn_tb_lang = QPushButton("🌐 ភាសាខ្មែរ (KM)" if self.current_lang == LANG_KM else "🌐 English (EN)", self)
        self.btn_tb_lang.setObjectName("BtnTbLang")
        self.btn_tb_lang.setCursor(Qt.PointingHandCursor)
        self.btn_tb_lang.setToolTip("ប្តូរភាសា / Switch Language (Khmer / English)")
        self.btn_tb_lang.clicked.connect(self.toggle_language)
        self.toolbar.addWidget(self.btn_tb_lang)
        self.toolbar.addSeparator()

        # Open Photo Action
        self.act_open = QAction(tr("open_photo", self.current_lang), self)
        self.act_open.setShortcut(QKeySequence("Ctrl+O"))
        self.act_open.triggered.connect(self.open_photo_dialog)
        self.toolbar.addAction(self.act_open)

        self.toolbar.addSeparator()

        # Undo / Redo Actions
        self.act_undo = QAction(tr("undo", self.current_lang), self)
        self.act_undo.setShortcut(QKeySequence("Ctrl+Z"))
        self.act_undo.setEnabled(False)
        self.act_undo.triggered.connect(self.perform_undo)
        self.toolbar.addAction(self.act_undo)

        self.act_redo = QAction(tr("redo", self.current_lang), self)
        self.act_redo.setShortcut(QKeySequence("Ctrl+Y"))
        self.act_redo.setEnabled(False)
        self.act_redo.triggered.connect(self.perform_redo)
        self.toolbar.addAction(self.act_redo)

        self.toolbar.addSeparator()

        # View Modes (Split Before/After | Single | 8-Photo Card 4R | Sheet)
        self.view_group = QActionGroup(self)
        self.act_view_split = QAction(tr("view_split", self.current_lang), self)
        self.act_view_split.setCheckable(True)
        self.act_view_split.setChecked(True)
        self.act_view_split.triggered.connect(lambda: self.canvas.set_view_mode(SplitCanvas.VIEW_SPLIT))

        self.act_view_single = QAction(tr("view_single", self.current_lang), self)
        self.act_view_single.setCheckable(True)
        self.act_view_single.triggered.connect(lambda: self.canvas.set_view_mode(SplitCanvas.VIEW_SINGLE))

        self.act_view_card8 = QAction(tr("view_card8", self.current_lang), self)
        self.act_view_card8.setCheckable(True)
        self.act_view_card8.triggered.connect(self._switch_to_card8_view)

        self.act_view_sheet = QAction(tr("view_sheet", self.current_lang), self)
        self.act_view_sheet.setCheckable(True)
        self.act_view_sheet.triggered.connect(self._switch_to_sheet_view)

        self.view_group.addAction(self.act_view_split)
        self.view_group.addAction(self.act_view_single)
        self.view_group.addAction(self.act_view_card8)
        self.view_group.addAction(self.act_view_sheet)

        self.toolbar.addAction(self.act_view_split)
        self.toolbar.addAction(self.act_view_single)
        self.toolbar.addAction(self.act_view_card8)
        self.toolbar.addAction(self.act_view_sheet)

        self.toolbar.addSeparator()

        # Direct Print (Ctrl+P) & Copy to Clipboard (Ctrl+C)
        self.act_print = QAction(tr("btn_print_direct", self.current_lang), self)
        self.act_print.setShortcut(QKeySequence("Ctrl+P"))
        self.act_print.triggered.connect(self.print_direct_dialog)
        self.toolbar.addAction(self.act_print)

        self.act_copy = QAction(tr("btn_copy_clipboard", self.current_lang), self)
        self.act_copy.setShortcut(QKeySequence("Ctrl+C"))
        self.act_copy.triggered.connect(self.copy_to_clipboard)
        self.toolbar.addAction(self.act_copy)

        self.toolbar.addSeparator()

        # Face Guide Overlay Toggle
        self.act_guide = QAction(tr("guide_overlay", self.current_lang), self)
        self.act_guide.setCheckable(True)
        self.act_guide.setChecked(True)
        self.act_guide.triggered.connect(self.toggle_guide_overlay)
        self.toolbar.addAction(self.act_guide)

        self.toolbar.addSeparator()

        # Attire Try-On Catalog & AI Engine buttons in Toolbar
        self.act_catalog = QAction("👔 សាកអាវពិត (Try On Outfits)", self)
        self.act_catalog.triggered.connect(self.open_outfit_catalog_dialog)
        self.toolbar.addAction(self.act_catalog)

        self.act_api = QAction("🤖 AI Remove BG (Local/Online)", self)
        self.act_api.triggered.connect(self.open_api_settings_dialog)
        self.toolbar.addAction(self.act_api)

        self.toolbar.addSeparator()

        # 1-Click Auto Enhance Button
        self.act_auto_enhance = QAction("⚡ Auto Enhance (Ctrl+E)", self)
        self.act_auto_enhance.setShortcut(QKeySequence("Ctrl+E"))
        self.act_auto_enhance.triggered.connect(self.perform_auto_enhance)
        self.toolbar.addAction(self.act_auto_enhance)

        # Spacer to push right-side items
        spacer = QWidget()
        spacer.setSizePolicy(
            spacer.sizePolicy().Expanding, spacer.sizePolicy().Preferred
        )
        self.toolbar.addWidget(spacer)

        # Quick Language Toggle Button (ខ្មែរ / EN)
        self.act_lang = QAction(tr("lang_toggle", self.current_lang), self)
        self.act_lang.triggered.connect(self.toggle_language)
        self.toolbar.addAction(self.act_lang)

        # Help / Support Dialog Button
        self.act_help = QAction(tr("help_support", self.current_lang), self)
        self.act_help.triggered.connect(self.show_help_dialog)
        self.toolbar.addAction(self.act_help)

    # =========================================================================
    # Central Layout with QSplitter (Fully Responsive)
    # =========================================================================
    def _init_central_layout(self):
        central_widget = QWidget(self)
        central_widget.setObjectName("CentralWidget")
        self.setCentralWidget(central_widget)

        layout = QHBoxLayout(central_widget)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(0)

        # Horizontal QSplitter enables flexible resizing for any screen
        self.splitter = QSplitter(Qt.Horizontal, central_widget)

        # Center Viewport Canvas
        self.canvas = SplitCanvas(self)
        self.canvas.photo_dropped.connect(self.load_photo_from_path)
        self.canvas.offset_dragged.connect(self._on_canvas_offset_dragged)
        self.splitter.addWidget(self.canvas)

        # Right Inspector Panel
        self.inspector = InspectorPanel(self)
        self._connect_inspector_signals()
        self.splitter.addWidget(self.inspector)

        # Proportions: Canvas gets priority, inspector fits Khmer Bold Italic cleanly with zero clipping
        self.splitter.setStretchFactor(0, 1)
        self.splitter.setStretchFactor(1, 0)
        self.splitter.setSizes([850, 396])
        self.splitter.setCollapsible(0, False)
        self.splitter.setCollapsible(1, False)

        layout.addWidget(self.splitter)

    def _connect_inspector_signals(self):
        """Connect signals from Inspector Panel to Main Window logic."""
        self.inspector.auto_align_requested.connect(self.perform_auto_face_detection)
        self.inspector.rotate_requested.connect(self._on_rotate_requested)
        self.inspector.align_changed.connect(self._on_align_changed)
        self.inspector.reset_align_requested.connect(self._on_reset_align)

        self.inspector.color_adjust_changed.connect(self._on_color_adjust_changed)
        self.inspector.auto_enhance_requested.connect(self.perform_auto_enhance)
        self.inspector.enhancement_changed.connect(self._on_enhancement_changed)
        self.inspector.mode_changed.connect(self._on_mode_changed)
        self.inspector.outfit_changed.connect(self._on_outfit_changed)
        self.inspector.retouch_changed.connect(self._on_retouch_changed)

        self.inspector.bg_color_changed.connect(self._on_bg_color_changed)
        self.inspector.generate_requested.connect(self.start_processing)
        self.inspector.cancel_requested.connect(self.cancel_processing)

        self.inspector.api_settings_requested.connect(self.open_api_settings_dialog)
        self.inspector.ai_engine_changed.connect(self._on_ai_engine_changed)
        self.inspector.recut_bg_requested.connect(self._on_recut_bg_requested)
        self.inspector.browse_catalog_requested.connect(self.open_outfit_catalog_dialog)
        self.inspector.outfit_tune_changed.connect(self._on_outfit_tune_changed)

        self.inspector.print_settings_changed.connect(self._on_print_settings_changed)
        self.inspector.studio_lighting_toggled.connect(self._on_studio_lighting_toggled)
        self.inspector.print_direct_requested.connect(self.print_direct_dialog)
        self.inspector.copy_clipboard_requested.connect(self.copy_to_clipboard)
        self.inspector.export_card8_requested.connect(self.export_card8_sheet)
        self.inspector.export_edited_requested.connect(self.export_edited_photo)
        self.inspector.export_comparison_requested.connect(self.export_comparison_card)
        self.inspector.export_a3_requested.connect(self.export_a3_sheet)
        self.inspector.lang_toggle_requested.connect(self.toggle_language)

    # =========================================================================
    # Status Bar
    # =========================================================================
    def _init_statusbar(self):
        self.statusbar = QStatusBar(self)
        self.statusbar.setFixedHeight(26)
        self.setStatusBar(self.statusbar)

        # Status text label
        self.lbl_status_msg = QLabel(tr("status_ready", self.current_lang), self)
        self.statusbar.addWidget(self.lbl_status_msg, 1)

        # Adaptive Performance Mode Pill (Clickable: Auto / Low-Spec / Balanced / High-Spec)
        self.btn_perf_mode = QPushButton(self.perf_profile.badge_text(self.current_lang), self)
        self.btn_perf_mode.setObjectName("BtnPerfMode")
        self.btn_perf_mode.setCursor(Qt.PointingHandCursor)
        self.btn_perf_mode.setToolTip(self.perf_profile.tooltip_text(self.current_lang))
        self.btn_perf_mode.clicked.connect(self._on_cycle_perf_mode)

        # Metrics Labels
        self.lbl_resolution = QLabel("0 x 0 px", self)
        self.lbl_dpi = QLabel("300 DPI", self)
        self.lbl_preset_summary = QLabel("4R 8-Photo | 3x4 cm | Adult", self)

        self.statusbar.addPermanentWidget(self.btn_perf_mode)
        self.statusbar.addPermanentWidget(self.lbl_resolution)
        self.statusbar.addPermanentWidget(self.lbl_dpi)
        self.statusbar.addPermanentWidget(self.lbl_preset_summary)

    def _on_cycle_perf_mode(self):
        """Cycle performance tier (Auto -> Low-Spec -> Balanced -> High-Spec) live."""
        next_mode = next_perf_mode(config_manager.performance_mode)
        config_manager.performance_mode = next_mode
        profile = set_active_perf_mode(next_mode)
        self._apply_perf_profile(profile)

        msg = (
            f"⚙️ បានប្ដូរម៉ូដដំណើរការ → {profile.badge_text(self.current_lang)} "
            f"({profile.ort_intra_threads} threads • {profile.preview_size[0]}x{profile.preview_size[1]}px)"
            if self.current_lang == LANG_KM
            else f"⚙️ Switched Performance Mode → {profile.badge_text(self.current_lang)} "
            f"({profile.ort_intra_threads} threads • {profile.preview_size[0]}x{profile.preview_size[1]}px)"
        )
        self.lbl_status_msg.setText(msg)

        # Re-align preview if preview resolution changed between Low (480x640) and Balanced/High (600x800)
        if self.original_image and self.aligned_preview_img:
            if self.aligned_preview_img.size != profile.preview_size:
                self._update_alignment_preview()
                self._start_async_bg_cut(reason="perf_mode")

    def _apply_perf_profile(self, profile):
        """Apply PerfProfile settings live across timers, ImageProcessor, and Local AI engine."""
        from rz_studio.core.ai_bg_engine import local_ai_engine

        self.perf_profile = profile
        self.live_preview_timer.setInterval(profile.live_debounce_ms)
        self.align_debounce_timer.setInterval(profile.align_debounce_ms)
        self.processor.apply_perf_profile(profile)
        local_ai_engine.apply_perf_profile(profile)
        if hasattr(self, "btn_perf_mode"):
            self.btn_perf_mode.setText(profile.badge_text(self.current_lang))
            self.btn_perf_mode.setToolTip(profile.tooltip_text(self.current_lang))

    def _invalidate_render_stages(self, retouch: bool = False, bg: bool = False):
        """Mark specific pipeline cache stages dirty so unchanged stages are skipped."""
        if retouch:
            self._dirty_retouch = True
            self._dirty_bg_stage = True
            self._stage_retouched_img = None
            self._stage_bg_cut_img = None
        elif bg:
            self._dirty_bg_stage = True
            self._stage_bg_cut_img = None

    def _start_async_bg_cut(self, reason: str = "load"):
        """Run AI background removal asynchronously off the GUI thread so UI NEVER freezes."""
        base_img = self.aligned_preview_img or self.original_image
        if not base_img:
            return

        self._bg_cut_req_id += 1
        req_id = self._bg_cut_req_id
        self.processor.invalidate_bg_cache()
        self._invalidate_render_stages(bg=True)

        cutting_msg = (
            "✂️ កំពុងកាត់ផ្ទៃខាងក្រោយដោយ AI..."
            if self.current_lang == LANG_KM
            else "✂️ Cutting background with AI..."
        )
        self.canvas.set_cutting_status(True, cutting_msg)
        self.lbl_status_msg.setText(cutting_msg)

        worker = AsyncBgCutWorker(
            req_id=req_id,
            processor=self.processor,
            base_image=base_img,
            face_rect=self.aligned_face_rect,
            latest_req_fn=lambda: self._bg_cut_req_id,
            parent=self,
        )
        worker.cut_finished.connect(self._on_async_bg_cut_finished)
        worker.cut_error.connect(self._on_async_bg_cut_error)
        worker.finished.connect(lambda w=worker: self._cleanup_bg_worker(w))
        self._bg_cut_workers.append(worker)
        worker.start()

    def _cleanup_bg_worker(self, worker: AsyncBgCutWorker):
        if worker in self._bg_cut_workers:
            self._bg_cut_workers.remove(worker)
        worker.deleteLater()

    def _on_async_bg_cut_finished(self, req_id: int, alpha, clean_fg, engine_info: str):
        """Apply freshly computed AI cutout matte on GUI thread if still the latest request."""
        if req_id != self._bg_cut_req_id:
            return
        self.canvas.set_cutting_status(False)

        self.processor.cached_alpha_mask = alpha
        self.processor.cached_clean_fg = clean_fg
        self.processor.last_bg_engine_info = engine_info
        self._invalidate_render_stages(bg=True)

        self._render_debounced_preview(fast_outfit=False)

        if self.current_file_path and self.original_image:
            w, h = self.original_image.size
            name = Path(self.current_file_path).name
            self.lbl_status_msg.setText(
                tr("status_loaded", self.current_lang, name=name, w=w, h=h)
                + f"  •  {engine_info}"
            )
        else:
            self.lbl_status_msg.setText(f"✅ {engine_info}")

    def _on_async_bg_cut_error(self, req_id: int, err_msg: str):
        if req_id != self._bg_cut_req_id:
            return
        self.canvas.set_cutting_status(False)
        self.lbl_status_msg.setText(f"⚠️ AI Cutout warning: {err_msg[:90]}")

    def closeEvent(self, event):
        """Ensure any running background workers finish cleanly before closing."""
        self._bg_cut_req_id += 1
        for w in list(self._bg_cut_workers):
            if w.isRunning():
                w.wait(1500)
        if self.worker and self.worker.isRunning():
            self.worker.cancel()
            self.worker.wait(1500)
        super().closeEvent(event)

    # =========================================================================
    # Keyboard Shortcuts
    # =========================================================================
    def _init_shortcuts(self):
        QShortcut(QKeySequence("Space"), self, self.toggle_guide_overlay)
        QShortcut(QKeySequence("Ctrl+S"), self, self.export_edited_photo)
        QShortcut(QKeySequence("Ctrl+P"), self, self.print_direct_dialog)
        QShortcut(QKeySequence("Ctrl+C"), self, self.copy_to_clipboard)
        QShortcut(QKeySequence("Ctrl+Shift+S"), self, self.export_card8_sheet)
        QShortcut(QKeySequence("Ctrl+E"), self, self.perform_auto_enhance)

    # =========================================================================
    # Direct Canvas Drag & Positioning
    # =========================================================================
    def _on_canvas_offset_dragged(self, dx: float, dy: float):
        """Directly adjust face offset X and Y when user drags on canvas."""
        if not self.original_image:
            return
        self.param_x = max(-0.5, min(0.5, self.param_x + dx * 2.5))
        self.param_y = max(-0.5, min(0.5, self.param_y + dy * 2.5))
        self._card8_dirty = True
        self._sheet_dirty = True

        # Reflect on inspector sliders without triggering duplicate loop
        self.inspector.slider_x.blockSignals(True)
        self.inspector.slider_y.blockSignals(True)
        self.inspector.slider_x.setValue(int(self.param_x * 100))
        self.inspector.slider_y.setValue(int(self.param_y * 100))
        self.inspector.slider_x.blockSignals(False)
        self.inspector.slider_y.blockSignals(False)

        self._update_alignment_preview()
        self.align_debounce_timer.start()

    def _on_rotate_requested(self, angle_step: int):
        """Rotate photo 90 degrees clockwise or counter-clockwise."""
        self._push_undo_state()
        self.param_rotation = (self.param_rotation + angle_step) % 360
        self.processor.invalidate_bg_cache()
        self._invalidate_render_stages(retouch=True)
        if self.original_image:
            self.perform_auto_face_detection()
            self._start_async_bg_cut(reason="rotate")

    # =========================================================================
    # Full Window Drag and Drop Support
    # =========================================================================
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                ext = urls[0].toLocalFile().lower()
                if ext.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dropEvent(self, event):
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.load_photo_from_path(path)
            event.acceptProposedAction()

    # =========================================================================
    # Photo Loading & Auto Detection
    # =========================================================================
    def open_photo_dialog(self):
        file_path, _ = QFileDialog.getOpenFileName(
            self,
            "Open Studio Portrait",
            "",
            "Image Files (*.jpg *.jpeg *.png *.webp);;All Files (*)",
        )
        if file_path:
            self.load_photo_from_path(file_path)

    def load_photo_from_path(self, path: str):
        try:
            raw_img = Image.open(path)
            pil_img = ImageOps.exif_transpose(raw_img).convert("RGBA")
            self.current_file_path = path
            self.original_image = pil_img
            # Create fast preview working copy (max 1200px) so 24MP camera/phone photos
            # load in <80ms and drag/zoom at 60 FPS even on 4GB low-spec laptops!
            max_src = 960 if self.perf_profile.effective_tier == "low" else 1280
            if max(pil_img.size) > max_src:
                p_copy = pil_img.copy()
                p_copy.thumbnail((max_src, max_src), Image.Resampling.BILINEAR)
                self.preview_source_img = p_copy
            else:
                self.preview_source_img = pil_img
            self.aligned_preview_img = None
            self.edited_image = None
            self.card8_image = None
            self.sheet_image = None
            self.param_rotation = 0
            self.processor.invalidate_bg_cache()
            self._invalidate_render_stages(retouch=True)

            # Reset sliders without triggering redundant intermediate signals
            self.param_zoom = 1.0
            self.param_x = 0.0
            self.param_y = 0.0
            self.param_tilt = 0.0
            for s, val in (
                (self.inspector.slider_zoom, 100),
                (self.inspector.slider_x, 0),
                (self.inspector.slider_y, 0),
                (self.inspector.slider_tilt, 0),
            ):
                s.blockSignals(True)
                s.setValue(val)
                s.blockSignals(False)

            # Update Canvas immediately (instant <50ms load feedback!)
            self.canvas.set_images(self.preview_source_img, None, preserve_view=False)

            # Auto-detect face & show aligned preview instantly
            self.perform_auto_face_detection()

            # Update Status Bar right away
            w, h = pil_img.size
            name = Path(path).name
            self.lbl_status_msg.setText(
                tr("status_loaded", self.current_lang, name=name, w=w, h=h)
            )
            self.lbl_resolution.setText(f"{w} x {h} px")
            self._update_preset_summary()

            # Launch non-blocking AI background removal on worker thread (zero UI freeze!)
            self._start_async_bg_cut(reason="load")

        except Exception as e:
            QMessageBox.critical(
                self, "Error Opening Image", f"Could not load photo:\n{e}"
            )

    def perform_auto_face_detection(self):
        """Run fast Haar cascade on preview copy to auto-center head and straighten tilt."""
        if not self.original_image:
            return

        import numpy as np
        import cv2

        src_prev = self.preview_source_img or self.original_image
        if self.param_rotation != 0:
            src_prev = src_prev.rotate(self.param_rotation, expand=True, resample=Image.Resampling.BICUBIC)

        cv_bgr = cv2.cvtColor(np.array(src_prev.convert("RGB")), cv2.COLOR_RGB2BGR)
        prev_rect, tilt_angle = self.processor.detect_face_and_angle(cv_bgr)

        self.preview_face_rect = prev_rect
        self.detected_tilt_angle = tilt_angle

        # Map face_rect back to full-res original_image coordinates for high-DPI export
        if prev_rect is not None and self.preview_source_img is not None:
            orig_ref = self.original_image
            if self.param_rotation != 0:
                orig_ref = orig_ref.rotate(self.param_rotation, expand=True, resample=Image.Resampling.NEAREST)
            sx = orig_ref.width / float(max(1, src_prev.width))
            sy = orig_ref.height / float(max(1, src_prev.height))
            self.detected_face_rect = (
                int(round(prev_rect[0] * sx)),
                int(round(prev_rect[1] * sy)),
                int(round(prev_rect[2] * sx)),
                int(round(prev_rect[3] * sy)),
            )
        else:
            self.detected_face_rect = prev_rect

        if abs(tilt_angle) > 0.5:
            self.param_tilt = -round(tilt_angle, 1)
            self.inspector.slider_tilt.blockSignals(True)
            self.inspector.slider_tilt.setValue(int(self.param_tilt))
            self.inspector.slider_tilt.blockSignals(False)

        self._update_alignment_preview()

    def _update_alignment_preview(self):
        """Generate fast preview with current crop framing & adaptive preview resolution."""
        if not self.original_image:
            return

        src_prev = self.preview_source_img or self.original_image
        self.aligned_preview_img = self.processor.straighten_and_align_face(
            pil_img=src_prev,
            face_rect=self.preview_face_rect,
            tilt_angle=self.detected_tilt_angle,
            manual_zoom=self.param_zoom,
            manual_x=self.param_x,
            manual_y=self.param_y,
            manual_tilt=self.param_tilt,
            rotation_degrees=self.param_rotation,
            target_size=self.perf_profile.preview_size,
        )
        self.aligned_face_rect = self.processor.last_aligned_face_rect
        self._invalidate_render_stages(retouch=True)

        # Real-time fluid visual feedback during framing & alignment
        self.canvas.set_images(src_prev, self.aligned_preview_img)

    def _on_alignment_settled(self):
        """When framing adjustments pause, asynchronously re-cut clean background on new framing."""
        if not self.original_image or not self.aligned_preview_img:
            return
        self._start_async_bg_cut(reason="align")

    # =========================================================================
    # Undo / Redo
    # =========================================================================
    def _push_undo_state(self):
        state = {
            "zoom": self.param_zoom,
            "x": self.param_x,
            "y": self.param_y,
            "tilt": self.param_tilt,
            "rotation": self.param_rotation,
            "bg_rgb": self.param_bg_rgb,
            "skin_smooth": self.param_skin_smooth,
            "blemish_removal": self.param_blemish_removal,
            "hair_refine": self.param_hair_refine,
            "brighten": self.param_skin_brighten,
            "eye_clarity": self.param_eye_clarity,
            "makeup": self.param_soft_makeup,
            "rosy": self.param_rosy_boost,
            "brightness": self.param_brightness,
            "contrast": self.param_contrast,
            "sharpness": self.param_sharpness,
            "is_child": self.param_is_child,
            "outfit_id": self.param_outfit_id,
        }
        self.undo_stack.append(state)
        self.redo_stack.clear()
        self.act_undo.setEnabled(True)
        self.act_redo.setEnabled(False)

    def perform_undo(self):
        if not self.undo_stack:
            return
        state = self.undo_stack.pop()
        self.redo_stack.append({
            "zoom": self.param_zoom,
            "x": self.param_x,
            "y": self.param_y,
            "tilt": self.param_tilt,
            "rotation": self.param_rotation,
            "bg_rgb": self.param_bg_rgb,
            "skin_smooth": self.param_skin_smooth,
            "blemish_removal": self.param_blemish_removal,
            "hair_refine": self.param_hair_refine,
            "brighten": self.param_skin_brighten,
            "eye_clarity": self.param_eye_clarity,
            "makeup": self.param_soft_makeup,
            "rosy": self.param_rosy_boost,
            "brightness": self.param_brightness,
            "contrast": self.param_contrast,
            "sharpness": self.param_sharpness,
            "is_child": self.param_is_child,
            "outfit_id": self.param_outfit_id,
        })
        self._apply_state(state)
        self.act_undo.setEnabled(len(self.undo_stack) > 0)
        self.act_redo.setEnabled(True)

    def perform_redo(self):
        if not self.redo_stack:
            return
        state = self.redo_stack.pop()
        self.undo_stack.append({
            "zoom": self.param_zoom,
            "x": self.param_x,
            "y": self.param_y,
            "tilt": self.param_tilt,
            "rotation": self.param_rotation,
            "bg_rgb": self.param_bg_rgb,
            "skin_smooth": self.param_skin_smooth,
            "blemish_removal": self.param_blemish_removal,
            "hair_refine": self.param_hair_refine,
            "brighten": self.param_skin_brighten,
            "eye_clarity": self.param_eye_clarity,
            "makeup": self.param_soft_makeup,
            "rosy": self.param_rosy_boost,
            "brightness": self.param_brightness,
            "contrast": self.param_contrast,
            "sharpness": self.param_sharpness,
            "is_child": self.param_is_child,
            "outfit_id": self.param_outfit_id,
        })
        self._apply_state(state)
        self.act_undo.setEnabled(True)
        self.act_redo.setEnabled(len(self.redo_stack) > 0)

    def _apply_state(self, state: Dict[str, Any]):
        self.param_zoom = state["zoom"]
        self.param_x = state["x"]
        self.param_y = state["y"]
        self.param_tilt = state["tilt"]
        self.param_rotation = state.get("rotation", 0)
        self.param_bg_rgb = state["bg_rgb"]
        self.param_skin_smooth = state.get("skin_smooth", 0.40)
        self.param_blemish_removal = state.get("blemish_removal", 0.50)
        self.param_hair_refine = state.get("hair_refine", 0.30)
        self.param_skin_brighten = state["brighten"]
        self.param_eye_clarity = state.get("eye_clarity", 0.25)
        self.param_soft_makeup = state["makeup"]
        self.param_rosy_boost = state["rosy"]
        self.param_brightness = state.get("brightness", 0.0)
        self.param_contrast = state.get("contrast", 0.0)
        self.param_sharpness = state.get("sharpness", 15.0)
        self.param_is_child = state["is_child"]
        self.param_outfit_id = state["outfit_id"]

        for s, val in (
            (self.inspector.slider_zoom, int(self.param_zoom * 100)),
            (self.inspector.slider_x, int(self.param_x * 100)),
            (self.inspector.slider_y, int(self.param_y * 100)),
            (self.inspector.slider_tilt, int(self.param_tilt)),
        ):
            s.blockSignals(True)
            s.setValue(val)
            s.blockSignals(False)
        self.inspector.set_enhancement_values(
            self.param_skin_smooth,
            self.param_blemish_removal,
            self.param_hair_refine,
            self.param_skin_brighten,
            self.param_eye_clarity,
        )
        self._update_alignment_preview()
        self._start_async_bg_cut(reason="undo_redo")

    # =========================================================================
    # Inspector Controls Handlers
    # =========================================================================
    def _on_align_changed(self, zoom: float, x: float, y: float, tilt: float):
        self.param_zoom = zoom
        self.param_x = x
        self.param_y = y
        self.param_tilt = tilt
        self._card8_dirty = True
        self._sheet_dirty = True
        self._update_alignment_preview()
        self.align_debounce_timer.start()

    def _on_reset_align(self):
        self._push_undo_state()
        self.param_zoom = 1.0
        self.param_x = 0.0
        self.param_y = 0.0
        self.param_tilt = 0.0
        self.param_rotation = 0
        self.processor.invalidate_bg_cache()
        self._invalidate_render_stages(retouch=True)
        self.perform_auto_face_detection()
        self._start_async_bg_cut(reason="reset_align")

    def perform_auto_enhance(self):
        """1-Click Intelligent Automatic Face Beautification & Enhancement."""
        if not self.original_image:
            QMessageBox.information(self, "No Photo", "Please load a photo first to auto-enhance.")
            return

        self._push_undo_state()
        self.lbl_status_msg.setText("Applying 1-Click Auto Enhancement (Smoothing skin, removing blemishes, refining hair)...")
        QApplication.processEvents()

        base_img = self.aligned_preview_img or self.original_image
        enhanced_img, optimal_params = self.processor.auto_enhance(base_img, face_rect=self.aligned_face_rect)

        # Update state variables
        self.param_skin_smooth = optimal_params["skin_smooth"]
        self.param_blemish_removal = optimal_params["blemish_removal"]
        self.param_hair_refine = optimal_params["hair_refine"]
        self.param_skin_brighten = optimal_params["skin_brighten"]
        self.param_eye_clarity = optimal_params["eye_clarity"]
        self.param_brightness = optimal_params["brightness"]
        self.param_contrast = optimal_params["contrast"]
        self.param_sharpness = optimal_params["sharpness"]

        # Reflect on sliders without triggering duplicate preview renders
        self.inspector.set_enhancement_values(
            self.param_skin_smooth,
            self.param_blemish_removal,
            self.param_hair_refine,
            self.param_skin_brighten,
            self.param_eye_clarity,
        )
        for s, val in (
            (self.inspector.slider_brightness, int(self.param_brightness)),
            (self.inspector.slider_contrast, int(self.param_contrast)),
            (self.inspector.slider_sharpness, int(self.param_sharpness)),
        ):
            s.blockSignals(True)
            s.setValue(val)
            s.blockSignals(False)

        self._invalidate_render_stages(retouch=True)
        self._render_debounced_preview(fast_outfit=False)
        self._card8_dirty = True
        self._sheet_dirty = True
        if self.canvas.view_mode == SplitCanvas.VIEW_CARD8:
            self._generate_card8_preview()
            self._card8_dirty = False
        self.lbl_status_msg.setText("✨ Auto Enhancement complete! Smooth skin, blemishes removed & hair refined.")

    def _render_debounced_preview(self, fast_outfit: bool = True):
        """
        3-Stage Cached Live Preview Pipeline (60+ FPS on High-Spec, buttery smooth on Low-Spec):
          - Stage 1 (Retouch): Skipped when dragging Color, BG, or Outfit sliders!
          - Stage 2 (Color + BG Swap): Skipped when dragging Outfit X/Y/Scale/Width or switching outfits!
          - Stage 3 (Outfit Try-On): Uses LRU-cached PNGs + fast resample (<8ms per frame!).
        """
        try:
            base_img = self.aligned_preview_img or self.original_image
            if not base_img:
                return

            # Stage 1: Retouching (only re-runs if retouch parameters or alignment changed)
            if self._dirty_retouch or self._stage_retouched_img is None:
                self._stage_retouched_img = self.processor.apply_retouching(
                    base_img,
                    face_rect=self.aligned_face_rect,
                    skin_smooth=self.param_skin_smooth,
                    blemish_removal=self.param_blemish_removal,
                    hair_refine=self.param_hair_refine,
                    skin_brighten=self.param_skin_brighten,
                    eye_clarity=self.param_eye_clarity,
                    soft_makeup=self.param_soft_makeup,
                    rosy_boost=self.param_rosy_boost,
                    is_child_mode=self.param_is_child,
                )
                self._dirty_retouch = False
                self._dirty_bg_stage = True

            # Stage 2: Printer Color Adjust + Cached-Mask Studio Background Swap
            if self._dirty_bg_stage or self._stage_bg_cut_img is None:
                adjusted = self.processor.apply_printer_adjustments(
                    self._stage_retouched_img,
                    brightness=self.param_brightness,
                    contrast=self.param_contrast,
                    sharpness=self.param_sharpness,
                )
                has_matching_mask = (
                    self.processor.cached_alpha_mask is not None
                    and self.processor.cached_alpha_mask.shape == (adjusted.height, adjusted.width)
                )
                if has_matching_mask:
                    self._stage_bg_cut_img = self.processor.replace_background(
                        adjusted,
                        self.param_bg_rgb,
                        face_rect=self.aligned_face_rect,
                        reuse_cached_mask=True,
                        studio_lighting=self.param_studio_lighting,
                    )
                else:
                    # Keep sliders 60 FPS responsive even while async AI cutout is still finishing
                    self._stage_bg_cut_img = adjusted
                self._dirty_bg_stage = False

            # Stage 3: Live Real-Outfit Try-On Compositing (<8ms!)
            if self.param_outfit_id != "original" or self.param_custom_outfit_path:
                self.edited_image = self.processor.composite_outfit(
                    self._stage_bg_cut_img,
                    self.param_outfit_id,
                    self.param_custom_outfit_path,
                    offset_x=self.param_outfit_x_offset,
                    offset_y=self.param_outfit_y_offset,
                    scale=self.param_outfit_scale,
                    width_scale=self.param_outfit_width_scale,
                    face_rect=self.aligned_face_rect,
                    fast_preview=fast_outfit and self.perf_profile.fast_drag_resample,
                )
            else:
                self.edited_image = self._stage_bg_cut_img

            self.canvas.set_images(self.preview_source_img or self.original_image, self.edited_image)

            # Only regenerate heavy 8-card layout if currently viewing it
            if self.canvas.view_mode == SplitCanvas.VIEW_CARD8:
                self._generate_card8_preview()
                self._card8_dirty = False
            else:
                self._card8_dirty = True
                self._sheet_dirty = True
        except Exception as e:
            import traceback
            print(f"[MainWindow] Live preview error: {e}")
            traceback.print_exc()

    def _on_enhancement_changed(self, smooth: float, blemish: float, hair: float, brighten: float, eye: float):
        """Adaptive debounced live retouch feedback."""
        self.param_skin_smooth = smooth
        self.param_blemish_removal = blemish
        self.param_hair_refine = hair
        self.param_skin_brighten = brighten
        self.param_eye_clarity = eye
        self._dirty_retouch = True
        self._card8_dirty = True
        self._sheet_dirty = True
        self.live_preview_timer.start()

    def _on_color_adjust_changed(self, brightness: float, contrast: float, sharpness: float):
        """Instant color adjust — skips Stage 1 retouching completely!"""
        self.param_brightness = brightness
        self.param_contrast = contrast
        self.param_sharpness = sharpness
        self._dirty_bg_stage = True
        self._card8_dirty = True
        self._sheet_dirty = True
        self.live_preview_timer.start()

    def _on_mode_changed(self, is_child: bool):
        self.param_is_child = is_child
        self._dirty_retouch = True
        self._update_preset_summary()
        if self.original_image:
            self.live_preview_timer.start()

    def _on_outfit_changed(self, outfit_id: str, custom_path: str):
        """Instant live try-on (<8ms) — reuses cached Retouch + BG stages!"""
        self._push_undo_state()
        self.param_outfit_id = outfit_id
        self.param_custom_outfit_path = custom_path or None
        self._card8_dirty = True
        self._sheet_dirty = True
        self._update_preset_summary()
        self._reapply_outfit_composite()

    def _on_retouch_changed(self, brighten: float, makeup: float, rosy: float):
        self.param_skin_brighten = brighten
        self.param_soft_makeup = makeup
        self.param_rosy_boost = rosy
        self._dirty_retouch = True
        if self.original_image:
            self.live_preview_timer.start()

    def _on_bg_color_changed(self, rgb):
        """Instant background swap (<12ms) while preserving all retouching & outfits."""
        self._push_undo_state()
        self.param_bg_rgb = rgb
        self._update_preset_summary()
        self._card8_dirty = True
        self._sheet_dirty = True
        self._dirty_bg_stage = True

        if self.aligned_preview_img or self.original_image:
            self._render_debounced_preview(fast_outfit=True)

    def _on_studio_lighting_toggled(self, enabled: bool):
        """Toggle soft studio radial lighting behind portrait."""
        self.param_studio_lighting = enabled
        self._dirty_bg_stage = True
        if self.aligned_preview_img or self.edited_image:
            self._render_debounced_preview(fast_outfit=True)

    def open_api_settings_dialog(self):
        """Open Local & Online AI Background Removal Settings & Model Fetcher dialog."""
        dlg = ApiSettingsDialog(self)
        dlg.settings_changed.connect(self._on_ai_settings_saved)
        dlg.exec_()

    def _on_ai_settings_saved(self):
        """Sync UI engine selector and re-cut current portrait with newly selected AI engine."""
        self.inspector.sync_ai_engine_selector()
        self._on_recut_bg_requested()

    def _on_ai_engine_changed(self, provider: str, local_model: str):
        """Asynchronously re-cut active photo when user switches Local/Online AI engine."""
        self.lbl_status_msg.setText(f"🤖 Switching AI Remove BG engine → {provider} ({local_model})...")
        self._on_recut_bg_requested()

    def _on_recut_bg_requested(self):
        """Force fresh non-blocking AI background removal on current photo."""
        if not self.original_image:
            return
        self._push_undo_state()
        self._start_async_bg_cut(reason="recut")

    def open_outfit_catalog_dialog(self):
        """Open Live Real-Outfit Try-On Gallery (updates portrait live as you click outfits!)."""
        if self._outfit_dialog is not None:
            try:
                self._outfit_dialog.close()
            except Exception:
                pass
        dlg = OutfitCatalogDialog(current_outfit_id=self.param_outfit_id, parent=self)
        dlg.outfit_preview_requested.connect(self._on_catalog_outfit_preview)
        dlg.outfit_selected.connect(self._on_catalog_outfit_selected)
        self._outfit_dialog = dlg
        dlg.show()
        dlg.raise_()

    def _on_catalog_outfit_preview(self, outfit_id: str, outfit_path: str, title: str):
        """Live try-on handler when clicking any outfit inside the Try-On Gallery."""
        self.param_outfit_id = outfit_id
        self.param_custom_outfit_path = outfit_path or None
        self.inspector.selected_outfit_id = outfit_id
        self.inspector.custom_outfit_path = outfit_path or None
        self.inspector._update_inline_outfit_highlights()
        if hasattr(self.inspector, "lbl_active_outfit"):
            self.inspector.lbl_active_outfit.setText(
                f"👔 កំពុងសាក: {title}" if outfit_id != "original" else "កំពុងប្រើ: អាវដើម (Original)"
            )
        self._card8_dirty = True
        self._sheet_dirty = True
        self._update_preset_summary()
        self.lbl_status_msg.setText(f"👔 Live Try-On: {title}")
        self._reapply_outfit_composite()

    def _on_catalog_outfit_selected(self, outfit_path: str, title: str):
        """Confirm outfit selected from Try-On Gallery."""
        self._push_undo_state()
        if outfit_path:
            self.param_custom_outfit_path = outfit_path
        self._update_preset_summary()
        self.lbl_status_msg.setText(f"✅ បានជ្រើសអាវ: {title}")
        self._reapply_outfit_composite()

    def _on_outfit_tune_changed(self, x_offset: float, y_offset: float, scale: float, width_scale: float):
        """Fine-tune attire X/Y positioning and sizing smoothly with debounce."""
        self.param_outfit_x_offset = x_offset
        self.param_outfit_y_offset = y_offset
        self.param_outfit_scale = scale
        self.param_outfit_width_scale = width_scale
        self._card8_dirty = True
        self._sheet_dirty = True
        if self.param_outfit_id != "original" or self.param_custom_outfit_path:
            self.live_preview_timer.start()

    def _reapply_outfit_composite(self):
        """Instant Stage-3 outfit composite reusing cached Retouch + BG stages (<8ms)."""
        if not (self.aligned_preview_img or self.original_image):
            return
        self._render_debounced_preview(fast_outfit=True)

    def _on_print_settings_changed(self, size_key: str, cols: int, dpi: int, cut_lines: bool, white_border: bool):
        self.param_size_key = size_key
        self.param_a3_cols = cols
        self.param_dpi = dpi
        self.param_cut_lines = cut_lines
        self.param_white_border = white_border
        self.lbl_dpi.setText(f"{dpi} DPI")
        self._update_preset_summary()

        if self.edited_image or self.aligned_preview_img:
            self._generate_card8_preview()
            self._generate_sheet_preview()

    def _update_preset_summary(self):
        mode_str = "Child" if self.param_is_child else "Adult"
        bg_str = "Blue" if self.param_bg_rgb == (26, 86, 219) else "Custom"
        self.lbl_preset_summary.setText(
            f"{self.param_size_key.upper()} | {mode_str} | {bg_str}"
        )

    # =========================================================================
    # Background Pipeline Execution
    # =========================================================================
    def start_processing(self):
        if not self.original_image:
            QMessageBox.information(
                self, "No Photo Loaded", tr("status_ready", self.current_lang)
            )
            return

        self._push_undo_state()
        self.inspector.set_processing_state(True)
        self.lbl_status_msg.setText(tr("status_processing", self.current_lang, pct=0))

        self.worker = ImageProcessingWorker(
            processor=self.processor,
            original_image=self.original_image,
            face_rect=self.detected_face_rect,
            tilt_angle=self.detected_tilt_angle,
            manual_zoom=self.param_zoom,
            manual_x=self.param_x,
            manual_y=self.param_y,
            manual_tilt=self.param_tilt,
            rotation_degrees=self.param_rotation,
            bg_color_rgb=self.param_bg_rgb,
            studio_lighting=self.param_studio_lighting,
            skin_smooth=self.param_skin_smooth,
            blemish_removal=self.param_blemish_removal,
            hair_refine=self.param_hair_refine,
            skin_brighten=self.param_skin_brighten,
            eye_clarity=self.param_eye_clarity,
            soft_makeup=self.param_soft_makeup,
            rosy_boost=self.param_rosy_boost,
            brightness=self.param_brightness,
            contrast=self.param_contrast,
            sharpness=self.param_sharpness,
            is_child_mode=self.param_is_child,
            outfit_id=self.param_outfit_id,
            custom_outfit_path=self.param_custom_outfit_path,
            outfit_x_offset=self.param_outfit_x_offset,
            outfit_y_offset=self.param_outfit_y_offset,
            outfit_scale=self.param_outfit_scale,
            outfit_width_scale=self.param_outfit_width_scale,
        )

        self.worker.progress_changed.connect(self._on_worker_progress)
        self.worker.status_changed.connect(self._on_worker_status)
        self.worker.processing_finished.connect(self._on_worker_finished)
        self.worker.processing_error.connect(self._on_worker_error)
        self.worker.cancelled.connect(self._on_worker_cancelled)

        self.worker.start()

    def cancel_processing(self):
        if self.worker and self.worker.isRunning():
            self.worker.cancel()

    def _on_worker_progress(self, pct: int):
        self.inspector.update_progress(pct)
        self.lbl_status_msg.setText(tr("status_processing", self.current_lang, pct=pct))

    def _on_worker_status(self, msg: str):
        self.inspector.lbl_progress_status.setText(msg)

    def _on_worker_finished(self, result_img: Image.Image):
        self.edited_image = result_img
        self.inspector.set_processing_state(False)
        self.lbl_status_msg.setText(tr("status_completed", self.current_lang))

        self.canvas.set_images(self.original_image, self.edited_image)

        # Generate 8-Photo Card and Sheet
        self._generate_card8_preview()
        self._generate_sheet_preview()

    def _on_worker_error(self, err_msg: str):
        self.inspector.set_processing_state(False)
        QMessageBox.critical(self, "Processing Error", f"An error occurred:\n{err_msg}")

    def _on_worker_cancelled(self):
        self.inspector.set_processing_state(False)
        self.lbl_status_msg.setText(tr("status_cancelled", self.current_lang))

    # =========================================================================
    # 4R 8-Photo Card & Sheet Layout Previews
    # =========================================================================
    def _generate_card8_preview(self, target_photo: Optional[Image.Image] = None):
        """Generate standard 4R Photo Card (Auto 8-Photo 2x4 layout or selected card format)."""
        photo = target_photo or self.edited_image or self.aligned_preview_img
        if not photo:
            return

        self.card8_image = self.processor.generate_card_8_photos(
            id_photo=photo,
            id_size_key=self.param_size_key,
            dpi=self.param_dpi,
            show_cut_lines=self.param_cut_lines,
            white_border=self.param_white_border,
        )
        self.canvas.set_card8_image(self.card8_image)

    def _generate_sheet_preview(self):
        """Generate A3 or A4 Multi-Up sheet layout."""
        photo = self.edited_image or self.aligned_preview_img
        if not photo:
            return

        if self.param_size_key == "a4_grid":
            self.sheet_image = self.processor.generate_a4_print_sheet(
                id_photo=photo,
                id_size_key="3x4",
                dpi=self.param_dpi,
            )
        else:
            self.sheet_image = self.processor.generate_a3_print_sheet(
                id_photo=photo,
                id_size_key="4x6" if "4x6" in self.param_size_key else "3x4",
                columns=self.param_a3_cols,
                dpi=self.param_dpi,
            )
        self.canvas.set_sheet_image(self.sheet_image)

    def _switch_to_card8_view(self):
        if self._card8_dirty or not self.card8_image:
            self._generate_card8_preview()
            self._card8_dirty = False
        self.canvas.set_view_mode(SplitCanvas.VIEW_CARD8)

    def _switch_to_sheet_view(self):
        if self._sheet_dirty or not self.sheet_image:
            self._generate_sheet_preview()
            self._sheet_dirty = False
        self.canvas.set_view_mode(SplitCanvas.VIEW_SHEET)

    # =========================================================================
    # Direct Printing (Ctrl+P) & Clipboard (Ctrl+C)
    # =========================================================================
    def print_direct_dialog(self):
        """Open interactive print preview dialog allowing user to preview and print without Windows dialog errors."""
        if self._card8_dirty or not self.card8_image:
            self._generate_card8_preview()
            self._card8_dirty = False
        if self._sheet_dirty or not self.sheet_image:
            self._generate_sheet_preview()
            self._sheet_dirty = False

        target_img = self.card8_image if self.canvas.view_mode == SplitCanvas.VIEW_CARD8 else (
            self.sheet_image if self.canvas.view_mode == SplitCanvas.VIEW_SHEET else (
                self.card8_image or self.edited_image or self.aligned_preview_img
            )
        )
        if not target_img:
            QMessageBox.information(self, "Notice", "Please load or edit a photo before printing.")
            return

        printer = QPrinter(QPrinter.HighResolution)
        # 4R Card standard is landscape; Single portrait is portrait
        if self.canvas.view_mode == SplitCanvas.VIEW_CARD8 or (self.card8_image and self.canvas.view_mode != SplitCanvas.VIEW_SHEET):
            printer.setOrientation(QPrinter.Landscape)
        else:
            printer.setOrientation(QPrinter.Portrait)

        preview_dlg = QPrintPreviewDialog(printer, self)
        preview_dlg.setWindowTitle(f"RZ Studio — {tr('btn_print_direct', self.current_lang)} (Print Preview)")
        preview_dlg.resize(1020, 780)
        preview_dlg.paintRequested.connect(self._render_print_preview_page)
        preview_dlg.exec_()

    def _render_print_preview_page(self, printer: QPrinter):
        """Render target sheet or photo onto QPrinter page with high resolution."""
        target_img = self.card8_image if self.canvas.view_mode == SplitCanvas.VIEW_CARD8 else (
            self.sheet_image if self.canvas.view_mode == SplitCanvas.VIEW_SHEET else (
                self.card8_image or self.edited_image or self.aligned_preview_img
            )
        )
        if not target_img:
            return

        painter = QPainter(printer)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        rect = printer.pageRect()
        qpix = pil_to_qpixmap(target_img)
        scaled_pix = qpix.scaled(rect.size(), Qt.KeepAspectRatio, Qt.SmoothTransformation)
        x = rect.x() + (rect.width() - scaled_pix.width()) // 2
        y = rect.y() + (rect.height() - scaled_pix.height()) // 2
        painter.drawPixmap(x, y, scaled_pix)
        painter.end()
        self.lbl_status_msg.setText("Ready to print / Preview rendered.")

    def copy_to_clipboard(self):
        """Copy active photo or 8-photo card directly to Windows clipboard."""
        if self.canvas.view_mode == SplitCanvas.VIEW_CARD8 and (self._card8_dirty or not self.card8_image):
            self._generate_card8_preview()
            self._card8_dirty = False

        target_img = self.card8_image if self.canvas.view_mode == SplitCanvas.VIEW_CARD8 else (
            self.edited_image or self.aligned_preview_img
        )
        if not target_img:
            QMessageBox.information(self, "Notice", "No image to copy.")
            return

        qpix = pil_to_qpixmap(target_img)
        QApplication.clipboard().setPixmap(qpix)
        self.lbl_status_msg.setText(tr("status_copied", self.current_lang))
        QMessageBox.information(
            self,
            "Copied to Clipboard",
            "Photo copied! You can now paste directly into Photoshop, Word, or printer software (Ctrl+V).",
        )

    # =========================================================================
    # Export File Handlers
    # =========================================================================
    def export_card8_sheet(self):
        """Save high-precision 4R 8-Photo Card to disk."""
        if self._card8_dirty or not self.card8_image:
            self._generate_card8_preview()
            self._card8_dirty = False
        if not self.card8_image:
            QMessageBox.information(self, "Notice", "No photo card to export.")
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save 4R 8-Photo Card",
            f"rz_studio_4r_card_{self.param_dpi}dpi.png",
            "PNG High-Res Image (*.png);;JPEG Image (*.jpg);;PDF Document (*.pdf)",
        )
        if save_path:
            self.card8_image.save(save_path, dpi=(self.param_dpi, self.param_dpi))
            self.lbl_status_msg.setText(tr("status_exported", self.current_lang, path=save_path))
            QMessageBox.information(self, "Success", f"8-Photo card saved successfully:\n{save_path}")

    def export_edited_photo(self):
        target_img = self.edited_image or self.aligned_preview_img
        if not target_img:
            QMessageBox.information(self, "Notice", "No image to export.")
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Edited ID Photo",
            "id_photo_edited.png",
            "PNG Image (*.png);;JPEG Image (*.jpg *.jpeg)",
        )
        if save_path:
            target_img.save(save_path, dpi=(self.param_dpi, self.param_dpi))
            self.lbl_status_msg.setText(tr("status_exported", self.current_lang, path=save_path))
            QMessageBox.information(self, "Success", f"Saved successfully:\n{save_path}")

    def export_comparison_card(self):
        if not self.original_image or not (self.edited_image or self.aligned_preview_img):
            QMessageBox.information(
                self, "Notice", "Please generate an edited photo before creating comparison card."
            )
            return

        target_edit = self.edited_image or self.aligned_preview_img
        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Before/After Comparison Card",
            "id_comparison_card.png",
            "PNG Image (*.png);;JPEG Image (*.jpg)",
        )
        if save_path:
            card = self.processor.create_comparison_card(
                self.original_image, target_edit
            )
            card.save(save_path)
            self.lbl_status_msg.setText(tr("status_exported", self.current_lang, path=save_path))
            QMessageBox.information(self, "Success", f"Comparison card saved:\n{save_path}")

    def export_a3_sheet(self):
        if not self.sheet_image:
            self._generate_sheet_preview()
        if not self.sheet_image:
            QMessageBox.information(self, "Notice", "Please load a photo first.")
            return

        save_path, _ = QFileDialog.getSaveFileName(
            self,
            "Save Print Sheet",
            f"rz_studio_sheet_{self.param_size_key}_{self.param_dpi}dpi.png",
            "PNG High-Res Image (*.png);;TIFF Image (*.tif *.tiff);;PDF Document (*.pdf)",
        )
        if save_path:
            self.sheet_image.save(save_path, dpi=(self.param_dpi, self.param_dpi))
            self.lbl_status_msg.setText(tr("status_exported", self.current_lang, path=save_path))
            QMessageBox.information(self, "Success", f"Print sheet saved:\n{save_path}")

    # =========================================================================
    # Toggles & Helpers
    # =========================================================================
    def toggle_guide_overlay(self):
        self.canvas.toggle_guide_overlay()
        self.act_guide.setChecked(self.canvas.show_guide_overlay)

    def toggle_language(self):
        self.current_lang = LANG_EN if self.current_lang == LANG_KM else LANG_KM
        self._update_ui_strings()

    def _update_ui_strings(self):
        self.setWindowTitle(tr("app_title", self.current_lang))
        self.act_open.setText(tr("open_photo", self.current_lang))
        self.act_undo.setText(tr("undo", self.current_lang))
        self.act_redo.setText(tr("redo", self.current_lang))
        self.act_view_split.setText(tr("view_split", self.current_lang))
        self.act_view_single.setText(tr("view_single", self.current_lang))
        self.act_view_card8.setText(tr("view_card8", self.current_lang))
        self.act_view_sheet.setText(tr("view_sheet", self.current_lang))
        self.act_print.setText(tr("btn_print_direct", self.current_lang))
        self.act_copy.setText(tr("btn_copy_clipboard", self.current_lang))
        self.act_auto_enhance.setText(tr("btn_auto_enhance", self.current_lang) + " (Ctrl+E)")
        self.act_guide.setText(tr("guide_overlay", self.current_lang))
        self.act_lang.setText(tr("lang_toggle", self.current_lang))
        self.act_help.setText(tr("help_support", self.current_lang))

        if hasattr(self, "btn_tb_lang"):
            self.btn_tb_lang.setText("🌐 ភាសាខ្មែរ (KM)" if self.current_lang == LANG_KM else "🌐 English (EN)")
        if hasattr(self, "btn_perf_mode"):
            self.btn_perf_mode.setText(self.perf_profile.badge_text(self.current_lang))
            self.btn_perf_mode.setToolTip(self.perf_profile.tooltip_text(self.current_lang))

        self.canvas.set_language(self.current_lang)
        self.inspector.set_language(self.current_lang)

    def show_help_dialog(self):
        msg = QMessageBox(self)
        msg.setWindowTitle(tr("dlg_help_title", self.current_lang))
        msg.setTextFormat(Qt.RichText)
        msg.setText(tr("dlg_help_content", self.current_lang))
        branding = ensure_branding_assets()
        if branding["full"].exists():
            msg.setIconPixmap(
                QPixmap(str(branding["full"])).scaled(110, 110, Qt.KeepAspectRatio, Qt.SmoothTransformation)
            )
        else:
            msg.setIcon(QMessageBox.Information)
        msg.exec_()


if __name__ == "__main__":
    from rz_studio.main import main
    main()
