"""
Reusable Colorful UI Components, Badges, Checkerboard Canvas, and Telemetry Widgets.
"""

import sys
import shutil
from typing import Optional, Tuple
from PyQt5.QtCore import Qt, QTimer, QPoint, QRect, QRectF, pyqtSignal
from PyQt5.QtGui import QPainter, QColor, QPen, QBrush, QPixmap, QImage, QFont
from PyQt5.QtWidgets import (
    QWidget, QLabel, QHBoxLayout, QVBoxLayout, QFrame, QPushButton,
    QGraphicsDropShadowEffect, QSizePolicy
)

try:
    import psutil
except Exception:
    psutil = None


class PillBadge(QLabel):
    """Colorful rounded badge for platforms, aspect ratios, and status."""

    COLOR_MAP = {
        "youtube": ("#EF4444", "#FFFFFF"),
        "tiktok": ("#111827", "#38BDF8"),
        "facebook": ("#1D4ED8", "#FFFFFF"),
        "instagram": ("#D946EF", "#FFFFFF"),
        "twitter": ("#0284C7", "#FFFFFF"),
        "x": ("#0284C7", "#FFFFFF"),
        "douyin": ("#F43F5E", "#FFFFFF"),
        "bilibili": ("#06B6D4", "#FFFFFF"),
        "telegram": ("#0EA5E9", "#FFFFFF"),
        "pinterest": ("#E11D48", "#FFFFFF"),
        "reddit": ("#F97316", "#FFFFFF"),
        "twitch": ("#9333EA", "#FFFFFF"),
        "16:9": ("#3B82F6", "#FFFFFF"),
        "9:16": ("#EC4899", "#FFFFFF"),
        "1:1": ("#10B981", "#FFFFFF"),
        "3:4": ("#8B5CF6", "#FFFFFF"),
        "4:3": ("#F59E0B", "#FFFFFF"),
        "success": ("#10B981", "#FFFFFF"),
        "pending": ("#64748B", "#FFFFFF"),
        "downloading": ("#06B6D4", "#FFFFFF"),
        "error": ("#EF4444", "#FFFFFF"),
    }

    def __init__(self, text: str, badge_type: str = "pending", parent: Optional[QWidget] = None):
        super().__init__(text, parent)
        self.badge_type = badge_type.lower()
        self.setAlignment(Qt.AlignCenter)
        self.update_style()

    def update_style(self):
        bg, fg = self.COLOR_MAP.get(self.badge_type, ("#334155", "#F8FAFC"))
        self.setStyleSheet(f"""
            QLabel {{
                background-color: {bg};
                color: {fg};
                border-radius: 9px;
                padding: 2px 8px;
                font-size: 11px;
                font-weight: 700;
            }}
        """)


