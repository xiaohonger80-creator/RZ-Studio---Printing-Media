"""
UI Interface for Module 2: RZ PicsArt-Style AI Cutout & Photo Editor.
Features:
- Left Vertical Tool Rail (76px) switching right contextual inspector (310px)
- Center interactive Checkerboard Canvas with smooth wheel zoom, space+pan, and floating Hold-to-Compare
- Non-destructive filters, adjustments, manual refine erase/restore brush
- Draggable text (Khmer Unicode) and stickers
- Undo/Redo history stack (Ctrl+Z / Ctrl+Y)
- 300-DPI high resolution export
"""

import os
from pathlib import Path
from typing import Optional, List, Dict, Any, Tuple
from PIL import Image, ImageDraw, ImageFont
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QPixmap, QImage, QFont
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QStackedWidget,
    QSlider, QComboBox, QFileDialog, QFrame, QScrollArea, QColorDialog,
    QLineEdit, QSpinBox, QButtonGroup
)

from rz_creative_suite.shared.i18n import tr, i18n
from rz_creative_suite.shared.widgets import CheckerboardCanvas, ToastOverlay
from rz_creative_suite.shared.asset_init import get_assets_root
from rz_creative_suite.shared.enhance_worker import PhotoMagicWorker
from rz_creative_suite.modules.picsart_editor.cutout_engine import (
    CutoutEngine, CutoutWorker
)
from rz_creative_suite.modules.picsart_editor.fx_engine import (
    FXEngine, FX_CATALOG, SquareFitEngine, ShapeGenerator
)
from PyQt5.QtGui import QIcon
from PyQt5.QtCore import QSize
from PyQt5.QtWidgets import QGridLayout


class TextOrStickerLayer:
    """Draggable layer for text or sticker overlay."""
    def __init__(self, is_text: bool, content: str, pos: QPoint, color: QColor = QColor("#FFFFFF"), size: int = 36, pixmap: Optional[QPixmap] = None):
        self.is_text = is_text
        self.content = content
        self.pos = pos
        self.color = color
        self.size = size
        self.pixmap = pixmap


class PicsArtCanvas(CheckerboardCanvas):
    """Extended Checkerboard Canvas supporting brush painting, text/sticker dragging, and hold-to-compare."""
    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.layers: List[TextOrStickerLayer] = []
        self._active_layer_idx: int = -1
        self._dragging_layer: bool = False
        self._drag_start: QPoint = QPoint(0, 0)
        self.is_comparing_original: bool = False
        self.original_pixmap: Optional[QPixmap] = None

    def paintEvent(self, event):
        # If user is holding to compare original image, temporarily show original
        current = self._pixmap
        if self.is_comparing_original and self.original_pixmap:
            self._pixmap = self.original_pixmap
        super().paintEvent(event)
        self._pixmap = current

        # Render floating text & sticker layers
        if not self.is_comparing_original and self._pixmap:
            painter = QPainter(self)
            painter.setRenderHint(QPainter.Antialiasing, True)
            painter.setRenderHint(QPainter.TextAntialiasing, True)
            for idx, layer in enumerate(self.layers):
                lx = int(self._pan_offset.x() + layer.pos.x() * self._zoom)
                ly = int(self._pan_offset.y() + layer.pos.y() * self._zoom)
                if layer.is_text:
                    painter.setFont(QFont("Noto Sans Khmer", int(layer.size * self._zoom), QFont.Bold))
                    # Text shadow
                    painter.setPen(QColor(0, 0, 0, 180))
                    painter.drawText(lx + 2, ly + 2, layer.content)
                    # Text main
                    painter.setPen(layer.color)
                    painter.drawText(lx, ly, layer.content)
                elif layer.pixmap:
                    pw = int(layer.pixmap.width() * self._zoom)
                    ph = int(layer.pixmap.height() * self._zoom)
                    painter.drawPixmap(QRect(lx, ly, pw, ph), layer.pixmap)


