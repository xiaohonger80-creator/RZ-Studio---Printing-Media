"""
RZ Creative & Media Studio — 100% Offline Computational Engines:
- Rembg ONNX Session Cache (birefnet-general / u2netp) with alpha matting + OpenCV GrabCut Fallback
- OpenCV DnnSuperResImpl (FSRCNN_x2) + LAB CLAHE + Unsharp Mask HD Upscaler with Lanczos-4 fallback
- Chroma-Key & Magic Wand Color Range Segmenter (OpenCV)
- Auto Levels & Gray-World White Balance Corrector
- Prepress DPI & CMYK Quality Inspector
"""

import os
import sys
import math
from pathlib import Path
from typing import Tuple, Optional, Dict, Any
import numpy as np
import cv2
from PIL import Image, ImageOps, ImageEnhance, ImageFilter

# Configure U2NET_HOME to point directly to local assets/models
MODELS_DIR = Path(__file__).resolve().parent.parent / "assets" / "models"
MODELS_DIR.mkdir(parents=True, exist_ok=True)
os.environ["U2NET_HOME"] = str(MODELS_DIR)

# Global Rembg Session Cache
_REMBG_SESSIONS: Dict[str, Any] = {}
_HAS_REMBG: Optional[bool] = None


def check_rembg_available() -> bool:
    """Check if rembg and onnxruntime are importable."""
    global _HAS_REMBG
    if _HAS_REMBG is None:
        try:
            import rembg
            _HAS_REMBG = True
        except Exception:
            _HAS_REMBG = False
    return _HAS_REMBG


class RembgCutoutEngine:
    """
    100% Offline AI Background Removal Engine:
    - Cached ONNX session (birefnet-general / u2netp) with alpha matting.
    - Automatic offline fallback to Multi-Scale OpenCV GrabCut if ONNX model is unavailable.
    """

    @classmethod
    def get_session(cls, model_name: str = "birefnet-general"):
        """Get or initialize cached ONNX session for specified model."""
        if not check_rembg_available():
            return None
        import rembg
        if model_name not in _REMBG_SESSIONS:
            try:
                _REMBG_SESSIONS[model_name] = rembg.new_session(model_name)
            except Exception:
                try:
                    # Fallback to lighter u2netp if heavy model not found
                    if model_name != "u2netp":
                        _REMBG_SESSIONS["u2netp"] = rembg.new_session("u2netp")
                        return _REMBG_SESSIONS["u2netp"]
                except Exception:
                    return None
        return _REMBG_SESSIONS.get(model_name)

    @classmethod
    def remove_background(
        cls,
        pil_img: Image.Image,
        model_name: str = "birefnet-general",
        alpha_matting: bool = True,
    ) -> Image.Image:
        """
        Primary AI Cutout method with alpha matting and graceful GrabCut fallback.
        """
        if check_rembg_available():
            session = cls.get_session(model_name)
            if session is not None:
                try:
                    import rembg
                    return rembg.remove(
                        pil_img,
                        session=session,
                        alpha_matting=alpha_matting,
                        alpha_matting_foreground_threshold=240,
                        alpha_matting_background_threshold=10,
                        alpha_matting_erode_size=10,
                    )
                except Exception:
                    pass

        # 100% Offline Fallback: OpenCV GrabCut with Morphological Edge Refinement
        return cls.grabcut_background_removal(pil_img)

    @staticmethod
    def grabcut_background_removal(pil_img: Image.Image) -> Image.Image:
        """
        Local OpenCV GrabCut foreground extraction for zero-dependency offline environments.
        """
        rgba = pil_img.convert("RGBA")
        bgr = cv2.cvtColor(np.array(rgba), cv2.COLOR_RGBA2BGR)
        h, w = bgr.shape[:2]

        mask = np.zeros((h, w), np.uint8)
        bgd_model = np.zeros((1, 65), np.float64)
        fgd_model = np.zeros((1, 65), np.float64)

        # Centered bounding rectangle (assumes subject is centered within 8% margins)
        margin_x = max(10, int(w * 0.08))
        margin_y = max(10, int(h * 0.06))
        rect = (margin_x, margin_y, w - 2 * margin_x, h - 2 * margin_y)

        try:
            cv2.grabCut(bgr, mask, rect, bgd_model, fgd_model, 5, cv2.GC_INIT_WITH_RECT)
            # 0=BGD, 1=FGD, 2=PR_BGD, 3=PR_FGD
            bin_mask = np.where((mask == cv2.GC_BGD) | (mask == cv2.GC_PR_BGD), 0, 255).astype(np.uint8)
            # Morphological smoothing to avoid jagged edges
            kernel = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (5, 5))
            bin_mask = cv2.morphologyEx(bin_mask, cv2.MORPH_CLOSE, kernel)
            bin_mask = cv2.GaussianBlur(bin_mask, (7, 7), 0)
        except Exception:
            bin_mask = np.full((h, w), 255, dtype=np.uint8)

        arr = np.array(rgba)
        arr[:, :, 3] = bin_mask
        return Image.fromarray(arr)


