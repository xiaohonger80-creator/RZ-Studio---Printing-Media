"""
Custom Interactive Canvas for RZ Studio.
Provides:
- Interactive Before/After vertical draggable split slider with high-performance QPainter
- Smooth zoom & pan navigation (Fit, 100%, 200%)
- Direct on-canvas face positioning by dragging with the mouse
- Toggleable Head-and-Shoulders ID Photo Alignment Guide Frame Overlay
- Empty state with drag-and-drop support with animated glowing feedback (supports .jpg, .png, .webp)
- Support for Single View, Split View, 8-Photo Card (4R) Preview, and A3/A4 Sheet Preview modes
"""

import math
from typing import Optional
from PyQt5.QtCore import Qt, QRectF, QPointF, pyqtSignal, QSize
from PyQt5.QtGui import (
    QPainter,
    QColor,
    QPen,
    QBrush,
    QImage,
    QPixmap,
    QFont,
    QPainterPath,
    QCursor,
)
from PyQt5.QtWidgets import QWidget, QHBoxLayout, QPushButton, QLabel, QFrame
from PIL import Image

from rz_studio.core.presets import tr, LANG_KM
from rz_studio.core.logo_generator import ensure_branding_assets


def pil_to_qpixmap(pil_img: Image.Image) -> QPixmap:
    """Efficiently convert PIL Image to QPixmap."""
    if pil_img.mode != "RGBA":
        pil_img = pil_img.convert("RGBA")
    data = pil_img.tobytes("raw", "RGBA")
    qimg = QImage(
        data, pil_img.width, pil_img.height, QImage.Format_RGBA8888
    )
    return QPixmap.fromImage(qimg)


