"""
Inspector Panel for RZ Studio — Pro Studio & Print Edition.
Ergonomic Tabbed Right Sidebar (Resizable, 300-450px):
- Tab 1: Face Alignment, Tilt, 90° Rotate & Printer Adjustments (Brightness, Contrast, Sharpness)
- Tab 2: Studio Background Color Swatches, AI Enhance CTA, and Outfit Swapper
- Tab 3: Standard 4R Photo Card (Auto 8-Photo 2x4 & 4-Photo 2x2), Multi-Up Sheets, Cut Marks & Borders
- Sticky Footer: Direct Print (Ctrl+P), Copy to Clipboard (Ctrl+C), and High-Res Exports
"""

from typing import Optional, Tuple, Dict, List, Any
from PyQt5.QtCore import Qt, pyqtSignal
from PyQt5.QtWidgets import (
    QWidget,
    QVBoxLayout,
    QHBoxLayout,
    QGridLayout,
    QScrollArea,
    QGroupBox,
    QLabel,
    QPushButton,
    QSlider,
    QRadioButton,
    QButtonGroup,
    QComboBox,
    QCheckBox,
    QProgressBar,
    QColorDialog,
    QFileDialog,
    QFrame,
    QTabWidget,
)
from PyQt5.QtGui import QColor

from rz_studio.core.presets import tr, LANG_KM, STUDIO_BG_COLORS


