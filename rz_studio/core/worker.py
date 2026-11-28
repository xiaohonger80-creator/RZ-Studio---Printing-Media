"""
Background Processing Worker for RZ Studio.
Runs heavy image processing operations in a separate non-blocking QThread
with real-time progress updates, elapsed timer, and clean cancellation support.
"""

import time
from typing import Callable, Dict, Any, Optional
from PyQt5.QtCore import QThread, pyqtSignal
from PIL import Image

from rz_studio.core.image_processor import ImageProcessor, call_ai_studio_api


class AsyncBgCutWorker(QThread):
    """
    Lightweight non-blocking QThread for AI background removal on photo load,
    alignment settle, and engine switching so the GUI NEVER freezes on Low or High PCs.
    Uses a monotonic req_id + latest_req_fn check to discard stale jobs cleanly.
    """

    cut_finished = pyqtSignal(int, object, object, str)  # req_id, alpha, clean_fg, engine_info
    cut_error = pyqtSignal(int, str)                     # req_id, error_msg

    def __init__(
        self,
        req_id: int,
        processor: ImageProcessor,
        base_image: Image.Image,
        face_rect: Optional[tuple] = None,
        latest_req_fn: Optional[Callable[[], int]] = None,
        parent=None,
    ):
        super().__init__(parent)
        self.req_id = req_id
        self.processor = processor
        self.base_image = base_image.copy()
        self.face_rect = face_rect
        self.latest_req_fn = latest_req_fn

    def _is_stale(self) -> bool:
        return self.latest_req_fn is not None and self.latest_req_fn() != self.req_id

    def run(self):
        try:
            if self._is_stale():
                return
            alpha, clean_fg, engine_info = self.processor.compute_bg_cut_data(
                self.base_image, face_rect=self.face_rect
            )
            if self._is_stale():
                return
            self.cut_finished.emit(self.req_id, alpha, clean_fg, engine_info)
        except Exception as e:
            if not self._is_stale():
                self.cut_error.emit(self.req_id, str(e))


