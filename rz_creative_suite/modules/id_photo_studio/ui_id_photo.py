"""
UI Interface for Module 1: RZ Studio — 30s AI ID Photo & A3 Print Utility.
Features:
- Interactive Before/After split-screen slider canvas with draggable vertical handle
- 3-pane layout: Quick Actions, Split Canvas, and Right Contextual Inspector
- Adult vs. Child Mode toggle with Child Soft Makeup & Rosy Tone sliders
- Attire/outfit selector gallery with custom PNG upload
- Background swatches (Blue, White, Red, Black, Custom)
- QThread background render worker with progress bar & cancel button
- Dual download (Single ID & Before/After Card) + A3 Multi-Up print export
- Cross-module handoff button: "Send to RZ Photo Editor →"
"""

import os
from pathlib import Path
from typing import Optional, Tuple
from PIL import Image
from PyQt5.QtCore import Qt, QPoint, QRect, pyqtSignal, QTimer
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QPixmap, QImage, QFont
from PyQt5.QtWidgets import (
    QWidget, QLabel, QPushButton, QVBoxLayout, QHBoxLayout, QGridLayout,
    QSlider, QComboBox, QFileDialog, QProgressBar, QFrame, QScrollArea,
    QColorDialog, QButtonGroup, QRadioButton
)

from rz_creative_suite.shared.i18n import tr, i18n
from rz_creative_suite.shared.widgets import ToastOverlay
from rz_creative_suite.shared.asset_init import get_assets_root
from rz_creative_suite.modules.id_photo_studio.id_processor import (
    IDPhotoProcessor, IDPhotoWorker, call_rz_studio_api
)


class BeforeAfterSplitCanvas(QWidget):
    """Interactive canvas with draggable vertical split line to compare Before & After."""
    split_changed = pyqtSignal(float)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._pixmap_before: Optional[QPixmap] = None
        self._pixmap_after: Optional[QPixmap] = None
        self._split_ratio: float = 0.5  # 0.0 to 1.0
        self._is_dragging_split: bool = False
        self.setMouseTracking(True)
        self.setMinimumSize(320, 400)

    def set_images(self, before: Optional[Image.Image], after: Optional[Image.Image]):
        self._pixmap_before = self._pil_to_qpixmap(before) if before else None
        self._pixmap_after = self._pil_to_qpixmap(after) if after else None
        self.update()

    def _pil_to_qpixmap(self, pil_img: Image.Image) -> QPixmap:
        img_rgba = pil_img.convert("RGBA")
        data = img_rgba.tobytes("raw", "RGBA")
        qimg = QImage(data, img_rgba.width, img_rgba.height, QImage.Format_RGBA8888)
        return QPixmap.fromImage(qimg)

    def mousePressEvent(self, event):
        if event.button() == Qt.LeftButton:
            handle_x = int(self.width() * self._split_ratio)
            if abs(event.pos().x() - handle_x) < 20:
                self._is_dragging_split = True
                self.setCursor(Qt.SplitHCursor)

    def mouseMoveEvent(self, event):
        handle_x = int(self.width() * self._split_ratio)
        if self._is_dragging_split:
            ratio = max(0.05, min(0.95, event.pos().x() / float(self.width())))
            self._split_ratio = ratio
            self.split_changed.emit(ratio)
            self.update()
        elif abs(event.pos().x() - handle_x) < 20:
            self.setCursor(Qt.SplitHCursor)
        else:
            self.setCursor(Qt.ArrowCursor)

    def mouseReleaseEvent(self, event):
        self._is_dragging_split = False
        self.setCursor(Qt.ArrowCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
        w, h = self.width(), self.height()

        # Canvas slate background
        painter.fillRect(0, 0, w, h, QColor("#0B0F19"))

        # Target display box for portrait (aspect ratio 3:4)
        box_h = int(h * 0.92)
        box_w = int(box_h * 0.75)
        bx = (w - box_w) // 2
        by = (h - box_h) // 2
        box_rect = QRect(bx, by, box_w, box_h)

        if not self._pixmap_before and not self._pixmap_after:
            painter.setPen(QColor("#64748B"))
            painter.setFont(QFont("Segoe UI", 13))
            painter.drawText(QRect(0, 0, w, h), Qt.AlignCenter, tr("drag_drop_hint"))
            return

        split_x = int(w * self._split_ratio)

        # 1. Draw "After" on right side
        if self._pixmap_after:
            painter.save()
            painter.setClipRect(QRect(split_x, 0, w - split_x, h))
            painter.drawPixmap(box_rect, self._pixmap_after)
            painter.restore()
        elif self._pixmap_before:
            painter.save()
            painter.setClipRect(QRect(split_x, 0, w - split_x, h))
            painter.drawPixmap(box_rect, self._pixmap_before)
            painter.restore()

        # 2. Draw "Before" on left side
        if self._pixmap_before:
            painter.save()
            painter.setClipRect(QRect(0, 0, split_x, h))
            painter.drawPixmap(box_rect, self._pixmap_before)
            painter.restore()

        # 3. Draggable Neon Divider Line
        painter.setPen(QPen(QColor("#38BDF8"), 3))
        painter.drawLine(split_x, by, split_x, by + box_h)

        # Divider handle circle
        handle_y = by + box_h // 2
        painter.setBrush(QBrush(QColor("#06B6D4")))
        painter.setPen(QPen(QColor("#FFFFFF"), 2))
        painter.drawEllipse(QPoint(split_x, handle_y), 14, 14)

        # Pills: Before / After labels
        painter.setFont(QFont("Segoe UI", 10, QFont.Bold))
        # Before tag
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(15, 23, 42, 200)))
        painter.drawRoundedRect(bx + 10, by + 10, 80, 24, 6, 6)
        painter.setPen(QColor("#38BDF8"))
        painter.drawText(QRect(bx + 10, by + 10, 80, 24), Qt.AlignCenter, tr("before_label"))

        # After tag
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(QColor(15, 23, 42, 200)))
        painter.drawRoundedRect(bx + box_w - 90, by + 10, 80, 24, 6, 6)
        painter.setPen(QColor("#10B981"))
        painter.drawText(QRect(bx + box_w - 90, by + 10, 80, 24), Qt.AlignCenter, tr("after_label"))