class InspectorPanel(QFrame):
    """Right inspector sidebar with pro-studio controls."""

    # Action Signals
    auto_align_requested = pyqtSignal()
    rotate_requested = pyqtSignal(int)                         # degrees: -90 or +90
    align_changed = pyqtSignal(float, float, float, float)     # zoom, x, y, tilt
    reset_align_requested = pyqtSignal()

    auto_enhance_requested = pyqtSignal()
    enhancement_changed = pyqtSignal(float, float, float, float, float)  # smooth, blemish, hair, brighten, eye

    color_adjust_changed = pyqtSignal(float, float, float)     # brightness, contrast, sharpness
    mode_changed = pyqtSignal(bool)                            # is_child_mode
    outfit_changed = pyqtSignal(str, str)                      # outfit_id, custom_path
    retouch_changed = pyqtSignal(float, float, float)          # brighten, makeup, rosy

    bg_color_changed = pyqtSignal(object)                      # (r, g, b) or None
    generate_requested = pyqtSignal()
    cancel_requested = pyqtSignal()

    api_settings_requested = pyqtSignal()
    ai_engine_changed = pyqtSignal(str, str)                   # provider, local_model
    recut_bg_requested = pyqtSignal()
    browse_catalog_requested = pyqtSignal()
    outfit_tune_changed = pyqtSignal(float, float, float, float)  # x_offset, y_offset, scale, width_scale

    preset_selected = pyqtSignal(str)                          # "student", "passport", "work"
    print_settings_changed = pyqtSignal(str, int, int, bool, bool)  # size_key, cols, dpi, cut_lines, white_border
    studio_lighting_toggled = pyqtSignal(bool)

    print_direct_requested = pyqtSignal()
    copy_clipboard_requested = pyqtSignal()
    export_card8_requested = pyqtSignal()
    export_edited_requested = pyqtSignal()
    export_comparison_requested = pyqtSignal()
    export_a3_requested = pyqtSignal()
    lang_toggle_requested = pyqtSignal()

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("InspectorContainer")
        self.setMinimumWidth(300)
        self.setMaximumWidth(450)
        self.current_lang = LANG_KM

        # Local state
        self.selected_bg_rgb: Optional[Tuple[int, int, int]] = (26, 86, 219)  # Default Blue
        self.selected_outfit_id = "original"
        self.custom_outfit_path: Optional[str] = None
        self.is_child_mode = False

        self._init_ui()

    def _init_ui(self):
        """Construct ergonomic tabbed inspector sections and sticky footer."""
        main_layout = QVBoxLayout(self)
        main_layout.setContentsMargins(6, 6, 6, 6)
        main_layout.setSpacing(6)

        # Top Header Bar with prominent Language Switcher
        header_bar = QHBoxLayout()
        header_bar.setContentsMargins(4, 2, 4, 4)

        self.lbl_inspector_title = QLabel("⚙️ ផ្ទាំងបញ្ជា (Controls)")
        self.lbl_inspector_title.setStyleSheet("font-weight: bold; color: #9CA3AF; font-size: 11px;")

        self.btn_panel_lang = QPushButton("🌐 ភាសាខ្មែរ (KM)")
        self.btn_panel_lang.setObjectName("BtnInspectorLang")
        self.btn_panel_lang.setCursor(Qt.PointingHandCursor)
        self.btn_panel_lang.setToolTip("ប្តូរភាសា / Switch Language (Khmer / English)")
        self.btn_panel_lang.clicked.connect(self.lang_toggle_requested.emit)

        header_bar.addWidget(self.lbl_inspector_title)
        header_bar.addStretch()
        header_bar.addWidget(self.btn_panel_lang)
        main_layout.addLayout(header_bar)

        # Tab Widget for Compact Ergonomics
        self.tabs = QTabWidget(self)

        # Tab 1: Alignment & Adjustments
        tab1_scroll, tab1_layout = self._create_scrollable_container()
        self._build_tab1_align_adjust(tab1_layout)
        self.tabs.addTab(tab1_scroll, tr("tab_face_retouch", self.current_lang))

        # Tab 2: Background & Attire
        tab2_scroll, tab2_layout = self._create_scrollable_container()
        self._build_tab2_bg_attire(tab2_layout)
        self.tabs.addTab(tab2_scroll, tr("tab_bg_outfit", self.current_lang))

        # Tab 3: Print & 8-Photo Card Setup
        tab3_scroll, tab3_layout = self._create_scrollable_container()
        self._build_tab3_print_sheets(tab3_layout)
        self.tabs.addTab(tab3_scroll, tr("tab_print_sheets", self.current_lang))

        main_layout.addWidget(self.tabs, 1)

        # Sticky Bottom Footer for Fast Print & Export Actions
        self._build_sticky_footer(main_layout)

    def _create_scrollable_container(self) -> Tuple[QScrollArea, QVBoxLayout]:
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)

        content = QWidget()
        layout = QVBoxLayout(content)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(8)
        scroll.setWidget(content)
        return scroll, layout

    # =========================================================================
    # Tab 1: Face Alignment, Tilt, Rotation & Printer Adjustments
    # =========================================================================
    def _build_tab1_align_adjust(self, layout: QVBoxLayout):
        # 1. Alignment Group
        self.group_face = QGroupBox(tr("sec_face_align", self.current_lang))
        g1_layout = QVBoxLayout(self.group_face)
        g1_layout.setSpacing(6)

        self.btn_auto_detect = QPushButton(tr("auto_detect_btn", self.current_lang))
        self.btn_auto_detect.setObjectName("PrimaryCTA")
        self.btn_auto_detect.clicked.connect(self.auto_align_requested.emit)
        g1_layout.addWidget(self.btn_auto_detect)

        # Rotate buttons (Fix phone photos)
        rot_layout = QHBoxLayout()
        self.btn_rot_left = QPushButton(tr("rotate_left", self.current_lang))
        self.btn_rot_left.setObjectName("SecondaryCTA")
        self.btn_rot_left.clicked.connect(lambda: self.rotate_requested.emit(90))

        self.btn_rot_right = QPushButton(tr("rotate_right", self.current_lang))
        self.btn_rot_right.setObjectName("SecondaryCTA")
        self.btn_rot_right.clicked.connect(lambda: self.rotate_requested.emit(-90))

        rot_layout.addWidget(self.btn_rot_left)
        rot_layout.addWidget(self.btn_rot_right)
        g1_layout.addLayout(rot_layout)

        # Alignment Sliders
        self.lbl_zoom = QLabel(tr("slider_zoom", self.current_lang))
        self.slider_zoom = QSlider(Qt.Horizontal)
        self.slider_zoom.setRange(40, 220)
        self.slider_zoom.setValue(100)
        self.slider_zoom.valueChanged.connect(self._on_align_slider_changed)
        g1_layout.addWidget(self.lbl_zoom)
        g1_layout.addWidget(self.slider_zoom)

        self.lbl_x = QLabel(tr("slider_offset_x", self.current_lang))
        self.slider_x = QSlider(Qt.Horizontal)
        self.slider_x.setRange(-50, 50)
        self.slider_x.setValue(0)
        self.slider_x.valueChanged.connect(self._on_align_slider_changed)
        g1_layout.addWidget(self.lbl_x)
        g1_layout.addWidget(self.slider_x)

        self.lbl_y = QLabel(tr("slider_offset_y", self.current_lang))
        self.slider_y = QSlider(Qt.Horizontal)
        self.slider_y.setRange(-50, 50)
        self.slider_y.setValue(0)
        self.slider_y.valueChanged.connect(self._on_align_slider_changed)
        g1_layout.addWidget(self.lbl_y)
        g1_layout.addWidget(self.slider_y)

        self.lbl_tilt = QLabel(tr("slider_tilt", self.current_lang))
        self.slider_tilt = QSlider(Qt.Horizontal)
        self.slider_tilt.setRange(-25, 25)
        self.slider_tilt.setValue(0)
        self.slider_tilt.valueChanged.connect(self._on_align_slider_changed)
        g1_layout.addWidget(self.lbl_tilt)
        g1_layout.addWidget(self.slider_tilt)

        self.btn_reset_align = QPushButton(tr("reset_align", self.current_lang))
        self.btn_reset_align.setObjectName("SecondaryCTA")
        self.btn_reset_align.clicked.connect(self._on_reset_align)
        g1_layout.addWidget(self.btn_reset_align)

        layout.addWidget(self.group_face)

        # 2. Face & Hair Enhancement Group (ការកែលម្អផ្ទៃមុខ & សក់)
        self.group_enhancement = QGroupBox(tr("sec_face_enhancement", self.current_lang))
        g_enh_layout = QVBoxLayout(self.group_enhancement)
        g_enh_layout.setSpacing(6)

        self.btn_auto_enhance = QPushButton(tr("btn_auto_enhance", self.current_lang))
        self.btn_auto_enhance.setObjectName("PrimaryCTA")
        self.btn_auto_enhance.clicked.connect(self.auto_enhance_requested.emit)
        g_enh_layout.addWidget(self.btn_auto_enhance)

        self.lbl_skin_smooth = QLabel(tr("slider_skin_smooth", self.current_lang))
        self.slider_skin_smooth = QSlider(Qt.Horizontal)
        self.slider_skin_smooth.setRange(0, 100)
        self.slider_skin_smooth.setValue(40)
        self.slider_skin_smooth.valueChanged.connect(self._on_enhancement_slider_changed)
        g_enh_layout.addWidget(self.lbl_skin_smooth)
        g_enh_layout.addWidget(self.slider_skin_smooth)

        self.lbl_blemish_removal = QLabel(tr("slider_blemish_removal", self.current_lang))
        self.slider_blemish_removal = QSlider(Qt.Horizontal)
        self.slider_blemish_removal.setRange(0, 100)
        self.slider_blemish_removal.setValue(50)
        self.slider_blemish_removal.valueChanged.connect(self._on_enhancement_slider_changed)
        g_enh_layout.addWidget(self.lbl_blemish_removal)
        g_enh_layout.addWidget(self.slider_blemish_removal)

        self.lbl_hair_refine = QLabel(tr("slider_hair_refine", self.current_lang))
        self.slider_hair_refine = QSlider(Qt.Horizontal)
        self.slider_hair_refine.setRange(0, 100)
        self.slider_hair_refine.setValue(30)
        self.slider_hair_refine.valueChanged.connect(self._on_enhancement_slider_changed)
        g_enh_layout.addWidget(self.lbl_hair_refine)
        g_enh_layout.addWidget(self.slider_hair_refine)

        self.lbl_skin_brighten = QLabel(tr("slider_skin_brighten", self.current_lang))
        self.slider_skin_brighten = QSlider(Qt.Horizontal)
        self.slider_skin_brighten.setRange(0, 100)
        self.slider_skin_brighten.setValue(30)
        self.slider_skin_brighten.valueChanged.connect(self._on_enhancement_slider_changed)
        g_enh_layout.addWidget(self.lbl_skin_brighten)
        g_enh_layout.addWidget(self.slider_skin_brighten)

        self.lbl_eye_clarity = QLabel(tr("slider_eye_clarity", self.current_lang))
        self.slider_eye_clarity = QSlider(Qt.Horizontal)
        self.slider_eye_clarity.setRange(0, 100)
        self.slider_eye_clarity.setValue(25)
        self.slider_eye_clarity.valueChanged.connect(self._on_enhancement_slider_changed)
        g_enh_layout.addWidget(self.lbl_eye_clarity)
        g_enh_layout.addWidget(self.slider_eye_clarity)

        layout.addWidget(self.group_enhancement)

        # 3. Printer Color & Sharpness Adjustments
        self.group_color = QGroupBox(tr("sec_color_adjust", self.current_lang))
        g2_layout = QVBoxLayout(self.group_color)
        g2_layout.setSpacing(6)

        self.lbl_brightness = QLabel(tr("slider_brightness", self.current_lang))
        self.slider_brightness = QSlider(Qt.Horizontal)
        self.slider_brightness.setRange(-50, 50)
        self.slider_brightness.setValue(0)
        self.slider_brightness.valueChanged.connect(self._on_color_adjust_slider_changed)
        g2_layout.addWidget(self.lbl_brightness)
        g2_layout.addWidget(self.slider_brightness)

        self.lbl_contrast = QLabel(tr("slider_contrast", self.current_lang))
        self.slider_contrast = QSlider(Qt.Horizontal)
        self.slider_contrast.setRange(-50, 50)
        self.slider_contrast.setValue(0)
        self.slider_contrast.valueChanged.connect(self._on_color_adjust_slider_changed)
        g2_layout.addWidget(self.lbl_contrast)
        g2_layout.addWidget(self.slider_contrast)

        self.lbl_sharpness = QLabel(tr("slider_sharpness", self.current_lang))
        self.slider_sharpness = QSlider(Qt.Horizontal)
        self.slider_sharpness.setRange(0, 100)
        self.slider_sharpness.setValue(15)  # slight print sharpening default
        self.slider_sharpness.valueChanged.connect(self._on_color_adjust_slider_changed)
        g2_layout.addWidget(self.lbl_sharpness)
        g2_layout.addWidget(self.slider_sharpness)

        layout.addWidget(self.group_color)
        layout.addStretch()

    def _on_enhancement_slider_changed(self):
        smooth = float(self.slider_skin_smooth.value()) / 100.0
        blemish = float(self.slider_blemish_removal.value()) / 100.0
        hair = float(self.slider_hair_refine.value()) / 100.0
        brighten = float(self.slider_skin_brighten.value()) / 100.0
        eye = float(self.slider_eye_clarity.value()) / 100.0
        self.enhancement_changed.emit(smooth, blemish, hair, brighten, eye)

    def set_enhancement_values(self, smooth: float, blemish: float, hair: float, brighten: float, eye: float):
        self.slider_skin_smooth.blockSignals(True)
        self.slider_blemish_removal.blockSignals(True)
        self.slider_hair_refine.blockSignals(True)
        self.slider_skin_brighten.blockSignals(True)
        self.slider_eye_clarity.blockSignals(True)

        self.slider_skin_smooth.setValue(int(smooth * 100))
        self.slider_blemish_removal.setValue(int(blemish * 100))
        self.slider_hair_refine.setValue(int(hair * 100))
        self.slider_skin_brighten.setValue(int(brighten * 100))
        self.slider_eye_clarity.setValue(int(eye * 100))

        self.slider_skin_smooth.blockSignals(False)
        self.slider_blemish_removal.blockSignals(False)
        self.slider_hair_refine.blockSignals(False)
        self.slider_skin_brighten.blockSignals(False)
        self.slider_eye_clarity.blockSignals(False)

    def _on_align_slider_changed(self):
        zoom = self.slider_zoom.value() / 100.0
        x_off = self.slider_x.value() / 100.0
        y_off = self.slider_y.value() / 100.0
        tilt = float(self.slider_tilt.value())
        self.align_changed.emit(zoom, x_off, y_off, tilt)

    def _on_reset_align(self):
        self.slider_zoom.setValue(100)
        self.slider_x.setValue(0)
        self.slider_y.setValue(0)
        self.slider_tilt.setValue(0)
        self.reset_align_requested.emit()

    def _on_color_adjust_slider_changed(self):
        brightness = float(self.slider_brightness.value())
        contrast = float(self.slider_contrast.value())
        sharpness = float(self.slider_sharpness.value())
        self.color_adjust_changed.emit(brightness, contrast, sharpness)

    # =========================================================================
    # Tab 2: Studio Background & Attire Swapper
    # =========================================================================
    def _build_tab2_bg_attire(self, layout: QVBoxLayout):
        # 1. Background Selection
        self.group_bg = QGroupBox(tr("sec_background", self.current_lang))
        bg_layout = QVBoxLayout(self.group_bg)
        bg_layout.setSpacing(8)

        swatch_layout = QHBoxLayout()
        swatch_layout.setSpacing(5)

        self.btn_swatch_blue = self._create_swatch_button("#1A56DB", "Studio Blue")
        self.btn_swatch_sky = self._create_swatch_button("#3B82F6", "Sky Blue")
        self.btn_swatch_white = self._create_swatch_button("#FFFFFF", "Pure White")
        self.btn_swatch_red = self._create_swatch_button("#DC2626", "Document Red")
        self.btn_swatch_grey = self._create_swatch_button("#9CA3AF", "Studio Grey")

        # Custom RGB Picker
        self.btn_swatch_custom = QPushButton("🎨", self)
        self.btn_swatch_custom.setFixedSize(30, 30)
        self.btn_swatch_custom.setToolTip(tr("bg_custom", self.current_lang))
        self.btn_swatch_custom.clicked.connect(self._on_pick_custom_color)

        # Transparent PNG
        self.btn_swatch_trans = QPushButton("🏁", self)
        self.btn_swatch_trans.setFixedSize(30, 30)
        self.btn_swatch_trans.setToolTip(tr("bg_transparent", self.current_lang))
        self.btn_swatch_trans.clicked.connect(lambda: self.bg_color_changed.emit(None))

        swatch_layout.addWidget(self.btn_swatch_blue)
        swatch_layout.addWidget(self.btn_swatch_sky)
        swatch_layout.addWidget(self.btn_swatch_white)
        swatch_layout.addWidget(self.btn_swatch_red)
        swatch_layout.addWidget(self.btn_swatch_grey)
        swatch_layout.addWidget(self.btn_swatch_custom)
        swatch_layout.addWidget(self.btn_swatch_trans)
        swatch_layout.addStretch()
        bg_layout.addLayout(swatch_layout)

        # AI Engine Quick Switcher (Local Offline & Online Cloud)
        self.lbl_ai_engine = QLabel("🤖 ម៉ាស៊ីន AI កាត់ផ្ទៃ (Subject, Hair & Shirt):")
        self.lbl_ai_engine.setObjectName("SubText")
        bg_layout.addWidget(self.lbl_ai_engine)

        self.combo_ai_engine = QComboBox()
        self._populate_ai_engine_combo()
        self.combo_ai_engine.currentIndexChanged.connect(self._on_ai_engine_combo_changed)
        bg_layout.addWidget(self.combo_ai_engine)

        ai_btn_row = QHBoxLayout()
        ai_btn_row.setSpacing(6)

        self.btn_recut_bg = QPushButton("✂️ កាត់ Background ឡើងវិញ", self)
        self.btn_recut_bg.setObjectName("SecondaryCTA")
        self.btn_recut_bg.setToolTip("Re-run AI Background Removal with selected Local/Online engine")
        self.btn_recut_bg.clicked.connect(self.recut_bg_requested.emit)

        self.btn_api_settings = QPushButton("⚙️ Fetch AI / API Keys", self)
        self.btn_api_settings.setObjectName("SecondaryCTA")
        self.btn_api_settings.clicked.connect(self.api_settings_requested.emit)

        ai_btn_row.addWidget(self.btn_recut_bg, 1)
        ai_btn_row.addWidget(self.btn_api_settings, 1)
        bg_layout.addLayout(ai_btn_row)

        # Primary AI Enhance CTA Button
        self.btn_generate = QPushButton(tr("btn_generate", self.current_lang))
        self.btn_generate.setObjectName("PrimaryCTA")
        self.btn_generate.clicked.connect(self.generate_requested.emit)
        bg_layout.addWidget(self.btn_generate)

        # Progress bar & Cancel button
        self.progress_container = QWidget()
        prog_layout = QVBoxLayout(self.progress_container)
        prog_layout.setContentsMargins(0, 0, 0, 0)
        prog_layout.setSpacing(4)

        self.progress_bar = QProgressBar()
        self.progress_bar.setRange(0, 100)
        self.progress_bar.setValue(0)
        prog_layout.addWidget(self.progress_bar)

        self.lbl_progress_status = QLabel(tr("processing_time", self.current_lang))
        self.lbl_progress_status.setObjectName("SubText")
        prog_layout.addWidget(self.lbl_progress_status)

        self.btn_cancel = QPushButton(tr("btn_cancel", self.current_lang))
        self.btn_cancel.setObjectName("DangerCTA")
        self.btn_cancel.clicked.connect(self.cancel_requested.emit)
        prog_layout.addWidget(self.btn_cancel)

        bg_layout.addWidget(self.progress_container)
        self.progress_container.setVisible(False)

        layout.addWidget(self.group_bg)

        # 2. Subject Mode & Live Real-Outfit Try-On Gallery
        self.group_subject = QGroupBox(tr("sec_subject_outfit", self.current_lang))
        sub_layout = QVBoxLayout(self.group_subject)
        sub_layout.setSpacing(6)

        mode_layout = QHBoxLayout()
        self.mode_group = QButtonGroup(self)
        self.radio_adult = QRadioButton(tr("mode_adult", self.current_lang))
        self.radio_child = QRadioButton(tr("mode_child", self.current_lang))
        self.radio_adult.setChecked(True)

        self.mode_group.addButton(self.radio_adult, 0)
        self.mode_group.addButton(self.radio_child, 1)
        self.mode_group.buttonClicked.connect(self._on_mode_changed)

        mode_layout.addWidget(self.radio_adult)
        mode_layout.addWidget(self.radio_child)
        sub_layout.addLayout(mode_layout)

        # Live Try-On Header & Category Filter
        self.lbl_tryon_header = QLabel("👔 រើសអាវពិតសាកលើរូបភាព (Live Outfit Try-On):")
        self.lbl_tryon_header.setObjectName("SubText")
        sub_layout.addWidget(self.lbl_tryon_header)

        self.combo_outfit_cat = QComboBox()
        self.combo_outfit_cat.addItem("✨ ទាំងអស់ (All Real Outfits)", "all")
        self.combo_outfit_cat.addItem("👔 អាវធំបុរស (Men's Suits)", "mens_suits")
        self.combo_outfit_cat.addItem("👕 អាវសឺមីបុរស (Men's Shirts)", "mens_shirts")
        self.combo_outfit_cat.addItem("👗 អាវធំស្ត្រី (Women's Blazers)", "womens_blazers")
        self.combo_outfit_cat.addItem("🌸 អាវប៉ាក់ & នារី (Khmer & Women)", "womens_khmer")
        self.combo_outfit_cat.currentIndexChanged.connect(self._refresh_inline_outfit_grid)
        sub_layout.addWidget(self.combo_outfit_cat)

        # 1-Click Quick Try-On Stepper (Prev / Original / Next)
        stepper_row = QHBoxLayout()
        stepper_row.setSpacing(4)
        self.btn_outfit_prev = QPushButton("◀ អាវមុន")
        self.btn_outfit_prev.setObjectName("SecondaryCTA")
        self.btn_outfit_prev.clicked.connect(lambda: self._step_outfit(-1))

        self.btn_outfit_orig = QPushButton("🚫 អាវដើម")
        self.btn_outfit_orig.setObjectName("SecondaryCTA")
        self.btn_outfit_orig.clicked.connect(lambda: self.select_outfit("original", "", "អាវដើម (Original)"))

        self.btn_outfit_next = QPushButton("អាវបន្ទាប់ ▶")
        self.btn_outfit_next.setObjectName("SecondaryCTA")
        self.btn_outfit_next.clicked.connect(lambda: self._step_outfit(1))

        stepper_row.addWidget(self.btn_outfit_prev)
        stepper_row.addWidget(self.btn_outfit_orig)
        stepper_row.addWidget(self.btn_outfit_next)
        sub_layout.addLayout(stepper_row)

        # Inline Clickable Real Outfit Thumbnail Gallery (3 columns)
        self.outfit_gallery_scroll = QScrollArea()
        self.outfit_gallery_scroll.setWidgetResizable(True)
        self.outfit_gallery_scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.outfit_gallery_scroll.setFixedHeight(210)
        self.outfit_gallery_scroll.setStyleSheet(
            "QScrollArea { background-color: #14171D; border: 1px solid #282E39; border-radius: 6px; }"
        )
        self._inline_outfit_buttons: Dict[str, QPushButton] = {}
        self._filtered_outfit_items: List[Dict[str, Any]] = []
        self._refresh_inline_outfit_grid()
        sub_layout.addWidget(self.outfit_gallery_scroll)

        self.lbl_active_outfit = QLabel("កំពុងប្រើ: អាវដើម (Original)")
        self.lbl_active_outfit.setStyleSheet("color: #38BDF8; font-size: 11px; font-weight: bold;")
        self.lbl_active_outfit.setWordWrap(True)
        sub_layout.addWidget(self.lbl_active_outfit)

        # Full Try-On Gallery & Upload Custom PNG Row
        outfit_act_row = QHBoxLayout()
        outfit_act_row.setSpacing(6)
        self.btn_browse_catalog = QPushButton("👔 បើកផ្ទាំងសាកអាវធំ", self)
        self.btn_browse_catalog.setObjectName("PrimaryCTA")
        self.btn_browse_catalog.clicked.connect(self.browse_catalog_requested.emit)

        self.btn_upload_outfit = QPushButton("+ PNG ផ្ទាល់ខ្លួន", self)
        self.btn_upload_outfit.setObjectName("SecondaryCTA")
        self.btn_upload_outfit.clicked.connect(self._on_upload_custom_outfit)

        outfit_act_row.addWidget(self.btn_browse_catalog, 1)
        outfit_act_row.addWidget(self.btn_upload_outfit, 1)
        sub_layout.addLayout(outfit_act_row)

        # Attire Fine-Tuning Sliders (Y, X, Scale, Shoulder Width + Reset)
        self.lbl_outfit_y = QLabel("រំកិលអាវ ឡើង/ចុះ (Y Offset):")
        self.slider_outfit_y = QSlider(Qt.Horizontal)
        self.slider_outfit_y.setRange(-60, 60)
        self.slider_outfit_y.setValue(0)
        self.slider_outfit_y.valueChanged.connect(self._on_outfit_tune_slider_changed)
        sub_layout.addWidget(self.lbl_outfit_y)
        sub_layout.addWidget(self.slider_outfit_y)

        self.lbl_outfit_x = QLabel("រំកិលអាវ ឆ្វេង/ស្ដាំ (X Offset):")
        self.slider_outfit_x = QSlider(Qt.Horizontal)
        self.slider_outfit_x.setRange(-50, 50)
        self.slider_outfit_x.setValue(0)
        self.slider_outfit_x.valueChanged.connect(self._on_outfit_tune_slider_changed)
        sub_layout.addWidget(self.lbl_outfit_x)
        sub_layout.addWidget(self.slider_outfit_x)

        self.lbl_outfit_scale = QLabel("ទំហំអាវ (Size Scale):")
        self.slider_outfit_scale = QSlider(Qt.Horizontal)
        self.slider_outfit_scale.setRange(65, 145)
        self.slider_outfit_scale.setValue(100)
        self.slider_outfit_scale.valueChanged.connect(self._on_outfit_tune_slider_changed)
        sub_layout.addWidget(self.lbl_outfit_scale)
        sub_layout.addWidget(self.slider_outfit_scale)

        self.lbl_outfit_width = QLabel("ទទឹងស្មា (Shoulder Width):")
        self.slider_outfit_width = QSlider(Qt.Horizontal)
        self.slider_outfit_width.setRange(70, 140)
        self.slider_outfit_width.setValue(100)
        self.slider_outfit_width.valueChanged.connect(self._on_outfit_tune_slider_changed)
        sub_layout.addWidget(self.lbl_outfit_width)
        sub_layout.addWidget(self.slider_outfit_width)

        self.btn_reset_outfit_fit = QPushButton("🔄 កំណត់ទីតាំងអាវដើមវិញ (Reset Fit)")
        self.btn_reset_outfit_fit.setObjectName("SecondaryCTA")
        self.btn_reset_outfit_fit.clicked.connect(self._on_reset_outfit_fit)
        sub_layout.addWidget(self.btn_reset_outfit_fit)

        # Child controls
        self.child_controls_container = QWidget()
        child_layout = QVBoxLayout(self.child_controls_container)
        child_layout.setContentsMargins(0, 0, 0, 0)
        child_layout.setSpacing(4)

        self.lbl_makeup = QLabel(tr("child_makeup", self.current_lang))
        self.slider_makeup = QSlider(Qt.Horizontal)
        self.slider_makeup.setRange(0, 100)
        self.slider_makeup.setValue(20)
        self.slider_makeup.valueChanged.connect(self._on_retouch_slider_changed)
        child_layout.addWidget(self.lbl_makeup)
        child_layout.addWidget(self.slider_makeup)

        self.lbl_rosy = QLabel(tr("child_rosy", self.current_lang))
        self.slider_rosy = QSlider(Qt.Horizontal)
        self.slider_rosy.setRange(0, 100)
        self.slider_rosy.setValue(35)
        self.slider_rosy.valueChanged.connect(self._on_retouch_slider_changed)
        child_layout.addWidget(self.lbl_rosy)
        child_layout.addWidget(self.slider_rosy)

        sub_layout.addWidget(self.child_controls_container)
        self.child_controls_container.setVisible(False)

        layout.addWidget(self.group_subject)
        layout.addStretch()

    def _populate_ai_engine_combo(self):
        from rz_studio.core.config_manager import config_manager
        self.combo_ai_engine.blockSignals(True)
        self.combo_ai_engine.clear()
        items = [
            ("✨ Local: Smart Portrait (មនុស្ស+សក់+អាវ)", ("local", "smart_ensemble")),
            ("💎 Local: BiRefNet-Lite (1024px សក់ & អាវ)", ("local", "birefnet_lite")),
            ("🎯 Local: BRIA RMBG-1.4 (1024px ច្បាស់)", ("local", "rmbg_1_4")),
            ("⚡ Local: Hivision MODNet (លឿន Low-Spec)", ("local", "hivision_modnet")),
            ("🌐 Auto Hybrid (Online API → Local AI)", ("auto_hybrid", config_manager.local_ai_model)),
            ("☁️ Online: Remove.bg API", ("remove_bg", config_manager.local_ai_model)),
            ("📸 Online: PhotoRoom API", ("photoroom", config_manager.local_ai_model)),
            ("🎨 Online: Clipdrop API", ("clipdrop", config_manager.local_ai_model)),
            ("🚀 Online: Google Gemini API", ("gemini", config_manager.local_ai_model)),
            ("🧩 Online: withoutBG API", ("withoutbg", config_manager.local_ai_model)),
            ("🤗 Online: HuggingFace API", ("huggingface", config_manager.local_ai_model)),
        ]
        for label, data in items:
            self.combo_ai_engine.addItem(label, data)
        self.sync_ai_engine_selector()
        self.combo_ai_engine.blockSignals(False)

    def sync_ai_engine_selector(self):
        """Sync dropdown with persisted config_manager values."""
        from rz_studio.core.config_manager import config_manager
        prov = config_manager.active_ai_provider
        loc = config_manager.local_ai_model
        self.combo_ai_engine.blockSignals(True)
        matched = -1
        for i in range(self.combo_ai_engine.count()):
            p_val, l_val = self.combo_ai_engine.itemData(i)
            if prov == "local" and p_val == "local" and l_val == loc:
                matched = i
                break
            if prov != "local" and p_val == prov:
                matched = i
                break
        if matched >= 0:
            self.combo_ai_engine.setCurrentIndex(matched)
        else:
            self.combo_ai_engine.setCurrentIndex(0)
        self.combo_ai_engine.blockSignals(False)

    def _on_ai_engine_combo_changed(self):
        data = self.combo_ai_engine.currentData()
        if not data:
            return
        prov, loc = data
        from rz_studio.core.config_manager import config_manager
        config_manager.active_ai_provider = prov
        if prov == "local" and loc:
            config_manager.local_ai_model = loc
        self.ai_engine_changed.emit(prov, loc or config_manager.local_ai_model)

    def _create_swatch_button(self, hex_color: str, name: str) -> QPushButton:
        btn = QPushButton()
        btn.setFixedSize(30, 30)
        btn.setToolTip(name)
        border = "2px solid #3B82F6" if hex_color == "#1A56DB" else "1px solid #4B5563"
        btn.setStyleSheet(f"""
            QPushButton {{
                background-color: {hex_color};
                border: {border};
                border-radius: 15px;
            }}
            QPushButton:hover {{
                border: 2px solid #60A5FA;
            }}
        """)
        btn.clicked.connect(lambda: self._select_swatch(hex_color))
        return btn

    def _select_swatch(self, hex_color: str):
        c = QColor(hex_color)
        self.selected_bg_rgb = (c.red(), c.green(), c.blue())
        self.bg_color_changed.emit(self.selected_bg_rgb)

    def _on_pick_custom_color(self):
        c = QColorDialog.getColor(QColor(26, 86, 219), self, "Select Background Color")
        if c.isValid():
            self.selected_bg_rgb = (c.red(), c.green(), c.blue())
            self.bg_color_changed.emit(self.selected_bg_rgb)

    def _refresh_inline_outfit_grid(self):
        """Populate the inline 3-column photographic outfit try-on thumbnail gallery."""
        from pathlib import Path
        from PyQt5.QtGui import QIcon, QPixmap
        from PyQt5.QtCore import QSize
        from rz_studio.core.asset_generator import build_catalog_definitions

        cat = self.combo_outfit_cat.currentData() if hasattr(self, "combo_outfit_cat") else "all"
        catalog = build_catalog_definitions()
        items = catalog if cat == "all" else [i for i in catalog if i["category"] == cat]
        self._filtered_outfit_items = items
        self._inline_outfit_buttons.clear()

        container = QWidget()
        grid = QGridLayout(container)
        grid.setContentsMargins(6, 6, 6, 6)
        grid.setSpacing(6)

        cols = 3
        for idx, item in enumerate(items):
            btn = QPushButton()
            btn.setFixedSize(82, 82)
            btn.setCursor(Qt.PointingHandCursor)
            title = item["title_km"] if self.current_lang == LANG_KM else item["title_en"]
            btn.setToolTip(f"{item['title_km']}\n{item['title_en']}")
            fpath = item.get("path", "")
            if fpath and Path(fpath).exists():
                pix = QPixmap(fpath).scaled(70, 70, Qt.KeepAspectRatio, Qt.SmoothTransformation)
                btn.setIcon(QIcon(pix))
                btn.setIconSize(QSize(70, 70))
            btn.clicked.connect(
                lambda checked=False, oid=item["id"], p=fpath, t=title: self.select_outfit(oid, p, t)
            )
            grid.addWidget(btn, idx // cols, idx % cols)
            self._inline_outfit_buttons[item["id"]] = btn

        grid.setRowStretch((len(items) // cols) + 1, 1)
        self.outfit_gallery_scroll.setWidget(container)
        self._update_inline_outfit_highlights()

    def _update_inline_outfit_highlights(self):
        for oid, btn in self._inline_outfit_buttons.items():
            if oid == self.selected_outfit_id:
                btn.setStyleSheet(
                    "QPushButton { background-color: #1E3A5F; border: 2px solid #38BDF8; border-radius: 6px; padding: 2px; }"
                )
            else:
                btn.setStyleSheet(
                    "QPushButton { background-color: #1F242D; border: 1px solid #2F3642; border-radius: 6px; padding: 2px; }"
                    "QPushButton:hover { background-color: #2A313D; border: 2px solid #3B82F6; }"
                )

    def select_outfit(self, outfit_id: str, outfit_path: str = "", title: str = ""):
        """Select and immediately emit outfit_changed for instant live try-on."""
        self.selected_outfit_id = outfit_id
        self.custom_outfit_path = outfit_path or None
        self._update_inline_outfit_highlights()
        if hasattr(self, "lbl_active_outfit"):
            if outfit_id == "original":
                txt = "កំពុងប្រើ: អាវដើម (Original)" if self.current_lang == LANG_KM else "Active: Keep Original"
            else:
                txt = f"👔 កំពុងសាក: {title}" if self.current_lang == LANG_KM else f"👔 Trying On: {title}"
            self.lbl_active_outfit.setText(txt)
        self.outfit_changed.emit(outfit_id, outfit_path or "")

    def _step_outfit(self, delta: int):
        """Flip forward/backward through real photographic outfits live on the portrait."""
        items = self._filtered_outfit_items
        if not items:
            return
        ids = [i["id"] for i in items]
        if self.selected_outfit_id in ids:
            next_idx = (ids.index(self.selected_outfit_id) + delta) % len(items)
        else:
            next_idx = 0 if delta > 0 else len(items) - 1
        chosen = items[next_idx]
        title = chosen["title_km"] if self.current_lang == LANG_KM else chosen["title_en"]
        self.select_outfit(chosen["id"], chosen.get("path", ""), title)

    def _on_mode_changed(self):
        self.is_child_mode = self.radio_child.isChecked()
        self.child_controls_container.setVisible(self.is_child_mode)
        self.mode_changed.emit(self.is_child_mode)
        self._on_retouch_slider_changed()

    def _on_upload_custom_outfit(self):
        path, _ = QFileDialog.getOpenFileName(
            self,
            "Upload Custom Attire (PNG with Alpha)",
            "",
            "Transparent PNG (*.png)",
        )
        if path:
            from pathlib import Path
            self.select_outfit("custom", path, Path(path).stem)

    def _on_outfit_tune_slider_changed(self):
        x_off = float(self.slider_outfit_x.value()) / 100.0
        y_off = float(self.slider_outfit_y.value()) / 100.0
        scale = float(self.slider_outfit_scale.value()) / 100.0
        width_scale = float(self.slider_outfit_width.value()) / 100.0
        self.outfit_tune_changed.emit(x_off, y_off, scale, width_scale)

    def _on_reset_outfit_fit(self):
        self.slider_outfit_x.blockSignals(True)
        self.slider_outfit_y.blockSignals(True)
        self.slider_outfit_scale.blockSignals(True)
        self.slider_outfit_width.blockSignals(True)
        self.slider_outfit_x.setValue(0)
        self.slider_outfit_y.setValue(0)
        self.slider_outfit_scale.setValue(100)
        self.slider_outfit_width.setValue(100)
        self.slider_outfit_x.blockSignals(False)
        self.slider_outfit_y.blockSignals(False)
        self.slider_outfit_scale.blockSignals(False)
        self.slider_outfit_width.blockSignals(False)
        self._on_outfit_tune_slider_changed()

    def _on_retouch_slider_changed(self):
        brighten = self.slider_skin_brighten.value() / 100.0 if hasattr(self, "slider_skin_brighten") else 0.30
        makeup = self.slider_makeup.value() / 100.0 if self.is_child_mode else 0.0
        rosy = self.slider_rosy.value() / 100.0 if self.is_child_mode else 0.0
        self.retouch_changed.emit(brighten, makeup, rosy)

    # =========================================================================
    # Tab 3: Print & 8-Photo Card Setup
    # =========================================================================
    def _build_tab3_print_sheets(self, layout: QVBoxLayout):
        # 1. 1-Click Fast Presets
        quick_layout = QHBoxLayout()
        quick_layout.setSpacing(4)

        self.btn_preset_student = QPushButton(tr("preset_student", self.current_lang))
        self.btn_preset_student.setObjectName("SecondaryCTA")
        self.btn_preset_student.clicked.connect(lambda: self._apply_fast_preset("student"))

        self.btn_preset_passport = QPushButton(tr("preset_passport", self.current_lang))
        self.btn_preset_passport.setObjectName("SecondaryCTA")
        self.btn_preset_passport.clicked.connect(lambda: self._apply_fast_preset("passport"))

        self.btn_preset_work = QPushButton(tr("preset_work", self.current_lang))
        self.btn_preset_work.setObjectName("SecondaryCTA")
        self.btn_preset_work.clicked.connect(lambda: self._apply_fast_preset("work"))

        quick_layout.addWidget(self.btn_preset_student)
        quick_layout.addWidget(self.btn_preset_passport)
        quick_layout.addWidget(self.btn_preset_work)
        layout.addLayout(quick_layout)

        # 2. Print Sizing & Sheet Group
        self.group_print = QGroupBox(tr("sec_print", self.current_lang))
        p_layout = QVBoxLayout(self.group_print)
        p_layout.setSpacing(8)

        self.combo_size = QComboBox()
        self.combo_size.addItem(tr("size_card_8_3x4", self.current_lang), "card_8_3x4")
        self.combo_size.addItem(tr("size_card_4_4x6", self.current_lang), "card_4_4x6")
        self.combo_size.addItem(tr("size_card_id_4r", self.current_lang), "card_id_4r")
        self.combo_size.addItem(tr("size_card_visa_4r", self.current_lang), "card_visa_4r")
        self.combo_size.addItem(tr("size_3x4", self.current_lang), "3x4")
        self.combo_size.addItem(tr("size_4x6", self.current_lang), "4x6")
        self.combo_size.addItem(tr("size_single", self.current_lang), "single_cut")
        self.combo_size.addItem(tr("size_visa_2x2", self.current_lang), "visa_2x2")
        self.combo_size.addItem(tr("size_badge_cr80", self.current_lang), "badge_cr80")
        self.combo_size.addItem(tr("size_business_card", self.current_lang), "business_card")
        self.combo_size.addItem(tr("size_a4_grid", self.current_lang), "a4_grid")
        self.combo_size.addItem(tr("size_a3_x3", self.current_lang), "a3_x3")
        self.combo_size.addItem(tr("size_a3_x4", self.current_lang), "a3_x4")
        self.combo_size.addItem(tr("size_a3_x5", self.current_lang), "a3_x5")
        self.combo_size.setCurrentIndex(0)  # Default: Auto 8-Photo Card 4R!
        self.combo_size.currentIndexChanged.connect(self._on_print_settings_changed)
        p_layout.addWidget(self.combo_size)

        # Options: Cut Lines, White Border & Studio Backdrop Lighting
        self.chk_cut_lines = QCheckBox(tr("opt_cut_lines", self.current_lang))
        self.chk_cut_lines.setChecked(True)
        self.chk_cut_lines.toggled.connect(self._on_print_settings_changed)
        p_layout.addWidget(self.chk_cut_lines)

        self.chk_white_border = QCheckBox(tr("opt_white_border", self.current_lang))
        self.chk_white_border.setChecked(True)
        self.chk_white_border.toggled.connect(self._on_print_settings_changed)
        p_layout.addWidget(self.chk_white_border)

        self.chk_studio_lighting = QCheckBox(tr("opt_studio_lighting", self.current_lang))
        self.chk_studio_lighting.setChecked(True)
        self.chk_studio_lighting.toggled.connect(self.studio_lighting_toggled.emit)
        p_layout.addWidget(self.chk_studio_lighting)

        # DPI Selector
        self.combo_dpi = QComboBox()
        self.combo_dpi.addItem(tr("dpi_standard", self.current_lang), 300)
        self.combo_dpi.addItem(tr("dpi_high", self.current_lang), 600)
        self.combo_dpi.currentIndexChanged.connect(self._on_print_settings_changed)
        p_layout.addWidget(self.combo_dpi)

        layout.addWidget(self.group_print)
        layout.addStretch()

    def _apply_fast_preset(self, preset_type: str):
        if preset_type == "student":
            self.combo_size.setCurrentIndex(0)  # 8-Photo 3x4
            self.radio_child.setChecked(True)
            self._on_mode_changed()
            self._select_swatch("#1A56DB")
        elif preset_type == "passport":
            self.combo_size.setCurrentIndex(1)  # 4-Photo 4x6
            self.radio_adult.setChecked(True)
            self._on_mode_changed()
            self._select_swatch("#FFFFFF")
        elif preset_type == "work":
            self.combo_size.setCurrentIndex(1)  # 4-Photo 4x6
            self.radio_adult.setChecked(True)
            self._on_mode_changed()
            self._select_swatch("#1A56DB")
        self.preset_selected.emit(preset_type)

    def _on_print_settings_changed(self):
        size_data = self.combo_size.currentData()
        dpi = self.combo_dpi.currentData() or 300
        cols = 4
        size_key = "3x4"
        cut_lines = self.chk_cut_lines.isChecked()
        white_border = self.chk_white_border.isChecked()

        if size_data == "card_8_3x4":
            size_key = "3x4"
            cols = 4
        elif size_data == "card_4_4x6":
            size_key = "4x6"
            cols = 2
        elif size_data == "a4_grid":
            size_key = "3x4"
            cols = 4
        elif size_data == "a3_x3":
            size_key = "4x6"
            cols = 3
        elif size_data == "a3_x4":
            size_key = "4x6"
            cols = 4
        elif size_data == "a3_x5":
            size_key = "3x4"
            cols = 5
        elif size_data in ("3x4", "4x6", "single_cut"):
            size_key = size_data
            cols = 4

        self.print_settings_changed.emit(size_data, cols, dpi, cut_lines, white_border)

    # =========================================================================
    # Sticky Footer: Fast Print & Export Actions
    # =========================================================================
    def _build_sticky_footer(self, main_layout: QVBoxLayout):
        footer_frame = QFrame(self)
        footer_frame.setObjectName("FooterFrame")
        footer_frame.setStyleSheet("""
            QFrame#FooterFrame {
                background-color: #171A1F;
                border-top: 1px solid #282E39;
                padding: 6px;
            }
        """)

        layout = QVBoxLayout(footer_frame)
        layout.setContentsMargins(6, 6, 6, 6)
        layout.setSpacing(6)

        # Main 8-Photo Card Export Button
        self.btn_export_card8 = QPushButton(tr("btn_export_card8", self.current_lang))
        self.btn_export_card8.setObjectName("SuccessCTA")
        self.btn_export_card8.clicked.connect(self.export_card8_requested.emit)
        layout.addWidget(self.btn_export_card8)

        # Quick Direct Actions: Direct Print (Ctrl+P) & Copy Image (Ctrl+C)
        quick_btns = QHBoxLayout()
        quick_btns.setSpacing(4)

        self.btn_print_direct = QPushButton(tr("btn_print_direct", self.current_lang))
        self.btn_print_direct.setObjectName("PrimaryCTA")
        self.btn_print_direct.clicked.connect(self.print_direct_requested.emit)

        self.btn_copy_clipboard = QPushButton(tr("btn_copy_clipboard", self.current_lang))
        self.btn_copy_clipboard.setObjectName("SecondaryCTA")
        self.btn_copy_clipboard.clicked.connect(self.copy_clipboard_requested.emit)

        quick_btns.addWidget(self.btn_print_direct)
        quick_btns.addWidget(self.btn_copy_clipboard)
        layout.addLayout(quick_btns)

        # Other exports row: Single Photo & Sheet
        export_row = QHBoxLayout()
        export_row.setSpacing(4)

        self.btn_export_photo = QPushButton(tr("btn_export_edited", self.current_lang))
        self.btn_export_photo.setObjectName("SecondaryCTA")
        self.btn_export_photo.clicked.connect(self.export_edited_requested.emit)

        self.btn_export_sheet = QPushButton(tr("btn_export_a3", self.current_lang))
        self.btn_export_sheet.setObjectName("SecondaryCTA")
        self.btn_export_sheet.clicked.connect(self.export_a3_requested.emit)

        export_row.addWidget(self.btn_export_photo)
        export_row.addWidget(self.btn_export_sheet)
        layout.addLayout(export_row)

        main_layout.addWidget(footer_frame)

    # =========================================================================
    # Progress & State Helpers
    # =========================================================================
    def set_processing_state(self, is_processing: bool):
        """Show or hide progress bar and toggle render button."""
        self.progress_container.setVisible(is_processing)
        self.btn_generate.setEnabled(not is_processing)
        if is_processing:
            self.progress_bar.setValue(0)

    def update_progress(self, pct: int, status_msg: str = ""):
        """Update progress bar value and status message."""
        self.progress_bar.setValue(pct)
        if status_msg:
            self.lbl_progress_status.setText(status_msg)

    def set_language(self, lang: str):
        """Update all bilingual strings across sections."""
        self.current_lang = lang

        # Header bar language button
        if hasattr(self, "btn_panel_lang"):
            if lang == LANG_KM:
                self.btn_panel_lang.setText("🌐 ភាសាខ្មែរ (KM)")
                self.lbl_inspector_title.setText("⚙️ ផ្ទាំងបញ្ជា (Controls)")
            else:
                self.btn_panel_lang.setText("🌐 English (EN)")
                self.lbl_inspector_title.setText("⚙️ Inspector Controls")

        # Tabs
        self.tabs.setTabText(0, tr("tab_face_retouch", lang))
        self.tabs.setTabText(1, tr("tab_bg_outfit", lang))
        self.tabs.setTabText(2, tr("tab_print_sheets", lang))

        # Tab 1
        self.group_face.setTitle(tr("sec_face_align", lang))
        self.btn_auto_detect.setText(tr("auto_detect_btn", lang))
        self.btn_rot_left.setText(tr("rotate_left", lang))
        self.btn_rot_right.setText(tr("rotate_right", lang))
        self.lbl_zoom.setText(tr("slider_zoom", lang))
        self.lbl_x.setText(tr("slider_offset_x", lang))
        self.lbl_y.setText(tr("slider_offset_y", lang))
        self.lbl_tilt.setText(tr("slider_tilt", lang))
        self.btn_reset_align.setText(tr("reset_align", lang))

        self.group_enhancement.setTitle(tr("sec_face_enhancement", lang))
        self.btn_auto_enhance.setText(tr("btn_auto_enhance", lang))
        self.lbl_skin_smooth.setText(tr("slider_skin_smooth", lang))
        self.lbl_blemish_removal.setText(tr("slider_blemish_removal", lang))
        self.lbl_hair_refine.setText(tr("slider_hair_refine", lang))
        self.lbl_skin_brighten.setText(tr("slider_skin_brighten", lang))
        self.lbl_eye_clarity.setText(tr("slider_eye_clarity", lang))

        self.group_color.setTitle(tr("sec_color_adjust", lang))
        self.lbl_brightness.setText(tr("slider_brightness", lang))
        self.lbl_contrast.setText(tr("slider_contrast", lang))
        self.lbl_sharpness.setText(tr("slider_sharpness", lang))

        # Tab 2
        self.group_bg.setTitle(tr("sec_background", lang))
        self.btn_generate.setText(tr("btn_generate", lang))
        self.btn_cancel.setText(tr("btn_cancel", lang))
        if hasattr(self, "lbl_ai_engine"):
            if lang == LANG_KM:
                self.lbl_ai_engine.setText("🤖 ម៉ាស៊ីន AI កាត់ផ្ទៃ (Subject, Hair & Shirt):")
                self.btn_recut_bg.setText("✂️ កាត់ Background ឡើងវិញ")
                self.btn_api_settings.setText("⚙️ Fetch AI / API Keys")
            else:
                self.lbl_ai_engine.setText("🤖 AI Remove BG Engine (People, Hair & Shirt):")
                self.btn_recut_bg.setText("✂️ Re-Cut BG (AI)")
                self.btn_api_settings.setText("⚙️ Fetch AI / API Keys")

        self.group_subject.setTitle(tr("sec_subject_outfit", lang))
        self.radio_adult.setText(tr("mode_adult", lang))
        self.radio_child.setText(tr("mode_child", lang))
        if hasattr(self, "lbl_tryon_header"):
            if lang == LANG_KM:
                self.lbl_tryon_header.setText("👔 រើសអាវពិតសាកលើរូបភាព (Live Outfit Try-On):")
                self.btn_outfit_prev.setText("◀ អាវមុន")
                self.btn_outfit_orig.setText("🚫 អាវដើម")
                self.btn_outfit_next.setText("អាវបន្ទាប់ ▶")
                self.btn_browse_catalog.setText("👔 បើកផ្ទាំងសាកអាវធំ")
                self.btn_upload_outfit.setText("+ PNG ផ្ទាល់ខ្លួន")
                self.lbl_outfit_y.setText("រំកិលអាវ ឡើង/ចុះ (Y Offset):")
                self.lbl_outfit_x.setText("រំកិលអាវ ឆ្វេង/ស្ដាំ (X Offset):")
                self.lbl_outfit_scale.setText("ទំហំអាវ (Size Scale):")
                self.lbl_outfit_width.setText("ទទឹងស្មា (Shoulder Width):")
                self.btn_reset_outfit_fit.setText("🔄 កំណត់ទីតាំងអាវដើមវិញ (Reset Fit)")
            else:
                self.lbl_tryon_header.setText("👔 Real Studio Outfit Live Try-On:")
                self.btn_outfit_prev.setText("◀ Prev")
                self.btn_outfit_orig.setText("🚫 Original")
                self.btn_outfit_next.setText("Next ▶")
                self.btn_browse_catalog.setText("👔 Full Try-On Gallery")
                self.btn_upload_outfit.setText("+ Custom PNG")
                self.lbl_outfit_y.setText("Move Outfit Up/Down (Y Offset):")
                self.lbl_outfit_x.setText("Move Outfit Left/Right (X Offset):")
                self.lbl_outfit_scale.setText("Outfit Size Scale:")
                self.lbl_outfit_width.setText("Shoulder Width:")
                self.btn_reset_outfit_fit.setText("🔄 Reset Outfit Position")
        self.lbl_makeup.setText(tr("child_makeup", lang))
        self.lbl_rosy.setText(tr("child_rosy", lang))

        # Tab 3
        self.btn_preset_student.setText(tr("preset_student", lang))
        self.btn_preset_passport.setText(tr("preset_passport", lang))
        self.btn_preset_work.setText(tr("preset_work", lang))

        self.group_print.setTitle(tr("sec_print", lang))
        self.combo_size.setItemText(0, tr("size_card_8_3x4", lang))
        self.combo_size.setItemText(1, tr("size_card_4_4x6", lang))
        self.combo_size.setItemText(2, tr("size_card_id_4r", lang))
        self.combo_size.setItemText(3, tr("size_card_visa_4r", lang))
        self.combo_size.setItemText(4, tr("size_3x4", lang))
        self.combo_size.setItemText(5, tr("size_4x6", lang))
        self.combo_size.setItemText(6, tr("size_single", lang))
        self.combo_size.setItemText(7, tr("size_visa_2x2", lang))
        self.combo_size.setItemText(8, tr("size_badge_cr80", lang))
        self.combo_size.setItemText(9, tr("size_business_card", lang))
        self.combo_size.setItemText(10, tr("size_a4_grid", lang))
        self.combo_size.setItemText(11, tr("size_a3_x3", lang))
        self.combo_size.setItemText(12, tr("size_a3_x4", lang))
        self.combo_size.setItemText(13, tr("size_a3_x5", lang))

        self.chk_cut_lines.setText(tr("opt_cut_lines", lang))
        self.chk_white_border.setText(tr("opt_white_border", lang))
        self.chk_studio_lighting.setText(tr("opt_studio_lighting", lang))

        self.combo_dpi.setItemText(0, tr("dpi_standard", lang))
        self.combo_dpi.setItemText(1, tr("dpi_high", lang))

        # Footer
        self.btn_export_card8.setText(tr("btn_export_card8", lang))
        self.btn_print_direct.setText(tr("btn_print_direct", lang))
        self.btn_copy_clipboard.setText(tr("btn_copy_clipboard", lang))
        self.btn_export_photo.setText(tr("btn_export_edited", lang))
        self.btn_export_sheet.setText(tr("btn_export_a3", lang))