class OfflineChromaMagicWand:
    """100% Offline color-key and magic-wand background remover."""

    @staticmethod
    def remove_by_chroma_key(
        pil_img: Image.Image,
        target_color: Tuple[int, int, int] = (45, 95, 175),  # Studio Blue
        tolerance: int = 40,
        softness: int = 15,
    ) -> Image.Image:
        """
        Extract subject by chroma-keying out target background color.
        Works 100% offline without any neural network or internet connection.
        """
        rgba = pil_img.convert("RGBA")
        rgb = np.array(rgba.convert("RGB")).astype(np.float32)

        tr, tg, tb = target_color
        # Color distance in RGB Euclidean space
        dist = np.sqrt(
            (rgb[:, :, 0] - tr) ** 2 +
            (rgb[:, :, 1] - tg) ** 2 +
            (rgb[:, :, 2] - tb) ** 2
        )

        low_t = max(0.0, float(tolerance - softness))
        high_t = float(tolerance + softness)

        alpha = np.clip((dist - low_t) / max(1.0, high_t - low_t), 0.0, 1.0)
        alpha_u8 = (alpha * 255).astype(np.uint8)
        alpha_u8 = cv2.GaussianBlur(alpha_u8, (5, 5), 0)

        res = np.array(rgba)
        res[:, :, 3] = alpha_u8
        return Image.fromarray(res)

    @staticmethod
    def magic_wand_cutout(
        pil_img: Image.Image,
        seed_point: Tuple[int, int],
        tolerance: int = 35,
    ) -> Image.Image:
        """Flood-fill segmentation starting from clicked background seed coordinate."""
        rgba = pil_img.convert("RGBA")
        bgr = cv2.cvtColor(np.array(rgba), cv2.COLOR_RGBA2BGR)
        h, w = bgr.shape[:2]

        mask = np.zeros((h + 2, w + 2), np.uint8)
        flags = 4 | (255 << 8) | cv2.FLOODFILL_MASK_ONLY
        cv2.floodFill(bgr, mask, seed_point, 0, (tolerance, tolerance, tolerance), (tolerance, tolerance, tolerance), flags)

        flood_mask = mask[1 : h + 1, 1 : w + 1]
        fg_mask = cv2.bitwise_not(flood_mask)
        fg_mask = cv2.GaussianBlur(fg_mask, (5, 5), 0)

        res = np.array(rgba)
        res[:, :, 3] = fg_mask
        return Image.fromarray(res)


class OfflinePhotoEnhancer:
    """
    100% Offline image super-resolution, denoiser, and crisp passport sharpening:
    - OpenCV DnnSuperResImpl (FSRCNN_x2) if model available
    - Lanczos-4 subpixel interpolation + Bilateral/NLMeans edge denoising
    - LAB CLAHE local contrast + Unsharp Mask HD sharpening
    """

    @classmethod
    def upscale_and_sharpen(
        cls,
        pil_img: Image.Image,
        scale: float = 2.0,
        denoise_strength: int = 10,
        unsharp_strength: float = 1.4,
    ) -> Image.Image:
        """
        High-fidelity offline upscaling for blurry Telegram/Messenger photos.
        """
        w, h = pil_img.size
        nw, nh = int(w * scale), int(h * scale)

        bgr = cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR)

        # 1. Attempt OpenCV DnnSuperRes (FSRCNN_x2.pb) if available
        dnn_done = False
        fsrcnn_path = MODELS_DIR / "FSRCNN_x2.pb"
        if hasattr(cv2, "dnn_superres") and fsrcnn_path.exists() and int(scale) == 2:
            try:
                sr = cv2.dnn_superres.DnnSuperResImpl_create()
                sr.readModel(str(fsrcnn_path))
                sr.setModel("fsrcnn", 2)
                bgr = sr.upsample(bgr)
                dnn_done = True
            except Exception:
                dnn_done = False

        if not dnn_done:
            # High-order Lanczos4 subpixel interpolation
            upscaled = pil_img.resize((nw, nh), Image.Resampling.LANCZOS)
            bgr = cv2.cvtColor(np.array(upscaled.convert("RGB")), cv2.COLOR_RGB2BGR)

        # 2. Edge-preserving Denoising
        if denoise_strength > 0:
            try:
                bgr = cv2.fastNlMeansDenoisingColored(bgr, None, denoise_strength, denoise_strength, 7, 21)
            except Exception:
                bgr = cv2.bilateralFilter(bgr, 9, 75, 75)

        # 3. CLAHE Local Contrast Enhancement on Luminance
        lab = cv2.cvtColor(bgr, cv2.COLOR_BGR2LAB)
        l, a, b = cv2.split(lab)
        clahe = cv2.createCLAHE(clipLimit=2.0, tileGridSize=(8, 8))
        l = clahe.apply(l)
        lab = cv2.merge((l, a, b))
        bgr = cv2.cvtColor(lab, cv2.COLOR_LAB2BGR)

        # 4. Unsharp Masking for razor-sharp eyes and hairline
        if unsharp_strength > 0:
            gaussian = cv2.GaussianBlur(bgr, (0, 0), 2.0)
            bgr = cv2.addWeighted(bgr, 1.0 + unsharp_strength, gaussian, -unsharp_strength, 0)

        res_rgb = cv2.cvtColor(np.clip(bgr, 0, 255).astype(np.uint8), cv2.COLOR_BGR2RGB)
        if pil_img.mode == "RGBA":
            alpha = pil_img.split()[3].resize((nw, nh), Image.Resampling.LANCZOS)
            res = Image.fromarray(res_rgb).convert("RGBA")
            res.putalpha(alpha)
            return res
        return Image.fromarray(res_rgb)