class SplitCanvas(QWidget):
    """
    Center canvas widget with interactive Before/After split slider,
    zoom/pan controls, alignment guide overlay, and 8-photo card preview.
    """

    # Signals
    photo_dropped = pyqtSignal(str)              # File path dropped onto canvas
    zoom_changed = pyqtSignal(float)             # Zoom level changed
    offset_dragged = pyqtSignal(float, float)    # Real-time dx, dy offset adjustments

    # View Modes
    VIEW_SPLIT = "split"
    VIEW_SINGLE = "single"
    VIEW_CARD8 = "card8"
    VIEW_SHEET = "sheet"

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setAcceptDrops(True)
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

        # Images & Pixmaps
        self.original_pixmap: Optional[QPixmap] = None
        self.edited_pixmap: Optional[QPixmap] = None
        self.card8_pixmap: Optional[QPixmap] = None
        self.sheet_pixmap: Optional[QPixmap] = None
        self._last_orig_id: Optional[int] = None

        # Async AI Background Cut indicator
        self.is_cutting_bg: bool = False
        self.cutting_status_text: str = ""

        # RZ Studio Brand Logo Pixmap (RZ mark + RZ STUDIO name below)
        self.brand_logo_pixmap: Optional[QPixmap] = None
        try:
            branding = ensure_branding_assets()
            if branding["full"].exists():
                self.brand_logo_pixmap = QPixmap(str(branding["full"]))
        except Exception:
            self.brand_logo_pixmap = None

        # State Variables
        self.view_mode = self.VIEW_SPLIT
        self.show_guide_overlay = True
        self.split_position = 0.5  # 0.0 (all edited) to 1.0 (all original)
        self.zoom_level = 1.0
        self.pan_offset = QPointF(0, 0)
        self.current_lang = LANG_KM

        # Drag-and-drop hover state
        self.is_drag_hovering = False

        # Interaction tracking
        self.is_dragging_slider = False
        self.is_panning = False
        self.is_positioning_face = False
        self.last_mouse_pos = QPointF(0, 0)
        self.slider_handle_width = 8

        # Floating Bottom Zoom Controls
        self._init_floating_zoom_bar()

    def _init_floating_zoom_bar(self):
        """Create sleek floating zoom bar docked at bottom center."""
        self.zoom_bar = QFrame(self)
        self.zoom_bar.setObjectName("FloatingZoomBar")
        self.zoom_bar.setStyleSheet("""
            QFrame#FloatingZoomBar {
                background-color: rgba(26, 29, 35, 0.94);
                border: 1px solid #2F3642;
                border-radius: 16px;
                padding: 2px 8px;
            }
            QPushButton {
                background-color: transparent;
                border: none;
                color: #F3F4F6;
                padding: 3px 6px;
                font-family: "Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol", sans-serif;
                font-size: 11px;
                font-weight: 700;
                font-style: italic;
                border-radius: 10px;
            }
            QPushButton:hover {
                background-color: #374151;
                color: #60A5FA;
            }
            QLabel {
                color: #9CA3AF;
                font-size: 11px;
            }
        """)

        layout = QHBoxLayout(self.zoom_bar)
        layout.setContentsMargins(4, 2, 4, 2)
        layout.setSpacing(4)

        self.btn_fit = QPushButton("Fit", self.zoom_bar)
        self.btn_fit.clicked.connect(self.reset_to_fit)

        self.btn_100 = QPushButton("100%", self.zoom_bar)
        self.btn_100.clicked.connect(lambda: self.set_zoom(1.0))

        self.btn_200 = QPushButton("200%", self.zoom_bar)
        self.btn_200.clicked.connect(lambda: self.set_zoom(2.0))

        self.zoom_label = QLabel("100%", self.zoom_bar)

        layout.addWidget(self.btn_fit)
        layout.addWidget(self.btn_100)
        layout.addWidget(self.btn_200)
        layout.addWidget(self.zoom_label)

    def set_language(self, lang: str):
        """Update localized UI elements."""
        self.current_lang = lang
        self.update()

    def set_cutting_status(self, active: bool, text: str = ""):
        """Show/hide sleek non-blocking AI background cut indicator pill on canvas."""
        self.is_cutting_bg = active
        self.cutting_status_text = text
        self.update()

    def set_images(
        self,
        original: Optional[Image.Image],
        edited: Optional[Image.Image],
        preserve_view: Optional[bool] = None,
    ):
        """
        Update canvas original and edited images.
        Caches original_pixmap by object id to skip redundant conversions on slider drags,
        and preserves the user's zoom & pan when tweaking sliders on the same photo!
        """
        orig_id = id(original) if original is not None else None
        orig_changed = orig_id != self._last_orig_id
        had_edited = self.edited_pixmap is not None

        if orig_changed:
            self.original_pixmap = pil_to_qpixmap(original) if original else None
            self._last_orig_id = orig_id

        self.edited_pixmap = pil_to_qpixmap(edited) if edited else None

        if preserve_view is None:
            should_reset = orig_changed or (not had_edited and edited is not None)
        else:
            should_reset = not preserve_view

        if should_reset:
            self.reset_to_fit()
        else:
            self.update()

    def set_card8_image(self, card_img: Optional[Image.Image]):
        """Update 8-Photo Card (4R) preview."""
        self.card8_pixmap = pil_to_qpixmap(card_img) if card_img else None
        self.update()

    def set_sheet_image(self, sheet: Optional[Image.Image]):
        """Update A3/A4 print sheet preview."""
        self.sheet_pixmap = pil_to_qpixmap(sheet) if sheet else None
        self.update()

    def set_view_mode(self, mode: str):
        """Set current view mode: split, single, card8, or sheet."""
        self.view_mode = mode
        self.reset_to_fit()
        self.update()

    def toggle_guide_overlay(self):
        """Toggle head-and-shoulders alignment guide frame overlay."""
        self.show_guide_overlay = not self.show_guide_overlay
        self.update()

    def set_zoom(self, zoom: float):
        """Explicitly set zoom factor and clamp."""
        self.zoom_level = max(0.05, min(5.0, zoom))
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        self.zoom_changed.emit(self.zoom_level)
        self.update()

    def reset_to_fit(self):
        """Calculate zoom and pan offset so image fits canvas centered."""
        active_pixmap = self._get_active_pixmap()
        if not active_pixmap or active_pixmap.isNull():
            self.zoom_level = 1.0
            self.pan_offset = QPointF(0, 0)
            self.zoom_label.setText("100%")
            return

        cw = self.width() - 40
        ch = self.height() - 60
        if cw <= 0 or ch <= 0:
            return

        pw = active_pixmap.width()
        ph = active_pixmap.height()

        scale_w = cw / float(pw)
        scale_h = ch / float(ph)
        fit_zoom = min(scale_w, scale_h)

        self.zoom_level = max(0.05, min(2.5, fit_zoom))
        self.pan_offset = QPointF(0, 0)
        self.zoom_label.setText(f"{int(self.zoom_level * 100)}%")
        self.update()

    def _get_active_pixmap(self) -> Optional[QPixmap]:
        """Return primary active pixmap based on view mode."""
        if self.view_mode == self.VIEW_CARD8 and self.card8_pixmap:
            return self.card8_pixmap
        if self.view_mode == self.VIEW_SHEET and self.sheet_pixmap:
            return self.sheet_pixmap
        return self.edited_pixmap or self.original_pixmap

    # =========================================================================
    # Paint Event & Visual Rendering
    # =========================================================================
    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, True)
        painter.setRenderHint(QPainter.SmoothPixmapTransform, True)

        w = self.width()
        h = self.height()

        # Fill background with dark studio canvas color
        painter.fillRect(0, 0, w, h, QColor("#121417"))

        # Empty State
        active_pixmap = self._get_active_pixmap()
        if not active_pixmap or active_pixmap.isNull():
            self._draw_empty_state(painter, w, h)
            if self.is_drag_hovering:
                self._draw_drag_hover_overlay(painter, w, h)
            return

        # Position zoom bar
        self.zoom_bar.adjustSize()
        self.zoom_bar.move(
            (w - self.zoom_bar.width()) // 2, h - self.zoom_bar.height() - 14
        )
        self.zoom_bar.show()

        # Calculate image rendering rectangle with zoom & pan
        pw = active_pixmap.width() * self.zoom_level
        ph = active_pixmap.height() * self.zoom_level
        img_x = (w - pw) / 2.0 + self.pan_offset.x()
        img_y = (h - ph) / 2.0 + self.pan_offset.y()
        img_rect = QRectF(img_x, img_y, pw, ph)

        # Mode: 8-Photo Card Preview (4R)
        if self.view_mode == self.VIEW_CARD8 and self.card8_pixmap:
            painter.fillRect(img_rect.adjusted(6, 6, 6, 6), QColor(0, 0, 0, 90))
            painter.drawPixmap(img_rect.toRect(), self.card8_pixmap)
            self._draw_badge(painter, 20, 20, tr("view_card8", self.current_lang), QColor(16, 185, 129, 220))
            if self.is_drag_hovering:
                self._draw_drag_hover_overlay(painter, w, h)
            return

        # Mode: A3 / A4 Print Sheet Preview
        if self.view_mode == self.VIEW_SHEET and self.sheet_pixmap:
            painter.fillRect(img_rect.adjusted(6, 6, 6, 6), QColor(0, 0, 0, 90))
            painter.drawPixmap(img_rect.toRect(), self.sheet_pixmap)
            self._draw_badge(painter, 20, 20, tr("view_sheet", self.current_lang), QColor(59, 130, 246, 220))
            if self.is_drag_hovering:
                self._draw_drag_hover_overlay(painter, w, h)
            return

        # Mode: Single View
        if self.view_mode == self.VIEW_SINGLE or not self.original_pixmap:
            pix = self.edited_pixmap or self.original_pixmap
            if pix:
                painter.drawPixmap(img_rect.toRect(), pix)
                if self.show_guide_overlay:
                    self._draw_alignment_guide(painter, img_rect)
            if self.is_cutting_bg:
                self._draw_cutting_indicator(painter, w)
            if self.is_drag_hovering:
                self._draw_drag_hover_overlay(painter, w, h)
            return

        # Mode: Split Before/After View
        self._draw_split_view(painter, img_rect, w, h)

        if self.show_guide_overlay:
            self._draw_alignment_guide(painter, img_rect)

        if self.is_cutting_bg:
            self._draw_cutting_indicator(painter, w)

        if self.is_drag_hovering:
            self._draw_drag_hover_overlay(painter, w, h)

    def _draw_split_view(self, painter: QPainter, img_rect: QRectF, w: int, h: int):
        """Draw interactive Before/After split screen with draggable divider."""
        split_x = w * self.split_position

        # 1. Left Side: Original Image clipped to split_x
        painter.save()
        painter.setClipRect(0, 0, int(split_x), h)
        if self.original_pixmap:
            painter.drawPixmap(img_rect.toRect(), self.original_pixmap)
        painter.restore()

        # 2. Right Side: Edited Image clipped from split_x to width
        painter.save()
        painter.setClipRect(int(split_x), 0, w - int(split_x), h)
        pix_right = self.edited_pixmap or self.original_pixmap
        if pix_right:
            painter.drawPixmap(img_rect.toRect(), pix_right)
        painter.restore()

        # 3. Split Divider Line & Handle
        pen = QPen(QColor("#FFFFFF"), 2)
        painter.setPen(pen)
        painter.drawLine(int(split_x), 0, int(split_x), h)

        # Draggable Circular Handle in Center
        handle_y = h / 2.0
        handle_r = 15
        painter.setBrush(QBrush(QColor("#1A1D23")))
        painter.setPen(QPen(QColor("#3B82F6"), 2))
        painter.drawEllipse(QPointF(split_x, handle_y), handle_r, handle_r)

        # Arrows inside handle (< >)
        painter.setPen(QPen(QColor("#F3F4F6"), 1.5))
        painter.drawLine(int(split_x - 5), int(handle_y), int(split_x - 2), int(handle_y - 4))
        painter.drawLine(int(split_x - 5), int(handle_y), int(split_x - 2), int(handle_y + 4))
        painter.drawLine(int(split_x + 5), int(handle_y), int(split_x + 2), int(handle_y - 4))
        painter.drawLine(int(split_x + 5), int(handle_y), int(split_x + 2), int(handle_y + 4))

        # Floating Badges: Before & After
        self._draw_badge(
            painter, 20, 20, tr("label_before", self.current_lang), QColor(0, 0, 0, 180)
        )
        self._draw_badge(
            painter,
            w - 170,
            20,
            tr("label_after", self.current_lang),
            QColor(26, 86, 219, 210),
        )

    def _draw_badge(self, painter: QPainter, x: int, y: int, text: str, bg_color: QColor):
        """Draw rounded translucent badge on canvas."""
        painter.save()
        painter.setPen(Qt.NoPen)
        painter.setBrush(QBrush(bg_color))
        rect = QRectF(x, y, 150, 30)
        painter.drawRoundedRect(rect, 6, 6)

        painter.setPen(QColor("#FFFFFF"))
        font = QFont()
        font.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
        font.setPointSize(10)
        font.setBold(True)
        font.setItalic(True)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignCenter, text)
        painter.restore()

    def _draw_cutting_indicator(self, painter: QPainter, w: int):
        """Draw compact non-blocking AI cutting status pill at top-center of canvas."""
        painter.save()
        msg = self.cutting_status_text or "✂️ កំពុងកាត់ផ្ទៃខាងក្រោយដោយ AI..."
        pill_w = min(360, max(240, w - 360))
        rect = QRectF((w - pill_w) / 2.0, 20, pill_w, 30)
        painter.setPen(QPen(QColor("#38BDF8"), 1.2))
        painter.setBrush(QBrush(QColor(15, 23, 42, 225)))
        painter.drawRoundedRect(rect, 15, 15)

        painter.setPen(QColor("#E0F2FE"))
        font = QFont()
        font.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
        font.setPointSize(9)
        font.setBold(True)
        font.setItalic(True)
        painter.setFont(font)
        painter.drawText(rect, Qt.AlignCenter, msg)
        painter.restore()

    def _draw_alignment_guide(self, painter: QPainter, img_rect: QRectF):
        """
        Draw standard ID photo alignment guide frame:
        - Crown of head marker line
        - Eye-level marker line
        - Chin marker line
        - Head oval guide
        """
        painter.save()
        guide_pen = QPen(QColor(59, 130, 246, 170), 1.5, Qt.DashLine)
        solid_pen = QPen(QColor(96, 165, 250, 220), 1.5)

        ix = img_rect.x()
        iy = img_rect.y()
        iw = img_rect.width()
        ih = img_rect.height()

        font = QFont()
        font.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
        font.setPointSize(9)
        font.setBold(True)
        font.setItalic(True)
        painter.setFont(font)

        # 1. Vertical center line
        painter.setPen(guide_pen)
        painter.drawLine(QPointF(ix + iw / 2.0, iy), QPointF(ix + iw / 2.0, iy + ih))

        # 2. Crown / Top of head line (12% from top)
        crown_y = iy + (ih * 0.12)
        painter.setPen(solid_pen)
        painter.drawLine(QPointF(ix + iw * 0.25, crown_y), QPointF(ix + iw * 0.75, crown_y))
        painter.drawText(QPointF(ix + iw * 0.77, crown_y + 4), "Crown / កំពូលក្បាល")

        # 3. Eye-level marker (42% from top)
        eye_y = iy + (ih * 0.42)
        painter.setPen(QPen(QColor(16, 185, 129, 220), 1.5))
        painter.drawLine(QPointF(ix + iw * 0.15, eye_y), QPointF(ix + iw * 0.85, eye_y))
        painter.drawText(QPointF(ix + iw * 0.87, eye_y + 4), "Eyes / កម្រិតភ្នែក")

        # 4. Chin marker line (65% from top)
        chin_y = iy + (ih * 0.65)
        painter.setPen(solid_pen)
        painter.drawLine(QPointF(ix + iw * 0.30, chin_y), QPointF(ix + iw * 0.70, chin_y))
        painter.drawText(QPointF(ix + iw * 0.72, chin_y + 4), "Chin / ចង្កា")

        # 5. Head oval guide
        head_w = iw * 0.50
        head_h = ih * 0.53
        head_rect = QRectF(
            ix + (iw - head_w) / 2.0, iy + (ih * 0.12), head_w, head_h
        )
        painter.setPen(guide_pen)
        painter.setBrush(Qt.NoBrush)
        painter.drawEllipse(head_rect)

        painter.restore()

    def _draw_empty_state(self, painter: QPainter, w: int, h: int):
        """Draw sleek drag-and-drop placeholder featuring RZ Studio Logo & name below."""
        self.zoom_bar.hide()
        card_w = min(560, w - 40)
        card_h = min(380, h - 40)
        cx = (w - card_w) / 2.0
        cy = (h - card_h) / 2.0

        card_rect = QRectF(cx, cy, card_w, card_h)

        painter.save()
        pen = QPen(QColor("#2E3543"), 2, Qt.DashLine)
        painter.setPen(pen)
        painter.setBrush(QBrush(QColor("#181B21")))
        painter.drawRoundedRect(card_rect, 16, 16)

        icon_cx = w / 2.0
        if self.brand_logo_pixmap and not self.brand_logo_pixmap.isNull():
            logo_sz = min(176, int(card_h * 0.48))
            logo_rect = QRectF(icon_cx - logo_sz / 2.0, cy + 20, logo_sz, logo_sz)
            painter.drawPixmap(
                logo_rect.toRect(),
                self.brand_logo_pixmap.scaled(
                    logo_sz, logo_sz, Qt.KeepAspectRatio, Qt.SmoothTransformation
                ),
            )
            content_top = cy + 24 + logo_sz + 8
        else:
            icon_cy = cy + 85
            painter.setPen(QPen(QColor("#3B82F6"), 2))
            painter.setBrush(QBrush(QColor("#222732")))
            painter.drawEllipse(QPointF(icon_cx, icon_cy), 30, 30)
            content_top = icon_cy + 45

        # Title
        painter.setPen(QColor("#F3F4F6"))
        font_title = QFont()
        font_title.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
        font_title.setPointSize(12)
        font_title.setBold(True)
        font_title.setItalic(True)
        painter.setFont(font_title)
        painter.drawText(
            QRectF(cx + 15, content_top, card_w - 30, 32),
            Qt.AlignCenter,
            tr("drop_title", self.current_lang),
        )

        # Subtitle
        painter.setPen(QColor("#9CA3AF"))
        font_sub = QFont()
        font_sub.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
        font_sub.setPointSize(10)
        font_sub.setBold(True)
        font_sub.setItalic(True)
        painter.setFont(font_sub)
        painter.drawText(
            QRectF(cx + 15, content_top + 34, card_w - 30, 26),
            Qt.AlignCenter,
            tr("drop_subtitle", self.current_lang),
        )

        # Pill button
        pill_rect = QRectF((w - 220) / 2.0, content_top + 68, 220, 30)
        painter.setPen(QPen(QColor("#374151"), 1))
        painter.setBrush(QBrush(QColor("#242A35")))
        painter.drawRoundedRect(pill_rect, 15, 15)

        painter.setPen(QColor("#38BDF8"))
        painter.drawText(pill_rect, Qt.AlignCenter, "Shortcut: Ctrl + O / Drop")
        painter.restore()

    def _draw_drag_hover_overlay(self, painter: QPainter, w: int, h: int):
        """Draw glowing blue border when dragging files over canvas."""
        painter.save()
        glow_pen = QPen(QColor("#3B82F6"), 3, Qt.DashLine)
        painter.setPen(glow_pen)
        painter.setBrush(QBrush(QColor(59, 130, 246, 25)))
        painter.drawRoundedRect(QRectF(10, 10, w - 20, h - 20), 12, 12)

        banner_rect = QRectF((w - 320) / 2.0, (h - 44) / 2.0, 320, 44)
        painter.setPen(QPen(QColor("#2563EB"), 1.5))
        painter.setBrush(QBrush(QColor("#1A1D23")))
        painter.drawRoundedRect(banner_rect, 22, 22)

        painter.setPen(QColor("#60A5FA"))
        font = QFont()
        font.setFamilies(["Kantumruy Pro", "Poppins", "Segoe UI", "Segoe UI Emoji", "Segoe UI Symbol"])
        font.setPointSize(11)
        font.setBold(True)
        font.setItalic(True)
        painter.setFont(font)
        painter.drawText(banner_rect, Qt.AlignCenter, "📥 ទម្លាក់រូបថតដើម្បីកែភ្លាមៗ (Drop to Edit)")
        painter.restore()

    # =========================================================================
    # Mouse & Direct Canvas Dragging
    # =========================================================================
    def mousePressEvent(self, event):
        pos = event.pos()
        split_x = self.width() * self.split_position

        # Check if clicking split handle in Split mode
        if self.view_mode == self.VIEW_SPLIT and abs(pos.x() - split_x) <= self.slider_handle_width + 12:
            self.is_dragging_slider = True
            self.setCursor(QCursor(Qt.SplitHCursor))
            return

        # Direct face positioning / panning
        if event.button() == Qt.LeftButton:
            self.is_positioning_face = True
            self.last_mouse_pos = pos
            self.setCursor(QCursor(Qt.ClosedHandCursor))
        elif event.button() in (Qt.MiddleButton, Qt.RightButton):
            self.is_panning = True
            self.last_mouse_pos = pos
            self.setCursor(QCursor(Qt.ClosedHandCursor))

    def mouseMoveEvent(self, event):
        pos = event.pos()
        split_x = self.width() * self.split_position

        if self.is_dragging_slider:
            new_ratio = pos.x() / float(self.width())
            self.split_position = max(0.02, min(0.98, new_ratio))
            self.update()
            return

        if self.is_positioning_face:
            # Dragging with Left Mouse moves the subject alignment offset directly!
            delta = pos - self.last_mouse_pos
            self.last_mouse_pos = pos
            # Convert pixel drag to fine offset (-0.5 to +0.5 range)
            dx = delta.x() / float(max(100, self.width()))
            dy = delta.y() / float(max(100, self.height()))
            self.offset_dragged.emit(dx, dy)
            return

        if self.is_panning:
            delta = pos - self.last_mouse_pos
            self.pan_offset += QPointF(delta.x(), delta.y())
            self.last_mouse_pos = pos
            self.update()
            return

        # Hover styling over split line
        if self.view_mode == self.VIEW_SPLIT and abs(pos.x() - split_x) <= self.slider_handle_width + 8:
            self.setCursor(QCursor(Qt.SplitHCursor))
        else:
            self.setCursor(QCursor(Qt.ArrowCursor))

    def mouseReleaseEvent(self, event):
        self.is_dragging_slider = False
        self.is_positioning_face = False
        self.is_panning = False
        self.setCursor(QCursor(Qt.ArrowCursor))

    def wheelEvent(self, event):
        """Smooth mouse wheel zoom."""
        delta = event.angleDelta().y()
        zoom_step = 1.15 if delta > 0 else (1.0 / 1.15)
        self.set_zoom(self.zoom_level * zoom_step)

    # =========================================================================
    # Drag and Drop File Handlers
    # =========================================================================
    def dragEnterEvent(self, event):
        if event.mimeData().hasUrls():
            urls = event.mimeData().urls()
            if urls:
                ext = urls[0].toLocalFile().lower()
                if ext.endswith((".jpg", ".jpeg", ".png", ".webp")):
                    self.is_drag_hovering = True
                    self.update()
                    event.acceptProposedAction()
                    return
        event.ignore()

    def dragMoveEvent(self, event):
        if event.mimeData().hasUrls():
            event.acceptProposedAction()

    def dragLeaveEvent(self, event):
        self.is_drag_hovering = False
        self.update()

    def dropEvent(self, event):
        self.is_drag_hovering = False
        urls = event.mimeData().urls()
        if urls:
            path = urls[0].toLocalFile()
            self.photo_dropped.emit(path)
            event.acceptProposedAction()
        self.update()