class ImageProcessingWorker(QThread):
    """
    QThread worker that processes ID portrait photos asynchronously
    without freezing the PyQt5 GUI event loop.
    """

    # Signals
    progress_changed = pyqtSignal(int)          # Progress percentage (0 - 100)
    status_changed = pyqtSignal(str)           # Informational status text
    processing_finished = pyqtSignal(object)   # Emits processed PIL Image or dict
    processing_error = pyqtSignal(str)         # Emits error message if failed
    cancelled = pyqtSignal()                   # Emits when cleanly cancelled

    def __init__(
        self,
        processor: ImageProcessor,
        original_image: Image.Image,
        face_rect: Optional[tuple] = None,
        tilt_angle: float = 0.0,
        manual_zoom: float = 1.0,
        manual_x: float = 0.0,
        manual_y: float = 0.0,
        manual_tilt: float = 0.0,
        rotation_degrees: int = 0,
        target_size: tuple = (600, 800),
        bg_color_rgb: Optional[tuple] = (26, 86, 219),
        studio_lighting: bool = True,
        skin_smooth: float = 0.40,
        blemish_removal: float = 0.50,
        hair_refine: float = 0.30,
        skin_brighten: float = 0.30,
        eye_clarity: float = 0.25,
        soft_makeup: float = 0.0,
        rosy_boost: float = 0.0,
        brightness: float = 0.0,
        contrast: float = 0.0,
        sharpness: float = 0.0,
        is_child_mode: bool = False,
        outfit_id: str = "original",
        custom_outfit_path: Optional[str] = None,
        outfit_x_offset: float = 0.0,
        outfit_y_offset: float = 0.0,
        outfit_scale: float = 1.0,
        outfit_width_scale: float = 1.0,
        parent=None,
    ):
        super().__init__(parent)
        self.processor = processor
        self.original_image = original_image
        self.face_rect = face_rect
        self.tilt_angle = tilt_angle
        self.manual_zoom = manual_zoom
        self.manual_x = manual_x
        self.manual_y = manual_y
        self.manual_tilt = manual_tilt
        self.rotation_degrees = rotation_degrees
        self.target_size = target_size
        self.bg_color_rgb = bg_color_rgb
        self.studio_lighting = studio_lighting
        self.skin_smooth = skin_smooth
        self.blemish_removal = blemish_removal
        self.hair_refine = hair_refine
        self.skin_brighten = skin_brighten
        self.eye_clarity = eye_clarity
        self.soft_makeup = soft_makeup
        self.rosy_boost = rosy_boost
        self.brightness = brightness
        self.contrast = contrast
        self.sharpness = sharpness
        self.is_child_mode = is_child_mode
        self.outfit_id = outfit_id
        self.custom_outfit_path = custom_outfit_path
        self.outfit_x_offset = outfit_x_offset
        self.outfit_y_offset = outfit_y_offset
        self.outfit_scale = outfit_scale
        self.outfit_width_scale = outfit_width_scale

        self._is_cancelled = False

    def cancel(self):
        """Request cooperative thread termination."""
        self._is_cancelled = True

    def run(self):
        """Execute processing pipeline in background thread."""
        try:
            start_time = time.time()
            self.status_changed.emit("Starting ID photo pipeline...")
            self.progress_changed.emit(5)

            if self._is_cancelled:
                self.cancelled.emit()
                return

            # Check optional Cloud AI API first
            ai_cloud_result = call_ai_studio_api(self.original_image)
            if ai_cloud_result is not None:
                self.progress_changed.emit(100)
                self.processing_finished.emit(ai_cloud_result)
                return

            # Stage 1: Auto-Face alignment & straightening (5% -> 25%)
            self.status_changed.emit("Aligning & centering face proportions...")
            self.progress_changed.emit(15)

            aligned_img = self.processor.straighten_and_align_face(
                pil_img=self.original_image,
                face_rect=self.face_rect,
                tilt_angle=self.tilt_angle,
                manual_zoom=self.manual_zoom,
                manual_x=self.manual_x,
                manual_y=self.manual_y,
                manual_tilt=self.manual_tilt,
                rotation_degrees=self.rotation_degrees,
                target_size=self.target_size,
            )

            if self._is_cancelled:
                self.cancelled.emit()
                return
            self.progress_changed.emit(30)

            aligned_face = self.processor.last_aligned_face_rect

            # Stage 2: Background Segmentation & Studio Color Swap (30% -> 60%)
            self.status_changed.emit("Segmenting foreground & swapping studio background...")
            bg_processed_img = self.processor.replace_background(
                aligned_img, self.bg_color_rgb, face_rect=aligned_face, studio_lighting=self.studio_lighting
            )

            if self._is_cancelled:
                self.cancelled.emit()
                return
            self.progress_changed.emit(60)

            # Stage 3: Skin Retouching, Acne Removal, Smoothing & Hair Refinement (60% -> 80%)
            self.status_changed.emit("Smoothing skin, removing acne & refining hair...")
            retouched_img = self.processor.apply_retouching(
                bg_processed_img,
                face_rect=aligned_face,
                skin_smooth=self.skin_smooth,
                blemish_removal=self.blemish_removal,
                hair_refine=self.hair_refine,
                skin_brighten=self.skin_brighten,
                eye_clarity=self.eye_clarity,
                soft_makeup=self.soft_makeup,
                rosy_boost=self.rosy_boost,
                is_child_mode=self.is_child_mode,
            )

            if self._is_cancelled:
                self.cancelled.emit()
                return
            self.progress_changed.emit(80)

            # Stage 4: Outfit Attire Compositing (80% -> 90%)
            if self.outfit_id != "original" or self.custom_outfit_path:
                self.status_changed.emit("Compositing selected attire...")
                composite_img = self.processor.composite_outfit(
                    retouched_img,
                    outfit_id=self.outfit_id,
                    custom_outfit_path=self.custom_outfit_path,
                    offset_x=self.outfit_x_offset,
                    offset_y=self.outfit_y_offset,
                    scale=self.outfit_scale,
                    width_scale=self.outfit_width_scale,
                    face_rect=aligned_face,
                )
            else:
                composite_img = retouched_img

            if self._is_cancelled:
                self.cancelled.emit()
                return
            self.progress_changed.emit(90)

            # Stage 5: Printer Adjustments (Brightness, Contrast, Sharpness) (90% -> 98%)
            self.status_changed.emit("Applying printer color & sharpness adjustments...")
            final_img = self.processor.apply_printer_adjustments(
                composite_img,
                brightness=self.brightness,
                contrast=self.contrast,
                sharpness=self.sharpness,
            )

            if self._is_cancelled:
                self.cancelled.emit()
                return
            self.progress_changed.emit(98)

            # Final Polish & Finish
            elapsed = time.time() - start_time
            self.status_changed.emit(f"Completed in {elapsed:.1f}s")
            self.progress_changed.emit(100)
            self.processing_finished.emit(final_img)

        except Exception as e:
            self.processing_error.emit(str(e))