class PrepressQualityInspector:
    """Prepress color correction and print resolution analyzer."""

    @staticmethod
    def auto_white_balance_and_levels(pil_img: Image.Image) -> Image.Image:
        """
        Gray-World assumption auto white-balance and auto histogram stretching.
        Corrects yellowish indoor lighting common in client phone photos.
        """
        bgr = cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR).astype(np.float32)
        avg_b = np.mean(bgr[:, :, 0])
        avg_g = np.mean(bgr[:, :, 1])
        avg_r = np.mean(bgr[:, :, 2])
        avg_gray = (avg_b + avg_g + avg_r) / 3.0

        if avg_b > 0 and avg_g > 0 and avg_r > 0:
            bgr[:, :, 0] = np.clip(bgr[:, :, 0] * (avg_gray / avg_b), 0, 255)
            bgr[:, :, 1] = np.clip(bgr[:, :, 1] * (avg_gray / avg_g), 0, 255)
            bgr[:, :, 2] = np.clip(bgr[:, :, 2] * (avg_gray / avg_r), 0, 255)

        out_rgb = cv2.cvtColor(bgr.astype(np.uint8), cv2.COLOR_BGR2RGB)
        corrected = ImageOps.autocontrast(Image.fromarray(out_rgb), cutoff=1)
        if pil_img.mode == "RGBA":
            res = corrected.convert("RGBA")
            res.putalpha(pil_img.split()[3])
            return res
        return corrected

    @staticmethod
    def evaluate_dpi(
        img_px_w: int,
        img_px_h: int,
        target_w_mm: float,
        target_h_mm: float,
    ) -> Dict[str, Any]:
        """
        Compute effective print DPI at target physical size (mm).
        Returns status: optimal (>=300 DPI), acceptable (200-299 DPI), or poor (<200 DPI).
        """
        if target_w_mm <= 0 or target_h_mm <= 0:
            return {"dpi_x": 300, "dpi_y": 300, "status": "optimal", "color": "#10B981"}

        target_w_in = target_w_mm / 25.4
        target_h_in = target_h_mm / 25.4

        dpi_x = int(round(img_px_w / target_w_in))
        dpi_y = int(round(img_px_h / target_h_in))
        effective_dpi = min(dpi_x, dpi_y)

        if effective_dpi >= 300:
            status = "optimal"
            color = "#10B981"  # Emerald green
            msg_en = f"Optimal Print Quality: {effective_dpi} DPI"
            msg_km = f"គុណភាពបោះពុម្ពច្បាស់ល្អ: {effective_dpi} DPI"
        elif effective_dpi >= 200:
            status = "acceptable"
            color = "#F59E0B"  # Amber
            msg_en = f"Acceptable Quality: {effective_dpi} DPI (Standard)"
            msg_km = f"គុណភាពមធ្យម: {effective_dpi} DPI"
        else:
            status = "poor"
            color = "#EF4444"  # Red
            msg_en = f"Low Quality: {effective_dpi} DPI (Upscaling recommended)"
            msg_km = f"កម្រិតព្រាលទាប: {effective_dpi} DPI (គួរប្រើពង្រីករូប)"

        return {
            "effective_dpi": effective_dpi,
            "dpi_x": dpi_x,
            "dpi_y": dpi_y,
            "status": status,
            "color": color,
            "msg_en": msg_en,
            "msg_km": msg_km,
        }