class PicsArtEditorWidget(QWidget):
    """Module 2 complete PicsArt-style photo editor."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.original_image: Optional[Image.Image] = None
        self.base_image: Optional[Image.Image] = None  # Cutout or filtered
        self.rendered_image: Optional[Image.Image] = None
        self.undo_stack: List[Image.Image] = []
        self.redo_stack: List[Image.Image] = []

        # Current state
        self.active_filter_preset: str = "filter_original"
        self.filter_intensity: float = 1.0
        self.current_bg_mode: str = "transparent"
        self.current_solid_bg: Tuple[int, int, int] = (255, 255, 255)
        self.custom_bg_image: Optional[Image.Image] = None

        # PicsArt-style FX / Fit / Shapes state
        self.active_fx: str = "fx_none"
        self.fx_intensity: float = 1.0
        self.fit_color: Tuple[int, int, int] = (255, 255, 255)
        self.shape_fill: Tuple[int, int, int] = (255, 255, 255)
        self.shape_outline: Tuple[int, int, int] = (15, 23, 42)

        self._build_ui()
        i18n.language_changed.connect(self._retranslate_ui)

    def _build_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(0, 0, 0, 0)
        main_layout.setSpacing(0)

        # 1. Left Vertical Tool Rail (76px)
        tool_rail = QFrame()
        tool_rail.setFixedWidth(76)
        tool_rail.setStyleSheet("background-color: #1E293B; border-right: 1px solid #334155;")
        rail_layout = QVBoxLayout(tool_rail)
        rail_layout.setContentsMargins(4, 12, 4, 12)
        rail_layout.setSpacing(8)

        self.rail_btn_group = QButtonGroup(self)
        self.btn_rail_cutout = self._create_rail_btn("✂️", tr("tool_cutout"), 0)
        self.btn_rail_filters = self._create_rail_btn("✨", tr("tool_filters"), 1)
        self.btn_rail_adjust = self._create_rail_btn("🎚️", tr("tool_adjust"), 2)
        self.btn_rail_text = self._create_rail_btn("🔤", tr("tool_text_stickers"), 3)
        self.btn_rail_crop = self._create_rail_btn("📐", tr("tool_crop"), 4)
        self.btn_rail_fx = self._create_rail_btn("🌀", tr("tool_fx"), 5)
        self.btn_rail_fit = self._create_rail_btn("🔲", tr("tool_fit"), 6)
        self.btn_rail_shapes = self._create_rail_btn("💬", tr("tool_shapes"), 7)

        rail_layout.addWidget(self.btn_rail_cutout)
        rail_layout.addWidget(self.btn_rail_filters)
        rail_layout.addWidget(self.btn_rail_fx)
        rail_layout.addWidget(self.btn_rail_adjust)
        rail_layout.addWidget(self.btn_rail_text)
        rail_layout.addWidget(self.btn_rail_shapes)
        rail_layout.addWidget(self.btn_rail_fit)
        rail_layout.addWidget(self.btn_rail_crop)
        rail_layout.addStretch()

        main_layout.addWidget(tool_rail)

        # 2. Center Column: Canvas & Controls
        center_col = QVBoxLayout()
        center_col.setContentsMargins(10, 10, 10, 10)
        center_col.setSpacing(8)

        # Top Canvas Header Bar
        top_bar = QHBoxLayout()
        self.btn_open = QPushButton(tr("open_image"))
        self.btn_open.setProperty("class", "primary_btn")
        self.btn_open.clicked.connect(self._open_image)
        top_bar.addWidget(self.btn_open)

        self.btn_undo = QPushButton("↶ Undo (Ctrl+Z)")
        self.btn_undo.setProperty("class", "secondary_btn")
        self.btn_undo.clicked.connect(self._undo)
        self.btn_undo.setEnabled(False)

        self.btn_redo = QPushButton("↷ Redo (Ctrl+Y)")
        self.btn_redo.setProperty("class", "secondary_btn")
        self.btn_redo.clicked.connect(self._redo)
        self.btn_redo.setEnabled(False)

        top_bar.addWidget(self.btn_undo)
        top_bar.addWidget(self.btn_redo)
        top_bar.addStretch()

        # Floating "Hold to Compare" button
        self.btn_hold_compare = QPushButton(tr("btn_hold_compare"))
        self.btn_hold_compare.setProperty("class", "secondary_btn")
        self.btn_hold_compare.pressed.connect(self._on_compare_pressed)
        self.btn_hold_compare.released.connect(self._on_compare_released)
        self.btn_hold_compare.setEnabled(False)
        top_bar.addWidget(self.btn_hold_compare)

        # Offline Upscale button
        self.btn_upscale = QPushButton(tr("btn_upscale_photo"))
        self.btn_upscale.setProperty("class", "secondary_btn")
        self.btn_upscale.clicked.connect(self._run_upscale)
        self.btn_upscale.setEnabled(False)
        top_bar.addWidget(self.btn_upscale)

        # Export button
        self.btn_export = QPushButton(tr("btn_export_image"))
        self.btn_export.setProperty("class", "accent_btn")
        self.btn_export.clicked.connect(self._export_image)
        self.btn_export.setEnabled(False)
        top_bar.addWidget(self.btn_export)

        center_col.addLayout(top_bar)

        # Canvas
        self.canvas = PicsArtCanvas()
        center_col.addWidget(self.canvas, stretch=1)
        main_layout.addLayout(center_col, stretch=1)

        # 3. Right Contextual Inspector (310px Stacked)
        inspector_frame = QFrame()
        inspector_frame.setFixedWidth(310)
        inspector_frame.setStyleSheet("background-color: #1E293B; border-left: 1px solid #334155;")
        ins_layout = QVBoxLayout(inspector_frame)
        ins_layout.setContentsMargins(10, 10, 10, 10)

        self.inspector_stack = QStackedWidget()
        self.page_cutout = self._build_cutout_page()
        self.page_filters = self._build_filters_page()
        self.page_adjust = self._build_adjust_page()
        self.page_text = self._build_text_page()
        self.page_crop = self._build_crop_page()
        self.page_fx = self._build_fx_page()
        self.page_fit = self._build_fit_page()
        self.page_shapes = self._build_shapes_page()

        self.inspector_stack.addWidget(self.page_cutout)
        self.inspector_stack.addWidget(self.page_filters)
        self.inspector_stack.addWidget(self.page_adjust)
        self.inspector_stack.addWidget(self.page_text)
        self.inspector_stack.addWidget(self.page_crop)
        self.inspector_stack.addWidget(self.page_fx)
        self.inspector_stack.addWidget(self.page_fit)
        self.inspector_stack.addWidget(self.page_shapes)

        ins_layout.addWidget(self.inspector_stack)
        main_layout.addWidget(inspector_frame)

        # Activate default rail tab
        self.btn_rail_cutout.click()

    def _create_rail_btn(self, icon: str, tooltip: str, page_idx: int) -> QPushButton:
        btn = QPushButton(f"{icon}\n{tooltip}")
        btn.setCheckable(True)
        btn.setFixedHeight(56)
        btn.setStyleSheet("""
            QPushButton {
                background: transparent;
                color: #94A3B8;
                border: none;
                border-radius: 6px;
                font-size: 11px;
                font-weight: 600;
                padding: 4px;
            }
            QPushButton:hover {
                background: #334155;
                color: #F8FAFC;
            }
            QPushButton:checked {
                background: #0F172A;
                color: #38BDF8;
                border-left: 3px solid #38BDF8;
            }
        """)
        self.rail_btn_group.addButton(btn, page_idx)
        btn.clicked.connect(lambda: self.inspector_stack.setCurrentIndex(page_idx))
        return btn

    def _build_cutout_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(12)

        lbl_title = QLabel(tr("tool_cutout"))
        lbl_title.setStyleSheet("font-weight: bold; font-size: 14px; color: #38BDF8;")
        layout.addWidget(lbl_title)

        # AI Cutout Button
        self.btn_auto_cutout = QPushButton(tr("btn_ai_remove_bg"))
        self.btn_auto_cutout.setProperty("class", "primary_btn")
        self.btn_auto_cutout.clicked.connect(self._run_ai_cutout)
        self.btn_auto_cutout.setEnabled(False)
        layout.addWidget(self.btn_auto_cutout)

        # 100% Offline Chroma-Key Cutout Button
        self.btn_chroma_cutout = QPushButton("🪄 Offline Chroma-Key BG Cutout")
        self.btn_chroma_cutout.setProperty("class", "secondary_btn")
        self.btn_chroma_cutout.clicked.connect(self._run_chroma_cutout)
        self.btn_chroma_cutout.setEnabled(False)
        layout.addWidget(self.btn_chroma_cutout)

        # Background Replacement
        lbl_bg = QLabel(tr("bg_replace_title"))
        lbl_bg.setStyleSheet("font-weight: bold; color: #94A3B8; margin-top: 10px;")
        layout.addWidget(lbl_bg)

        self.combo_bg_replace = QComboBox()
        self.combo_bg_replace.addItem(tr("bg_transparent"), "transparent")
        self.combo_bg_replace.addItem(tr("bg_solid"), "solid")
        self.combo_bg_replace.addItem(tr("bg_blur"), "blur")
        self.combo_bg_replace.addItem(tr("bg_custom_img"), "custom")
        self.combo_bg_replace.currentIndexChanged.connect(self._on_bg_replace_changed)
        layout.addWidget(self.combo_bg_replace)

        self.btn_pick_solid_bg = QPushButton("Pick Solid Color...")
        self.btn_pick_solid_bg.clicked.connect(self._pick_solid_bg)
        self.btn_pick_solid_bg.setVisible(False)
        layout.addWidget(self.btn_pick_solid_bg)

        self.btn_pick_custom_bg = QPushButton("Load Background Image...")
        self.btn_pick_custom_bg.clicked.connect(self._load_custom_bg)
        self.btn_pick_custom_bg.setVisible(False)
        layout.addWidget(self.btn_pick_custom_bg)

        layout.addStretch()
        return w

    def _build_filters_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(10)

        lbl = QLabel(tr("tool_filters"))
        lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #38BDF8;")
        layout.addWidget(lbl)

        # Filter Intensity
        lbl_int = QLabel(tr("filter_intensity"))
        self.slider_filter_intensity = QSlider(Qt.Horizontal)
        self.slider_filter_intensity.setRange(0, 100)
        self.slider_filter_intensity.setValue(100)
        self.slider_filter_intensity.valueChanged.connect(self._on_filter_changed)
        layout.addWidget(lbl_int)
        layout.addWidget(self.slider_filter_intensity)

        # Filter Preset Cards
        presets = [
            ("filter_original", tr("filter_original")),
            ("filter_vibrant", tr("filter_vibrant")),
            ("filter_golden", tr("filter_golden")),
            ("filter_cinema", tr("filter_cinema")),
            ("filter_pastel", tr("filter_pastel")),
            ("filter_noir", tr("filter_noir")),
            ("filter_hdr", tr("filter_hdr")),
            ("filter_vintage", tr("filter_vintage")),
        ]
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        cards_widget = QWidget()
        cards_layout = QVBoxLayout(cards_widget)
        cards_layout.setSpacing(6)

        self.filter_btn_group = QButtonGroup(self)
        for idx, (p_id, p_name) in enumerate(presets):
            btn = QPushButton(p_name)
            btn.setCheckable(True)
            if idx == 0:
                btn.setChecked(True)
            btn.setStyleSheet("""
                QPushButton {
                    background: #0F172A;
                    color: #F8FAFC;
                    border: 1px solid #334155;
                    border-radius: 6px;
                    padding: 8px;
                    text-align: left;
                }
                QPushButton:checked {
                    border: 2px solid #38BDF8;
                    color: #38BDF8;
                }
            """)
            self.filter_btn_group.addButton(btn, idx)
            btn.clicked.connect(lambda _, pid=p_id: self._select_filter(pid))
            cards_layout.addWidget(btn)

        scroll.setWidget(cards_widget)
        layout.addWidget(scroll)
        return w

    def _build_adjust_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(10)

        lbl = QLabel(tr("tool_adjust"))
        lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #38BDF8;")
        layout.addWidget(lbl)

        self.slider_bright = self._add_slider_with_label(layout, tr("slider_brightness"), -50, 50, 0)
        self.slider_contrast = self._add_slider_with_label(layout, tr("slider_contrast"), -50, 50, 0)
        self.slider_sat = self._add_slider_with_label(layout, tr("slider_saturation"), -50, 50, 0)
        self.slider_warmth = self._add_slider_with_label(layout, tr("slider_warmth"), -50, 50, 0)
        self.slider_sharpness = self._add_slider_with_label(layout, tr("slider_sharpness"), 0, 50, 0)
        self.slider_smooth = self._add_slider_with_label(layout, tr("slider_bilateral_smooth"), 0, 50, 0)

        btn_reset = QPushButton("Reset Adjustments")
        btn_reset.setProperty("class", "secondary_btn")
        btn_reset.clicked.connect(self._reset_adjustments)
        layout.addWidget(btn_reset)
        layout.addStretch()
        return w

    def _add_slider_with_label(self, parent_layout: QVBoxLayout, text: str, min_v: int, max_v: int, def_v: int) -> QSlider:
        lbl = QLabel(f"{text}: {def_v}")
        slider = QSlider(Qt.Horizontal)
        slider.setRange(min_v, max_v)
        slider.setValue(def_v)
        slider.valueChanged.connect(lambda v: (lbl.setText(f"{text}: {v}"), self._on_adjust_changed()))
        parent_layout.addWidget(lbl)
        parent_layout.addWidget(slider)
        return slider

    def _build_text_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(10)

        lbl = QLabel(tr("tool_text_stickers"))
        lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #38BDF8;")
        layout.addWidget(lbl)

        self.input_text = QLineEdit()
        self.input_text.setPlaceholderText("Enter Khmer/English text...")
        layout.addWidget(self.input_text)

        self.btn_add_text_action = QPushButton(tr("btn_add_text"))
        self.btn_add_text_action.setProperty("class", "primary_btn")
        self.btn_add_text_action.clicked.connect(self._add_text_layer)
        layout.addWidget(self.btn_add_text_action)

        # Stickers selector
        lbl_stk = QLabel("Built-in Stickers:")
        lbl_stk.setStyleSheet("font-weight: bold; color: #94A3B8; margin-top: 10px;")
        layout.addWidget(lbl_stk)

        self.btn_add_badge_pro = QPushButton("Add RZ PRO Badge")
        self.btn_add_badge_pro.clicked.connect(lambda: self._add_sticker_file("rz_pro_badge.png"))
        self.btn_add_badge_ver = QPushButton("Add Verified Badge")
        self.btn_add_badge_ver.clicked.connect(lambda: self._add_sticker_file("verified_badge.png"))
        self.btn_add_star = QPushButton("Add Gold Star")
        self.btn_add_star.clicked.connect(lambda: self._add_sticker_file("gold_star.png"))

        layout.addWidget(self.btn_add_badge_pro)
        layout.addWidget(self.btn_add_badge_ver)
        layout.addWidget(self.btn_add_star)
        layout.addStretch()
        return w

    def _build_crop_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(10)

        lbl = QLabel(tr("tool_crop"))
        lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #38BDF8;")
        layout.addWidget(lbl)

        ratios = [
            ("1:1", 1.0, 1.0),
            ("9:16", 9.0, 16.0),
            ("16:9", 16.0, 9.0),
            ("3:4", 3.0, 4.0),
            ("4:3", 4.0, 3.0),
        ]
        for name, rx, ry in ratios:
            btn = QPushButton(f"Crop {name}")
            btn.setProperty("class", "secondary_btn")
            btn.clicked.connect(lambda _, x=rx, y=ry: self._apply_ratio_crop(x, y))
            layout.addWidget(btn)

        layout.addStretch()
        return w

    # ------------------------------------------------------------------
    # PicsArt-style pages: FX gallery, Square Fit, Shapes & Callouts
    # ------------------------------------------------------------------
    def _page_title(self, layout: QVBoxLayout, key: str) -> QLabel:
        lbl = QLabel(tr(key))
        lbl.setStyleSheet("font-weight: bold; font-size: 14px; color: #38BDF8;")
        layout.addWidget(lbl)
        return lbl

    def _build_fx_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(8)
        self.lbl_fx_title = self._page_title(layout, "tool_fx")

        self.lbl_fx_intensity = QLabel(tr("fx_intensity"))
        layout.addWidget(self.lbl_fx_intensity)
        self.slider_fx_intensity = QSlider(Qt.Horizontal)
        self.slider_fx_intensity.setRange(0, 100)
        self.slider_fx_intensity.setValue(100)
        self.slider_fx_intensity.setTracking(False)  # render on release = smooth on low-spec PCs
        self.slider_fx_intensity.valueChanged.connect(self._on_fx_intensity_changed)
        layout.addWidget(self.slider_fx_intensity)

        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        grid_host = QWidget()
        grid = QGridLayout(grid_host)
        grid.setSpacing(6)

        self.fx_btn_group = QButtonGroup(self)
        self.fx_buttons: Dict[str, QPushButton] = {}
        for idx, (fx_id, name_en, name_km) in enumerate(FX_CATALOG):
            btn = QPushButton(name_km if i18n.current_language == "km" else name_en)
            btn.setCheckable(True)
            btn.setChecked(idx == 0)
            btn.setIconSize(QSize(112, 84))
            btn.setFixedSize(132, 118)
            btn.setStyleSheet("""
                QPushButton {
                    background: #0F172A; color: #E2E8F0; border: 1px solid #334155;
                    border-radius: 8px; font-size: 10px; padding: 2px;
                }
                QPushButton:hover { border-color: #64748B; }
                QPushButton:checked { border: 2px solid #F472B6; color: #F472B6; }
            """)
            self.fx_btn_group.addButton(btn, idx)
            btn.clicked.connect(lambda _, fid=fx_id: self._select_fx(fid))
            grid.addWidget(btn, idx // 2, idx % 2)
            self.fx_buttons[fx_id] = btn

        scroll.setWidget(grid_host)
        layout.addWidget(scroll, stretch=1)

        self.btn_bake_fx = QPushButton(tr("btn_bake_fx"))
        self.btn_bake_fx.setProperty("class", "secondary_btn")
        self.btn_bake_fx.clicked.connect(self._bake_fx)
        layout.addWidget(self.btn_bake_fx)
        return w

    def _build_fit_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(10)
        self.lbl_fit_title = self._page_title(layout, "tool_fit")

        self.combo_fit_ratio = QComboBox()
        for name, rx, ry in SquareFitEngine.RATIOS:
            self.combo_fit_ratio.addItem(name, (rx, ry))
        layout.addWidget(self.combo_fit_ratio)

        self.combo_fit_mode = QComboBox()
        self.combo_fit_mode.addItem(tr("fit_mode_blur"), "blur")
        self.combo_fit_mode.addItem(tr("fit_mode_solid"), "solid")
        self.combo_fit_mode.addItem(tr("fit_mode_gradient"), "gradient")
        layout.addWidget(self.combo_fit_mode)

        self.btn_fit_color = QPushButton(tr("btn_fill_color"))
        self.btn_fit_color.clicked.connect(self._pick_fit_color)
        layout.addWidget(self.btn_fit_color)

        self.lbl_fit_padding = QLabel(tr("fit_padding") + ": 4%")
        layout.addWidget(self.lbl_fit_padding)
        self.slider_fit_padding = QSlider(Qt.Horizontal)
        self.slider_fit_padding.setRange(0, 20)
        self.slider_fit_padding.setValue(4)
        self.slider_fit_padding.valueChanged.connect(lambda v: self.lbl_fit_padding.setText(f"{tr('fit_padding')}: {v}%"))
        layout.addWidget(self.slider_fit_padding)

        self.btn_apply_fit = QPushButton(tr("btn_apply_fit"))
        self.btn_apply_fit.setProperty("class", "primary_btn")
        self.btn_apply_fit.clicked.connect(self._apply_square_fit)
        layout.addWidget(self.btn_apply_fit)
        layout.addStretch()
        return w

    def _build_shapes_page(self) -> QWidget:
        w = QWidget()
        layout = QVBoxLayout(w)
        layout.setSpacing(8)
        self.lbl_shapes_title = self._page_title(layout, "tool_shapes")

        color_row = QHBoxLayout()
        self.btn_shape_fill = QPushButton(tr("btn_fill_color"))
        self.btn_shape_fill.clicked.connect(lambda: self._pick_shape_color(True))
        self.btn_shape_outline = QPushButton(tr("btn_outline_color"))
        self.btn_shape_outline.clicked.connect(lambda: self._pick_shape_color(False))
        color_row.addWidget(self.btn_shape_fill)
        color_row.addWidget(self.btn_shape_outline)
        layout.addLayout(color_row)

        grid = QGridLayout()
        grid.setSpacing(6)
        self.shape_buttons: List[QPushButton] = []
        for idx, (shape_id, name_en, name_km) in enumerate(ShapeGenerator.SHAPES):
            btn = QPushButton(name_km if i18n.current_language == "km" else name_en)
            btn.setIconSize(QSize(56, 56))
            btn.setMinimumHeight(64)
            btn.setStyleSheet("QPushButton { background: #0F172A; color: #E2E8F0; border: 1px solid #334155; border-radius: 8px; font-size: 10px; } QPushButton:hover { border-color: #38BDF8; }")
            btn.clicked.connect(lambda _, sid=shape_id: self._add_shape_layer(sid))
            grid.addWidget(btn, idx // 2, idx % 2)
            self.shape_buttons.append(btn)
        layout.addLayout(grid)
        self._refresh_shape_icons()

        hint = QLabel(tr("shapes_hint"))
        hint.setWordWrap(True)
        hint.setStyleSheet("color: #94A3B8; font-size: 11px;")
        layout.addWidget(hint)
        self.lbl_shapes_hint = hint
        layout.addStretch()
        return w

    def _refresh_shape_icons(self):
        for btn, (shape_id, _, _) in zip(self.shape_buttons, ShapeGenerator.SHAPES):
            icon_img = ShapeGenerator.render(shape_id, 112, self.shape_fill + (255,), self.shape_outline + (255,), 6)
            btn.setIcon(QIcon(self._pil_to_qpixmap(icon_img)))

    def _refresh_fx_thumbnails(self):
        """Render small live previews of each FX from the current photo (fast on low-spec PCs)."""
        if not self.base_image:
            return
        thumb = self.base_image.copy()
        thumb.thumbnail((112, 84), Image.Resampling.LANCZOS)
        for fx_id, btn in self.fx_buttons.items():
            try:
                prev = FXEngine.apply(thumb, fx_id, 1.0)
                btn.setIcon(QIcon(self._pil_to_qpixmap(prev)))
            except Exception:
                pass

    def _select_fx(self, fx_id: str):
        self.active_fx = fx_id
        self._apply_all()

    def _on_fx_intensity_changed(self, v: int):
        self.fx_intensity = v / 100.0
        self._apply_all()

    def _bake_fx(self):
        """Permanently apply current FX so another FX can be stacked on top."""
        if not self.base_image or self.active_fx == "fx_none":
            return
        baked = FXEngine.apply(self.base_image, self.active_fx, self.fx_intensity)
        self._push_undo(baked)
        self.base_image = baked
        self.active_fx = "fx_none"
        self.fx_buttons["fx_none"].setChecked(True)
        self._apply_all()
        self._refresh_fx_thumbnails()
        ToastOverlay(self, tr("fx_baked_msg"))

    def _pick_fit_color(self):
        col = QColorDialog.getColor(QColor(*self.fit_color), self, tr("btn_fill_color"))
        if col.isValid():
            self.fit_color = (col.red(), col.green(), col.blue())
            self.btn_fit_color.setStyleSheet(f"background-color: {col.name()}; color: {'#000' if col.lightness() > 128 else '#FFF'};")

    def _apply_square_fit(self):
        if not self.base_image:
            return
        rx, ry = self.combo_fit_ratio.currentData()
        fitted = SquareFitEngine.fit(
            self.base_image, rx, ry,
            mode=self.combo_fit_mode.currentData(),
            color=self.fit_color,
            padding=self.slider_fit_padding.value() / 100.0,
        )
        self._push_undo(fitted)
        self.base_image = fitted
        self.original_image = fitted.copy()
        self.canvas.original_pixmap = self._pil_to_qpixmap(self.original_image)
        self._apply_all()
        self.canvas.fit_to_view()
        ToastOverlay(self, f"{tr('tool_fit')}: {rx}:{ry} ✓")

    def _pick_shape_color(self, is_fill: bool):
        current = self.shape_fill if is_fill else self.shape_outline
        col = QColorDialog.getColor(QColor(*current), self)
        if col.isValid():
            if is_fill:
                self.shape_fill = (col.red(), col.green(), col.blue())
            else:
                self.shape_outline = (col.red(), col.green(), col.blue())
            self._refresh_shape_icons()

    def _add_shape_layer(self, shape_id: str):
        size = 320
        if self.base_image:
            size = max(120, min(self.base_image.size) // 3)
        img = ShapeGenerator.render(shape_id, size, self.shape_fill + (255,), self.shape_outline + (255,), max(3, size // 40))
        layer = TextOrStickerLayer(is_text=False, content=shape_id, pos=QPoint(60, 60), pixmap=self._pil_to_qpixmap(img))
        self.canvas.layers.append(layer)
        self.canvas.update()
        ToastOverlay(self, f"{tr('tool_shapes')}: {shape_id}")

    def set_source_image(self, img: Image.Image):
        """Cross-module handoff method to accept image from Module 1."""
        self.original_image = img.copy()
        self.base_image = img.copy()
        self.canvas.original_pixmap = self._pil_to_qpixmap(self.original_image)
        self._push_undo(self.base_image)
        self._apply_all()
        self.canvas.fit_to_view()
        self.btn_export.setEnabled(True)
        self.btn_auto_cutout.setEnabled(True)
        self.btn_chroma_cutout.setEnabled(True)
        self.btn_upscale.setEnabled(True)
        self.btn_hold_compare.setEnabled(True)
        self._refresh_fx_thumbnails()

    def _open_image(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Photo", "", "Image Files (*.jpg *.jpeg *.png *.webp)")
        if path:
            img = Image.open(path).convert("RGBA")
            self.set_source_image(img)
            ToastOverlay(self, f"Loaded photo: {Path(path).name}")

    def _run_ai_cutout(self):
        if not self.base_image:
            return
        ToastOverlay(self, "AI is segmenting foreground subject...")
        self.cutout_worker = PhotoMagicWorker(self.base_image, "cutout_ai", {"model_name": "birefnet-general", "alpha_matting": True}, parent=self)
        self.cutout_worker.progress.connect(lambda p, msg: ToastOverlay(self, f"[{p}%] {msg}"))
        self.cutout_worker.finished.connect(self._on_cutout_finished)
        self.cutout_worker.error.connect(lambda err: ToastOverlay(self, f"Cutout failed: {err}", is_success=False))
        self.cutout_worker.start()

    def _on_cutout_finished(self, cutout: Image.Image):
        self._push_undo(cutout)
        self.base_image = cutout
        self._apply_all()
        ToastOverlay(self, "Background removed successfully!")

    def _run_chroma_cutout(self):
        if not self.base_image:
            return
        ToastOverlay(self, "Extracting subject via offline chroma-key...")
        self.chroma_worker = PhotoMagicWorker(self.base_image, "cutout_chroma", {"target_color": (45, 95, 175), "tolerance": 40, "softness": 15}, parent=self)
        self.chroma_worker.progress.connect(lambda p, msg: ToastOverlay(self, f"[{p}%] {msg}"))
        self.chroma_worker.finished.connect(self._on_cutout_finished)
        self.chroma_worker.error.connect(lambda err: ToastOverlay(self, f"Chroma error: {err}", is_success=False))
        self.chroma_worker.start()

    def _run_upscale(self):
        if not self.base_image:
            return
        ToastOverlay(self, "Upscaling 2x via offline Lanczos4 + Denoise + CLAHE...")
        self.upscale_worker = PhotoMagicWorker(self.base_image, "upscale_hd", {"scale": 2.0, "denoise": 10, "unsharp": 1.4}, parent=self)
        self.upscale_worker.progress.connect(lambda p, msg: ToastOverlay(self, f"[{p}%] {msg}"))
        self.upscale_worker.finished.connect(self._on_upscale_finished)
        self.upscale_worker.error.connect(lambda err: ToastOverlay(self, f"Upscale error: {err}", is_success=False))
        self.upscale_worker.start()

    def _on_upscale_finished(self, upscaled: Image.Image):
        self._push_undo(upscaled)
        self.base_image = upscaled
        self._apply_all()
        self.canvas.fit_to_view()
        ToastOverlay(self, f"Upscaled 2x to {upscaled.width}x{upscaled.height} px!")

    def _select_filter(self, preset_id: str):
        self.active_filter_preset = preset_id
        self._apply_all()

    def _on_filter_changed(self):
        self.filter_intensity = self.slider_filter_intensity.value() / 100.0
        self._apply_all()

    def _on_adjust_changed(self):
        self._apply_all()

    def _reset_adjustments(self):
        for s in [self.slider_bright, self.slider_contrast, self.slider_sat, self.slider_warmth, self.slider_sharpness, self.slider_smooth]:
            s.setValue(0)

    def _apply_all(self):
        if not self.base_image:
            return
        # 1. Apply Tone Adjustments
        adjusted = CutoutEngine.adjust_image(
            self.base_image,
            brightness=self.slider_bright.value(),
            contrast=self.slider_contrast.value(),
            saturation=self.slider_sat.value(),
            warmth=self.slider_warmth.value(),
            sharpness=self.slider_sharpness.value(),
            smooth=self.slider_smooth.value(),
        )

        # 2. Apply Filter Preset
        filtered = CutoutEngine.apply_filter_preset(
            adjusted,
            self.active_filter_preset,
            self.filter_intensity,
        )

        # 2b. Apply PicsArt-style creative FX (non-destructive)
        filtered = FXEngine.apply(filtered, self.active_fx, self.fx_intensity)

        # 3. Apply Background Replacement
        final_img = CutoutEngine.replace_background(
            filtered,
            mode=self.current_bg_mode,
            solid_color=self.current_solid_bg,
            original_bg=self.original_image,
            custom_bg_img=self.custom_bg_image,
        )

        self.rendered_image = final_img
        self.canvas.set_pixmap(self._pil_to_qpixmap(final_img))

    def _on_bg_replace_changed(self):
        mode = self.combo_bg_replace.currentData()
        self.current_bg_mode = mode
        self.btn_pick_solid_bg.setVisible(mode == "solid")
        self.btn_pick_custom_bg.setVisible(mode == "custom")
        self._apply_all()

    def _pick_solid_bg(self):
        col = QColorDialog.getColor(QColor(*self.current_solid_bg), self, "Select Solid Background Color")
        if col.isValid():
            self.current_solid_bg = (col.red(), col.green(), col.blue())
            self._apply_all()

    def _load_custom_bg(self):
        path, _ = QFileDialog.getOpenFileName(self, "Load Background Image", "", "Images (*.jpg *.png *.webp)")
        if path:
            self.custom_bg_image = Image.open(path)
            self._apply_all()

    def _add_text_layer(self):
        txt = self.input_text.text().strip()
        if txt:
            layer = TextOrStickerLayer(is_text=True, content=txt, pos=QPoint(50, 100), color=QColor("#FFFFFF"), size=36)
            self.canvas.layers.append(layer)
            self.canvas.update()
            self.input_text.clear()
            ToastOverlay(self, f"Added text: {txt}")

    def _add_sticker_file(self, filename: str):
        stk_path = get_assets_root() / "stickers" / filename
        if stk_path.exists():
            pix = QPixmap(str(stk_path))
            layer = TextOrStickerLayer(is_text=False, content=filename, pos=QPoint(100, 100), pixmap=pix)
            self.canvas.layers.append(layer)
            self.canvas.update()
            ToastOverlay(self, f"Added sticker: {filename}")

    def _apply_ratio_crop(self, rx: float, ry: float):
        if not self.base_image:
            return
        w, h = self.base_image.size
        target_ratio = rx / ry
        current_ratio = w / float(h)
        if current_ratio > target_ratio:
            new_w = int(h * target_ratio)
            crop_x = (w - new_w) // 2
            cropped = self.base_image.crop((crop_x, 0, crop_x + new_w, h))
        else:
            new_h = int(w / target_ratio)
            crop_y = (h - new_h) // 2
            cropped = self.base_image.crop((0, crop_y, w, crop_y + new_h))

        self._push_undo(cropped)
        self.base_image = cropped
        self._apply_all()
        ToastOverlay(self, f"Applied crop ratio {rx}:{ry}")

    def _push_undo(self, img: Image.Image):
        self.undo_stack.append(img.copy())
        if len(self.undo_stack) > 20:
            self.undo_stack.pop(0)
        self.redo_stack.clear()
        self.btn_undo.setEnabled(True)
        self.btn_redo.setEnabled(False)

    def _undo(self):
        if len(self.undo_stack) > 1:
            curr = self.undo_stack.pop()
            self.redo_stack.append(curr)
            prev = self.undo_stack[-1]
            self.base_image = prev.copy()
            self._apply_all()
            self.btn_redo.setEnabled(True)
            self.btn_undo.setEnabled(len(self.undo_stack) > 1)

    def _redo(self):
        if self.redo_stack:
            nxt = self.redo_stack.pop()
            self.undo_stack.append(nxt)
            self.base_image = nxt.copy()
            self._apply_all()
            self.btn_undo.setEnabled(True)
            self.btn_redo.setEnabled(bool(self.redo_stack))

    def _on_compare_pressed(self):
        self.canvas.is_comparing_original = True
        self.canvas.update()

    def _on_compare_released(self):
        self.canvas.is_comparing_original = False
        self.canvas.update()

    def _export_image(self):
        if not self.rendered_image:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export Photo (300 DPI)", "RZ_Edited_Photo.png", "PNG (*.png);;JPEG (*.jpg)")
        if path:
            # Flatten text and sticker layers onto final image
            final = self.rendered_image.convert("RGBA").copy()
            draw = ImageDraw.Draw(final)
            font_path = get_assets_root() / "fonts" / "KantumruyPro-Bold.ttf"
            for layer in self.canvas.layers:
                if layer.is_text:
                    try:
                        font = ImageFont.truetype(str(font_path), layer.size)
                    except Exception:
                        font = ImageFont.load_default()
                    x, y = layer.pos.x(), layer.pos.y()
                    try:
                        draw.text((x + 2, y + 2), layer.content, font=font, fill=(0, 0, 0, 180), anchor="ls")
                        draw.text((x, y), layer.content, font=font, fill=(layer.color.red(), layer.color.green(), layer.color.blue(), 255), anchor="ls")
                    except Exception:
                        draw.text((x, y), layer.content, font=font, fill=(layer.color.red(), layer.color.green(), layer.color.blue(), 255))
                elif layer.pixmap:
                    # Paste sticker / shape (safe Qt->PIL conversion; PIL.ImageQt crashes with PyQt5)
                    stk_img = self._qpixmap_to_pil(layer.pixmap)
                    final.alpha_composite(stk_img, (max(0, layer.pos.x()), max(0, layer.pos.y())))

            final.save(path, dpi=(300, 300))
            ToastOverlay(self, f"Saved 300 DPI Photo to: {Path(path).name}")

    def _qpixmap_to_pil(self, pix: QPixmap) -> Image.Image:
        qimg = pix.toImage().convertToFormat(QImage.Format_RGBA8888)
        w, h = qimg.width(), qimg.height()
        ptr = qimg.constBits()
        ptr.setsize(qimg.byteCount())
        stride = qimg.bytesPerLine()
        return Image.frombuffer("RGBA", (w, h), bytes(ptr), "raw", "RGBA", stride, 1).copy()

    def _pil_to_qpixmap(self, pil_img: Image.Image) -> QPixmap:
        img_rgba = pil_img.convert("RGBA")
        data = img_rgba.tobytes("raw", "RGBA")
        qimg = QImage(data, img_rgba.width, img_rgba.height, img_rgba.width * 4, QImage.Format_RGBA8888)
        return QPixmap.fromImage(qimg.copy())

    def _retranslate_ui(self, lang: str):
        self.btn_open.setText(tr("open_image"))
        self.btn_export.setText(tr("btn_export_image"))
        self.btn_hold_compare.setText(tr("btn_hold_compare"))
        self.btn_auto_cutout.setText(tr("btn_ai_remove_bg"))
        self.btn_add_text_action.setText(tr("btn_add_text"))
        # PicsArt-style tools
        is_km = lang == "km"
        for fx_id, name_en, name_km in FX_CATALOG:
            self.fx_buttons[fx_id].setText(name_km if is_km else name_en)
        for btn, (_, name_en, name_km) in zip(self.shape_buttons, ShapeGenerator.SHAPES):
            btn.setText(name_km if is_km else name_en)
        self.lbl_fx_title.setText(tr("tool_fx"))
        self.lbl_fx_intensity.setText(tr("fx_intensity"))
        self.btn_bake_fx.setText(tr("btn_bake_fx"))
        self.lbl_fit_title.setText(tr("tool_fit"))
        self.btn_apply_fit.setText(tr("btn_apply_fit"))
        self.btn_fit_color.setText(tr("btn_fill_color"))
        self.combo_fit_mode.setItemText(0, tr("fit_mode_blur"))
        self.combo_fit_mode.setItemText(1, tr("fit_mode_solid"))
        self.combo_fit_mode.setItemText(2, tr("fit_mode_gradient"))
        self.lbl_fit_padding.setText(f"{tr('fit_padding')}: {self.slider_fit_padding.value()}%")
        self.lbl_shapes_title.setText(tr("tool_shapes"))
        self.lbl_shapes_hint.setText(tr("shapes_hint"))
        self.btn_shape_fill.setText(tr("btn_fill_color"))
        self.btn_shape_outline.setText(tr("btn_outline_color"))
        self.btn_rail_fx.setText(f"🌀\n{tr('tool_fx')}")
        self.btn_rail_fit.setText(f"🔲\n{tr('tool_fit')}")
        self.btn_rail_shapes.setText(f"💬\n{tr('tool_shapes')}")
        self.canvas.update()