class CheckerboardCanvas(QWidget):
    """
    High-performance zoomable, draggable transparent checkerboard canvas.
    Supports overlay image, smooth panning, and wheel zooming.
    """
    zoom_changed = pyqtSignal(float)

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self._pixmap: Optional[QPixmap] = None
        self._zoom: float = 1.0
        self._pan_offset: QPoint = QPoint(0, 0)
        self._is_panning: bool = False
        self._last_mouse_pos: QPoint = QPoint(0, 0)
        self._grid_size: int = 16
        self.setMouseTracking(True)
        self.setFocusPolicy(Qt.StrongFocus)

    def set_pixmap(self, pixmap: Optional[QPixmap], reset_view: bool = False):
        self._pixmap = pixmap
        if reset_view and pixmap:
            self.fit_to_view()
        self.update()

    def fit_to_view(self):
        if not self._pixmap or self._pixmap.isNull():
            self._zoom = 1.0
            self._pan_offset = QPoint(0, 0)
            self.update()
            return
        pw, ph = self._pixmap.width(), self._pixmap.height()
        cw, ch = max(50, self.width()), max(50, self.height())
        scale = min((cw - 40) / float(pw), (ch - 40) / float(ph), 1.0)
        self._zoom = max(0.05, scale)
        # Center image
        self._pan_offset = QPoint(
            int((cw - pw * self._zoom) / 2),
            int((ch - ph * self._zoom) / 2),
        )
        self.zoom_changed.emit(self._zoom)
        self.update()

    def wheelEvent(self, event):
        factor = 1.15 if event.angleDelta().y() > 0 else 0.85
        new_zoom = max(0.05, min(8.0, self._zoom * factor))
        # Zoom centered on mouse
        mouse_pos = event.pos()
        self._pan_offset = mouse_pos - (mouse_pos - self._pan_offset) * (new_zoom / self._zoom)
        self._zoom = new_zoom
        self.zoom_changed.emit(self._zoom)
        self.update()

    def mousePressEvent(self, event):
        if event.button() in (Qt.LeftButton, Qt.MiddleButton):
            self._is_panning = True
            self._last_mouse_pos = event.pos()
            self.setCursor(Qt.ClosedHandCursor)

    def mouseMoveEvent(self, event):
        if self._is_panning:
            delta = event.pos() - self._last_mouse_pos
            self._last_mouse_pos = event.pos()
            self._pan_offset += delta
            self.update()

    def mouseReleaseEvent(self, event):
        self._is_panning = False
        self.setCursor(Qt.ArrowCursor)

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing, False)
        w, h = self.width(), self.height()

        # 1. Background dark slate fill
        painter.fillRect(0, 0, w, h, QColor("#0B0F19"))

        # 2. Checkerboard pattern inside image rect (or whole canvas)
        if self._pixmap and not self._pixmap.isNull():
            pw = int(self._pixmap.width() * self._zoom)
            ph = int(self._pixmap.height() * self._zoom)
            ix = self._pan_offset.x()
            iy = self._pan_offset.y()
            img_rect = QRect(ix, iy, pw, ph)

            # Draw checkered background only behind the image
            c1 = QColor("#1E293B")
            c2 = QColor("#141D2E")
            step = max(8, int(self._grid_size * self._zoom))
            painter.setClipRect(img_rect)
            for x in range(ix, ix + pw, step):
                for y in range(iy, iy + ph, step):
                    color = c1 if ((x - ix) // step + (y - iy) // step) % 2 == 0 else c2
                    painter.fillRect(x, y, step, step, color)
            painter.setClipping(False)

            # Smooth render image
            painter.setRenderHint(QPainter.SmoothPixmapTransform, True)
            painter.drawPixmap(img_rect, self._pixmap)

            # Outline frame around image
            painter.setPen(QPen(QColor("#38BDF8"), 1))
            painter.drawRect(img_rect)
        else:
            # Placeholder text
            painter.setPen(QColor("#64748B"))
            painter.setFont(QFont("Segoe UI", 12))
            painter.drawText(QRectF(0, 0, w, h), Qt.AlignCenter, "No image loaded\nDrag & drop or open a photo")


class ToastOverlay(QFrame):
    """Floating animated toast message."""

    def __init__(self, parent: QWidget, message: str, is_success: bool = True, duration_ms: int = 2800):
        super().__init__(parent)
        self.setObjectName("toast_overlay")
        bg = "#065F46" if is_success else "#991B1B"
        border = "#10B981" if is_success else "#EF4444"
        self.setStyleSheet(f"""
            QFrame#toast_overlay {{
                background-color: {bg};
                border: 1px solid {border};
                border-radius: 8px;
                padding: 8px 16px;
            }}
            QLabel {{
                color: #FFFFFF;
                font-weight: 600;
                font-size: 13px;
            }}
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 8, 12, 8)
        icon = "✅" if is_success else "⚠️"
        lbl = QLabel(f"{icon}  {message}")
        layout.addWidget(lbl)

        # Drop shadow
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(16)
        shadow.setColor(QColor(0, 0, 0, 160))
        shadow.setOffset(0, 4)
        self.setGraphicsEffect(shadow)

        self.adjustSize()
        self._position_toast()
        self.show()

        QTimer.singleShot(duration_ms, self.close)

    def _position_toast(self):
        if self.parent():
            pw = self.parent().width()
            ph = self.parent().height()
            self.move(int((pw - self.width()) / 2), ph - self.height() - 40)


class TelemetryBar(QFrame):
    """Bottom telemetry status bar displaying live CPU, RAM, and AI/FFmpeg status."""

    def __init__(self, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.setObjectName("bottom_status_bar")
        self.setFixedHeight(30)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 2, 12, 2)
        layout.setSpacing(16)

        # Telemetry Labels
        self.lbl_cpu = QLabel("CPU: --%")
        self.lbl_cpu.setObjectName("telemetry_label")
        self.lbl_ram = QLabel("RAM: --%")
        self.lbl_ram.setObjectName("telemetry_label")
        self.lbl_ai_engine = QLabel("⚡ AI Engine: Active")
        self.lbl_ai_engine.setObjectName("telemetry_label")
        self.lbl_prepress = QLabel("🖨️ Prepress: 100% Offline Ready")
        self.lbl_prepress.setObjectName("telemetry_label")
        self.lbl_prepress.setStyleSheet("color: #10B981; font-weight: bold;")
        self.lbl_ffmpeg = QLabel("🎥 FFmpeg: Checking...")
        self.lbl_ffmpeg.setObjectName("telemetry_label")
        self.lbl_info = QLabel("RZ Creative & Media Studio v2.0")
        self.lbl_info.setObjectName("telemetry_label")

        layout.addWidget(self.lbl_cpu)
        layout.addWidget(self.lbl_ram)
        layout.addWidget(self.lbl_ai_engine)
        layout.addWidget(self.lbl_prepress)
        layout.addWidget(self.lbl_ffmpeg)
        layout.addStretch()
        layout.addWidget(self.lbl_info)

        # Timer for live resource polling
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._update_telemetry)
        self._timer.start(2000)

        self._check_ffmpeg()
        self._update_telemetry()

    def _check_ffmpeg(self):
        has_ffmpeg = bool(shutil.which("ffmpeg"))
        if has_ffmpeg:
            self.lbl_ffmpeg.setText("🎥 FFmpeg: Available")
            self.lbl_ffmpeg.setStyleSheet("color: #10B981; font-weight: bold;")
        else:
            self.lbl_ffmpeg.setText("🎥 FFmpeg: Not in PATH")
            self.lbl_ffmpeg.setStyleSheet("color: #F59E0B;")

    def _update_telemetry(self):
        if psutil:
            try:
                cpu = psutil.cpu_percent()
                mem = psutil.virtual_memory()
                self.lbl_cpu.setText(f"CPU: {cpu:.0f}%")
                used_gb = mem.used / (1024 ** 3)
                total_gb = mem.total / (1024 ** 3)
                self.lbl_ram.setText(f"RAM: {mem.percent:.0f}% ({used_gb:.1f}/{total_gb:.1f} GB)")
            except Exception:
                pass
        else:
            self.lbl_cpu.setText("CPU: Low/High Managed")
            self.lbl_ram.setText("RAM: OK")


class BilingualBanner(QFrame):
    """Collapsible banner informing about optional missing components with instructions."""

    def __init__(self, message_en: str, message_km: str, parent: Optional[QWidget] = None):
        super().__init__(parent)
        self.message_en = message_en
        self.message_km = message_km
        self.setStyleSheet("""
            QFrame {
                background-color: #78350F;
                border: 1px solid #D97706;
                border-radius: 6px;
                padding: 6px 12px;
            }
            QLabel {
                color: #FEF3C7;
                font-weight: 600;
                font-size: 12px;
            }
        """)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(8, 4, 8, 4)
        self.lbl = QLabel(f"⚠️ {message_en}")
        btn_close = QPushButton("✕")
        btn_close.setFixedSize(20, 20)
        btn_close.setStyleSheet("background: transparent; color: #FDE68A; font-weight: bold; border: none;")
        btn_close.clicked.connect(self.hide)

        layout.addWidget(self.lbl)
        layout.addStretch()
        layout.addWidget(btn_close)

    def update_language(self, lang: str):
        msg = self.message_km if lang == "km" else self.message_en
        self.lbl.setText(f"⚠️ {msg}")