class IDPhotoStudioWidget(QWidget):
    """Module 1 complete studio layout with interactive slider, inspector, and handoff."""
    send_to_editor_signal = pyqtSignal(object)  # Emits PIL Image or QImage to Module 2
    send_to_imposition_signal = pyqtSignal(object)  # Emits PIL Image to Module 3 (Prepress)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.processor = IDPhotoProcessor()
        self.raw_image: Optional[Image.Image] = None
        self.edited_image: Optional[Image.Image] = None
        self.face_rect: Optional[Tuple[int, int, int, int]] = None
        self.tilt_angle: float = 0.0
        self.active_worker: Optional[IDPhotoWorker] = None

        # State settings
        self.current_bg_color: Tuple[int, int, int] = (45, 95, 175)  # Studio Blue
        self.is_child_mode: bool = False
        self.active_outfit_path: Optional[str] = None

        self._build_ui()
        i18n.language_changed.connect(self._retranslate_ui)

    def _build_ui(self):
        main_layout = QHBoxLayout(self)
        main_layout.setContentsMargins(12, 12, 12, 12)
        main_layout.setSpacing(14)

        # Center Column: Canvas & Before/After Slider
        center_col = QVBoxLayout()
        center_col.setSpacing(10)

        # Top Control Bar for Canvas
        top_bar = QHBoxLayout()
        self.btn_open = QPushButton(tr("open_image"))
        self.btn_open.setObjectName("btn_open")
        self.btn_open.setProperty("class", "primary_btn")
        self.btn_open.clicked.connect(self._open_image_dialog)
        top_bar.addWidget(self.btn_open)

        # Mode Radio: Adult vs. Child
        self.radio_adult = QRadioButton(tr("mode_adult"))
        self.radio_adult.setChecked(True)
        self.radio_adult.toggled.connect(self._on_mode_changed)
        self.radio_child = QRadioButton(tr("mode_child"))
        top_bar.addWidget(self.radio_adult)
        top_bar.addWidget(self.radio_child)
        top_bar.addStretch()

        # Cross-module handoff buttons
        self.btn_send_editor = QPushButton(tr("btn_send_to_editor"))
        self.btn_send_editor.setProperty("class", "accent_btn")
        self.btn_send_editor.clicked.connect(self._on_send_to_editor)
        self.btn_send_editor.setEnabled(False)
        top_bar.addWidget(self.btn_send_editor)

        self.btn_send_imposition = QPushButton(tr("btn_send_to_imposition"))
        self.btn_send_imposition.setProperty("class", "primary_btn")
        self.btn_send_imposition.clicked.connect(self._on_send_to_imposition)
        self.btn_send_imposition.setEnabled(False)
        top_bar.addWidget(self.btn_send_imposition)
        center_col.addLayout(top_bar)

        # Split Canvas
        self.canvas = BeforeAfterSplitCanvas()
        center_col.addWidget(self.canvas, stretch=1)

        # Bottom Render & Progress Bar
        self.progress_bar = QProgressBar()
        self.progress_bar.setVisible(False)
        self.progress_bar.setFixedHeight(14)
        center_col.addWidget(self.progress_bar)

        bottom_actions = QHBoxLayout()
        self.btn_generate = QPushButton(tr("btn_generate_id"))
        self.btn_generate.setProperty("class", "primary_btn")
        self.btn_generate.clicked.connect(self._start_render)
        self.btn_generate.setEnabled(False)

        self.btn_cancel = QPushButton(tr("btn_cancel_render"))
        self.btn_cancel.setProperty("class", "danger_btn")
        self.btn_cancel.clicked.connect(self._cancel_render)
        self.btn_cancel.setVisible(False)

        self.btn_download_single = QPushButton(tr("btn_download_edited"))
        self.btn_download_single.setProperty("class", "secondary_btn")
        self.btn_download_single.clicked.connect(self._download_single)
        self.btn_download_single.setEnabled(False)

        self.btn_download_card = QPushButton(tr("btn_download_before_after"))
        self.btn_download_card.setProperty("class", "secondary_btn")
        self.btn_download_card.clicked.connect(self._download_before_after_card)
        self.btn_download_card.setEnabled(False)

        self.btn_export_a3 = QPushButton(tr("btn_export_a3"))
        self.btn_export_a3.setProperty("class", "secondary_btn")
        self.btn_export_a3.clicked.connect(self._export_a3_sheet)
        self.btn_export_a3.setEnabled(False)

        bottom_actions.addWidget(self.btn_generate)
        bottom_actions.addWidget(self.btn_cancel)
        bottom_actions.addWidget(self.btn_download_single)
        bottom_actions.addWidget(self.btn_download_card)
        bottom_actions.addWidget(self.btn_export_a3)
        center_col.addLayout(bottom_actions)

        main_layout.addLayout(center_col, stretch=2)

        # Right Column: Contextual Inspector (310px)
        inspector_frame = QFrame()
        inspector_frame.setObjectName("inspector_panel")
        inspector_frame.setProperty("class", "card_panel")
        inspector_frame.setFixedWidth(310)
        inspector_layout = QVBoxLayout(inspector_frame)
        inspector_layout.setContentsMargins(10, 10, 10, 10)
        inspector_layout.setSpacing(10)

        scroll_area = QScrollArea()
        scroll_area.setWidgetResizable(True)
        scroll_content = QWidget()
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setSpacing(12)

        # 1. Alignment & Framing Sliders
        self.lbl_framing_title = QLabel(tr("label_face_framing"))
        self.lbl_framing_title.setStyleSheet("font-weight: bold; color: #38BDF8;")
        scroll_layout.addWidget(self.lbl_framing_title)

        self.slider_zoom, self.lbl_zoom = self._create_slider(tr("slider_zoom"), 50, 200, 100)
        self.slider_x, self.lbl_x = self._create_slider(tr("slider_x_offset"), -50, 50, 0)
        self.slider_y, self.lbl_y = self._create_slider(tr("slider_y_offset"), -50, 50, 0)
        self.slider_tilt, self.lbl_tilt = self._create_slider(tr("slider_tilt"), -25, 25, 0)

        scroll_layout.addLayout(self.lbl_zoom)
        scroll_layout.addLayout(self.lbl_x)
        scroll_layout.addLayout(self.lbl_y)
        scroll_layout.addLayout(self.lbl_tilt)

        # 2. Retouch & Skin Sliders
        lbl_retouch = QLabel(tr("retouch_blemish_smooth"))
        lbl_retouch.setStyleSheet("font-weight: bold; color: #38BDF8; margin-top: 6px;")
        scroll_layout.addWidget(lbl_retouch)

        self.slider_skin_bright, self.lbl_sb = self._create_slider(tr("retouch_skin_bright"), 0, 50, 15)
        self.slider_smooth, self.lbl_sm = self._create_slider(tr("retouch_blemish_smooth"), 0, 60, 20)
        self.slider_makeup, self.lbl_mu = self._create_slider(tr("retouch_child_makeup"), 0, 60, 0)
        self.slider_rosy, self.lbl_ro = self._create_slider(tr("retouch_rosy_tone"), 0, 60, 0)

        scroll_layout.addLayout(self.lbl_sb)
        scroll_layout.addLayout(self.lbl_sm)
        scroll_layout.addLayout(self.lbl_mu)
        scroll_layout.addLayout(self.lbl_ro)

        # 3. Background Color Swatches
        lbl_bg = QLabel(tr("bg_color_label"))
        lbl_bg.setStyleSheet("font-weight: bold; color: #38BDF8; margin-top: 6px;")
        scroll_layout.addWidget(lbl_bg)

        bg_swatches_layout = QHBoxLayout()
        self._add_color_swatch(bg_swatches_layout, (45, 95, 175), "#2D5FAF")   # Blue
        self._add_color_swatch(bg_swatches_layout, (255, 255, 255), "#FFFFFF") # White
        self._add_color_swatch(bg_swatches_layout, (190, 25, 25), "#BE1919")   # Red
        self._add_color_swatch(bg_swatches_layout, (25, 25, 25), "#191919")    # Black

        self.btn_custom_color = QPushButton(tr("color_custom"))
        self.btn_custom_color.clicked.connect(self._pick_custom_color)
        bg_swatches_layout.addWidget(self.btn_custom_color)
        scroll_layout.addLayout(bg_swatches_layout)

        # 4. Outfit Gallery Selector
        lbl_outfit = QLabel(tr("outfit_mens_suit"))
        lbl_outfit.setStyleSheet("font-weight: bold; color: #38BDF8; margin-top: 6px;")
        scroll_layout.addWidget(lbl_outfit)

        self.combo_outfits = QComboBox()
        self.combo_outfits.addItem(tr("outfit_original"), None)
        outfits_dir = get_assets_root() / "outfits"
        if (outfits_dir / "mens_suit.png").exists():
            self.combo_outfits.addItem(tr("outfit_mens_suit"), str(outfits_dir / "mens_suit.png"))
        if (outfits_dir / "womens_blazer.png").exists():
            self.combo_outfits.addItem(tr("outfit_womens_blazer"), str(outfits_dir / "womens_blazer.png"))
        if (outfits_dir / "school_uniform.png").exists():
            self.combo_outfits.addItem(tr("outfit_uniform"), str(outfits_dir / "school_uniform.png"))

        self.combo_outfits.currentIndexChanged.connect(self._on_outfit_changed)
        scroll_layout.addWidget(self.combo_outfits)

        self.btn_upload_outfit = QPushButton(tr("outfit_upload_custom"))
        self.btn_upload_outfit.clicked.connect(self._upload_custom_outfit)
        scroll_layout.addWidget(self.btn_upload_outfit)

        # 5. Print Layout & DPI Selector
        lbl_print = QLabel(tr("btn_export_a3"))
        lbl_print.setStyleSheet("font-weight: bold; color: #38BDF8; margin-top: 6px;")
        scroll_layout.addWidget(lbl_print)

        self.combo_id_size = QComboBox()
        self.combo_id_size.addItem(tr("size_3x4"), "3x4")
        self.combo_id_size.addItem(tr("size_4x6"), "4x6")
        self.combo_id_size.addItem(tr("size_2x2"), "2x2")
        scroll_layout.addWidget(self.combo_id_size)

        self.combo_a3_grid = QComboBox()
        self.combo_a3_grid.addItem(tr("a3_x3"), "a3_x3")
        self.combo_a3_grid.addItem(tr("a3_x4"), "a3_x4")
        self.combo_a3_grid.addItem(tr("a3_x5"), "a3_x5")
        scroll_layout.addWidget(self.combo_a3_grid)

        self.combo_dpi = QComboBox()
        self.combo_dpi.addItem(tr("dpi_300"), 300)
        self.combo_dpi.addItem(tr("dpi_600"), 600)
        scroll_layout.addWidget(self.combo_dpi)

        scroll_area.setWidget(scroll_content)
        inspector_layout.addWidget(scroll_area)
        main_layout.addWidget(inspector_frame)

    def _create_slider(self, label: str, min_v: int, max_v: int, default_v: int) -> Tuple[QSlider, QVBoxLayout]:
        layout = QVBoxLayout()
        layout.setSpacing(2)
        lbl = QLabel(f"{label}: {default_v}")
        slider = QSlider(Qt.Horizontal)
        slider.setRange(min_v, max_v)
        slider.setValue(default_v)
        slider.valueChanged.connect(lambda v: lbl.setText(f"{label}: {v}"))
        layout.addWidget(lbl)
        layout.addWidget(slider)
        return slider, layout

    def _add_color_swatch(self, layout: QHBoxLayout, rgb: Tuple[int, int, int], hex_str: str):
        btn = QPushButton()
        btn.setFixedSize(26, 26)
        btn.setStyleSheet(f"background-color: {hex_str}; border-radius: 13px; border: 2px solid #334155;")
        btn.clicked.connect(lambda: self._set_bg_color(rgb, btn))
        layout.addWidget(btn)

    def _set_bg_color(self, rgb: Tuple[int, int, int], btn: Optional[QPushButton] = None):
        self.current_bg_color = rgb
        ToastOverlay(self, f"Selected Background RGB: {rgb}")

    def _pick_custom_color(self):
        col = QColorDialog.getColor(QColor(*self.current_bg_color), self, "Select ID Background Color")
        if col.isValid():
            self._set_bg_color((col.red(), col.green(), col.blue()))

    def _on_mode_changed(self):
        self.is_child_mode = self.radio_child.isChecked()
        self.slider_makeup.setEnabled(self.is_child_mode)
        self.slider_rosy.setEnabled(self.is_child_mode)

    def _on_outfit_changed(self):
        self.active_outfit_path = self.combo_outfits.currentData()

    def _upload_custom_outfit(self):
        path, _ = QFileDialog.getOpenFileName(self, "Upload Transparent PNG Outfit", "", "PNG Files (*.png)")
        if path:
            name = Path(path).stem
            self.combo_outfits.addItem(f"+ {name}", path)
            self.combo_outfits.setCurrentIndex(self.combo_outfits.count() - 1)
            ToastOverlay(self, f"Loaded custom outfit: {name}")

    def _open_image_dialog(self):
        path, _ = QFileDialog.getOpenFileName(self, "Open Portrait Photo", "", "Image Files (*.jpg *.jpeg *.png *.webp)")
        if path:
            self.raw_image = Image.open(path).convert("RGBA")
            # Auto detect face & tilt angle
            import numpy as np
            import cv2
            bgr = cv2.cvtColor(np.array(self.raw_image.convert("RGB")), cv2.COLOR_RGB2BGR)
            self.face_rect, self.tilt_angle = self.processor.detect_face_and_angle(bgr)

            self.canvas.set_images(self.raw_image, None)
            self.btn_generate.setEnabled(True)
            ToastOverlay(self, f"Loaded portrait photo ({self.raw_image.width}x{self.raw_image.height})")

    def _start_render(self):
        if not self.raw_image:
            return

        self.btn_generate.setVisible(False)
        self.btn_cancel.setVisible(True)
        self.progress_bar.setVisible(True)
        self.progress_bar.setValue(0)

        self.active_worker = IDPhotoWorker(
            processor=self.processor,
            raw_image=self.raw_image,
            face_rect=self.face_rect,
            tilt_angle=self.tilt_angle,
            bg_color=self.current_bg_color,
            zoom=self.slider_zoom.value() / 100.0,
            x_offset=self.slider_x.value() / 100.0,
            y_offset=self.slider_y.value() / 100.0,
            tilt_adjust=self.slider_tilt.value(),
            skin_bright=self.slider_skin_bright.value(),
            blemish_smooth=self.slider_smooth.value(),
            is_child=self.is_child_mode,
            child_makeup=self.slider_makeup.value(),
            rosy_tone=self.slider_rosy.value(),
            outfit_path=self.active_outfit_path,
        )
        self.active_worker.progress.connect(self._on_worker_progress)
        self.active_worker.finished.connect(self._on_worker_finished)
        self.active_worker.failed.connect(self._on_worker_failed)
        self.active_worker.start()

    def _cancel_render(self):
        if self.active_worker and self.active_worker.isRunning():
            self.active_worker.cancel()
        self.btn_cancel.setVisible(False)
        self.btn_generate.setVisible(True)
        self.progress_bar.setVisible(False)

    def _on_worker_progress(self, val: int, msg: str):
        self.progress_bar.setValue(val)

    def _on_worker_finished(self, final_img: Image.Image):
        self.edited_image = final_img
        self.canvas.set_images(self.raw_image, self.edited_image)

        self.btn_cancel.setVisible(False)
        self.btn_generate.setVisible(True)
        self.progress_bar.setVisible(False)
        self.btn_download_single.setEnabled(True)
        self.btn_download_card.setEnabled(True)
        self.btn_export_a3.setEnabled(True)
        self.btn_send_editor.setEnabled(True)
        self.btn_send_imposition.setEnabled(True)
        ToastOverlay(self, "ID Photo generated successfully!")

    def _on_worker_failed(self, err: str):
        self.btn_cancel.setVisible(False)
        self.btn_generate.setVisible(True)
        self.progress_bar.setVisible(False)
        ToastOverlay(self, f"Rendering error: {err}", is_success=False)

    def _on_send_to_editor(self):
        if self.edited_image:
            self.send_to_editor_signal.emit(self.edited_image)
            ToastOverlay(self, "Transferred photo to RZ Photo Editor!")

    def _on_send_to_imposition(self):
        if self.edited_image:
            self.send_to_imposition_signal.emit(self.edited_image)
            ToastOverlay(self, "Transferred photo to Prepress Imposition!")

    def _download_single(self):
        if not self.edited_image:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Single ID Photo", "RZ_Studio_ID_Photo.jpg", "JPEG (*.jpg);;PNG (*.png)")
        if path:
            dpi = self.combo_dpi.currentData()
            self.edited_image.save(path, dpi=(dpi, dpi), quality=95)
            ToastOverlay(self, f"Saved single photo to: {Path(path).name}")

    def _download_before_after_card(self):
        if not self.raw_image or not self.edited_image:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Save Before/After Card", "RZ_Studio_Before_After.jpg", "JPEG (*.jpg)")
        if path:
            bw, bh = self.edited_image.size
            card = Image.new("RGB", (bw * 2 + 30, bh + 60), (15, 23, 42))
            card.paste(self.raw_image.resize((bw, bh)), (10, 50))
            card.paste(self.edited_image, (bw + 20, 50))
            card.save(path, quality=95)
            ToastOverlay(self, f"Saved comparison card to: {Path(path).name}")

    def _export_a3_sheet(self):
        if not self.edited_image:
            return
        path, _ = QFileDialog.getSaveFileName(self, "Export A3 Multi-Up Sheet", "RZ_Studio_A3_Print_Sheet.jpg", "JPEG (*.jpg)")
        if path:
            grid_mode = self.combo_a3_grid.currentData()
            dpi = self.combo_dpi.currentData()
            sheet = self.processor.generate_a3_print_sheet(self.edited_image, grid_mode=grid_mode, dpi=dpi)
            sheet.save(path, dpi=(dpi, dpi), quality=95)
            ToastOverlay(self, f"Exported A3 print sheet at {dpi} DPI!")

    def _retranslate_ui(self, lang: str):
        self.btn_open.setText(tr("open_image"))
        self.radio_adult.setText(tr("mode_adult"))
        self.radio_child.setText(tr("mode_child"))
        self.btn_send_editor.setText(tr("btn_send_to_editor"))
        self.btn_send_imposition.setText(tr("btn_send_to_imposition"))
        self.btn_generate.setText(tr("btn_generate_id"))
        self.btn_cancel.setText(tr("btn_cancel_render"))
        self.btn_download_single.setText(tr("btn_download_edited"))
        self.btn_download_card.setText(tr("btn_download_before_after"))
        self.btn_export_a3.setText(tr("btn_export_a3"))
        self.btn_custom_color.setText(tr("color_custom"))
        self.btn_upload_outfit.setText(tr("outfit_upload_custom"))
        self.lbl_framing_title.setText(tr("label_face_framing"))
        self.canvas.update()
