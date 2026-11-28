"""
RZ Creative & Media Studio — Reusable Image Processing Worker (PhotoMagicWorker)
A background QThread worker that handles heavy AI cutout, HD super-resolution,
chroma-key extraction, and prepress auto-levels with live progress reporting.
"""

from typing import Optional, Dict, Any, Tuple
from PyQt5.QtCore import QThread, pyqtSignal
from PIL import Image
import numpy as np
import cv2

from rz_creative_suite.shared.offline_engines import (
    RembgCutoutEngine,
    OfflineChromaMagicWand,
    OfflinePhotoEnhancer,
    PrepressQualityInspector
)
from rz_creative_suite.shared.i18n import tr


class PhotoMagicWorker(QThread):
    """
    Reusable background worker for non-blocking offline photo transformations.
    Emits progress(int, str), finished(object [PIL.Image]), and error(str).
    """
    progress = pyqtSignal(int, str)
    finished = pyqtSignal(object)
    error = pyqtSignal(str)

    def __init__(
        self,
        image: Image.Image,
        task_type: str,
        params: Optional[Dict[str, Any]] = None,
        parent=None
    ):
        super().__init__(parent)
        self.image = image
        self.task_type = task_type
        self.params = params or {}
        self._is_cancelled = False

    def cancel(self):
        """Request worker termination."""
        self._is_cancelled = True

    def run(self):
        if self.image is None:
            self.error.emit("No input image provided to worker.")
            return

        try:
            self.progress.emit(10, tr("ready") + "...")

            if self.task_type == "cutout_ai":
                self._run_cutout_ai()
            elif self.task_type == "cutout_chroma":
                self._run_cutout_chroma()
            elif self.task_type == "upscale_hd":
                self._run_upscale_hd()
            elif self.task_type == "white_balance":
                self._run_white_balance()
            elif self.task_type == "skin_retouch":
                self._run_skin_retouch()
            else:
                self.error.emit(f"Unknown task type: {self.task_type}")

        except Exception as e:
            self.error.emit(str(e))

    def _run_cutout_ai(self):
        model_name = self.params.get("model_name", "birefnet-general")
        alpha_matting = self.params.get("alpha_matting", True)

        self.progress.emit(30, "Analyzing portrait contours & hair strands...")
        if self._is_cancelled:
            return

        self.progress.emit(60, "Applying offline alpha mask segmentation...")
        result = RembgCutoutEngine.remove_background(
            self.image,
            model_name=model_name,
            alpha_matting=alpha_matting
        )

        if self._is_cancelled:
            return

        self.progress.emit(100, "Background removal complete!")
        self.finished.emit(result)

    def _run_cutout_chroma(self):
        target_color = self.params.get("target_color", (45, 95, 175))
        tolerance = self.params.get("tolerance", 40)
        softness = self.params.get("softness", 15)

        self.progress.emit(40, "Sampling background chromatic key...")
        if self._is_cancelled:
            return

        self.progress.emit(70, "Smoothing boundary edge feathering...")
        result = OfflineChromaMagicWand.remove_by_chroma_key(
            self.image,
            target_color=target_color,
            tolerance=tolerance,
            softness=softness
        )

        if self._is_cancelled:
            return

        self.progress.emit(100, "Chroma-key extraction complete!")
        self.finished.emit(result)

    def _run_upscale_hd(self):
        scale = float(self.params.get("scale", 2.0))
        denoise = int(self.params.get("denoise", 10))
        unsharp = float(self.params.get("unsharp", 1.4))

        self.progress.emit(25, "Running subpixel super-resolution interpolation...")
        if self._is_cancelled:
            return

        self.progress.emit(65, "Enhancing edge contrast & CLAHE luminance...")
        result = OfflinePhotoEnhancer.upscale_and_sharpen(
            self.image,
            scale=scale,
            denoise_strength=denoise,
            unsharp_strength=unsharp
        )

        if self._is_cancelled:
            return

        self.progress.emit(100, "HD Upscaling & Sharpening complete!")
        self.finished.emit(result)

    def _run_white_balance(self):
        self.progress.emit(50, "Calibrating Gray-World color balance...")
        result = PrepressQualityInspector.auto_white_balance_and_levels(self.image)
        self.progress.emit(100, "Color calibration complete!")
        self.finished.emit(result)

    def _run_skin_retouch(self):
        smooth_val = float(self.params.get("smooth", 0.5))
        bright_val = float(self.params.get("bright", 0.0))

        self.progress.emit(40, "Filtering skin blemishes with bilateral mesh...")
        cv_img = cv2.cvtColor(np.array(self.image.convert("RGB")), cv2.COLOR_RGB2BGR)

        # Bilateral facial smoothing
        d = int(5 + smooth_val * 8)
        sigma = int(25 + smooth_val * 50)
        smoothed = cv2.bilateralFilter(cv_img, d, sigma, sigma)

        # Blend with original
        blended = cv2.addWeighted(smoothed, smooth_val, cv_img, 1.0 - smooth_val, 0)

        # Brightness adjustment
        if abs(bright_val) > 0.01:
            hsv = cv2.cvtColor(blended, cv2.COLOR_BGR2HSV).astype(np.float32)
            hsv[:, :, 2] = np.clip(hsv[:, :, 2] + (bright_val * 35), 0, 255)
            blended = cv2.cvtColor(hsv.astype(np.uint8), cv2.COLOR_HSV2BGR)

        res_rgb = cv2.cvtColor(blended, cv2.COLOR_BGR2RGB)
        res = Image.fromarray(res_rgb)
        if self.image.mode == "RGBA":
            res = res.convert("RGBA")
            res.putalpha(self.image.split()[3])

        self.progress.emit(100, "Retouch complete!")
        self.finished.emit(res)
